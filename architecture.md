# Arsitektur GeoNusantara

## Opsi visual dan keputusan
Tiga arah visual yang dipertimbangkan: precision command console (0,07), atlas kertas modern (0,05), dan terminal malam industrial (0,04). Dipilih **precision command console**: panel gelap yang tenang, aksen cyan untuk layanan hidup, peta sebagai area kerja utama, serta angka dan status yang mudah dipindai.

- **Prinsip:** operasional dahulu; hierarki status jelas; kepadatan data terkendali; kontrol eksplisit dan tidak menyamarkan demo sebagai produksi.
- **Warna:** navy/charcoal memberi kontras dashboard; teal/cyan menandai jaringan dan data; amber menandai perhatian; merah hanya untuk gangguan.
- **Tata letak:** rail navigasi sempit untuk Peta, Layanan, Analitik, dan Keamanan; tiap tampilan memiliki URL stabil, header konteks, serta panel sesuai kebutuhan.
- **Motif:** garis kontur halus, cincin pulse status, kartu metrik bernomor.
- **Interaksi:** navigasi memakai URL dan riwayat browser; zoom/pan peta, tombol layer, rentang waktu, dan salin endpoint. UI statis tidak berpura-pura mengimpor PBF.
- **Animasi:** transisi singkat 150–220 ms; status pulse hemat; patuhi `prefers-reduced-motion`.
- **Tipografi:** system sans untuk UI, monospace untuk URL, nilai telemetri dan kode.
- **Brand:** GeoNusantara adalah control plane geospasial untuk tim produk Indonesia; karakter: presisi, tenang, tangguh. Suara: ringkas dan eksplisit. Contoh: “Tile API merespons normal.” / “Impor PBF perlu dijalankan sebagai job.” Wordmark berupa GeoNusantara dengan penanda node/link; warna merek teal `#38D6C5`.

## Struktur runtime
- `dashboard/`: React + TypeScript + Vite + MapLibre GL JS; halaman `/`, `/services`, `/analytics`, dan `/security` memakai History API dan fallback SPA Nginx; dev preview di port 3000.
- `backend/`: FastAPI, SQLAlchemy async, asyncpg, redis-py async; health/readiness, API key, statistik PostgreSQL, TileJSON forwarding/metadata, cache-aside Redis untuk metadata dan MVT, Prometheus metrics, structured JSON access log.
- `database/`: init SQL untuk extensions/metadata dan skema source vector tiles.
- `importer/`: container osm2pgsql (flex output) dan profil Lua; dijalankan via Compose profile `import` dengan `./data/indonesia-latest.osm.pbf`.
- Martin membaca tabel geometri hasil impor dari PostGIS; FastAPI menjadi proxy tile di Compose dan menyimpan payload MVT di Redis sebelum meneruskan cache miss ke Martin.
- Redis internal tanpa volume persisten menyimpan cache sementara dengan TTL dan batas memori/LRU; sumber kebenaran tetap PostGIS/Martin. Kegagalan Redis membypass cache, bukan menggagalkan API.
- Observability: Prometheus scrape API, Grafana provision datasource/dashboard, Loki simpan log, Promtail tail Docker JSON logs.

## Alur data
PBF (volume lokal) → `osm-import` (job manual) → PostGIS `osm_*` tables → Martin MVT/TileJSON → FastAPI cache-aside (Redis untuk metadata/MVT) → dashboard/SDK. SDK memanggil API FastAPI dan URL tile yang dikonfigurasi; backend tidak mengembalikan kumpulan geometri besar sebagai JSON.

## Kontrak layanan (Compose)
- `postgis:5432` internal; volume persisten `postgis_data`.
- `api:8000`; `/healthz` liveness, `/readyz` readiness PostGIS (cache Redis opsional); `/api/v1/metrics/summary`, `/api/v1/tiles`, dan `/tiles/{source}/{z}/{x}/{y}` sebagai proxy MVT publik.
- `redis:6379` hanya di network backend, tanpa port host/volume persisten; batas memori dan `allkeys-lru`. Cache diatur dengan `REDIS_URL`, TTL metadata/tile, dan `TILE_CACHE_VERSION`.
- `tiles:3000` internal Martin; `/catalog`, `/{source}`, `/{source}/{z}/{x}/{y}` dan TileJSON sesuai Martin.
- `dashboard:8080` berada hanya di network backend internal; Nginx menyajikan SPA dan mem-proxy `/api/` serta `/tiles/` ke API.
- `dashboard-proxy:80` adalah satu-satunya ingress host untuk dashboard dan bind ke `127.0.0.1:${DASHBOARD_PORT:-8080}`. Proxy berada di network backend dan frontend, lalu meneruskan permintaan ke dashboard; layanan API/data tetap tanpa port host.
- `backend` adalah bridge internal untuk dashboard dan layanan/data aplikasi. `frontend` adalah bridge non-internal yang hanya dipakai dashboard proxy agar Docker dapat menerbitkan port proxy.
- API menunggu Martin hingga 30 detik secara default untuk permintaan tile MVT (`MARTIN_TILE_TIMEOUT_SECONDS`); Nginx dashboard meneruskan respons tile hingga 60 detik.
- `prometheus:9090`, `grafana:3000`, `loki:3100` internal/local access only; expose Grafana on 3001 to avoid collision.
- API key is shared via environment; rate limits and secret rotation are reverse-proxy/production concerns, documented as hardening tasks.

## Pilihan desain teknis
- Gunakan PostGIS + osm2pgsql flex (bukan skema legacy pgsql) dan Martin untuk MVT; FastAPI menangani kontrol/metadata dan proxy MVT, sementara Redis cache-aside mencegah pengambilan berulang pada tile yang sama.
- Import satu kali dijalankan eksplisit, tidak pada boot; PBF besar tidak disimpan dalam Git/image.
- Environment-first config; DB password/API key non-default dibutuhkan untuk produksi; health checks dan graceful failure. Redis cache tidak menyimpan data otoritatif, memiliki TTL/namespace versi tile, dan kegagalannya tidak mengubah readiness PostGIS.
- Dashboard preview memakai OpenFreeMap Liberty style (`https://tiles.openfreemap.org/styles/liberty`) dan data demo. Compose Nginx menyediakan proxy ke Martin sebagai jalur self-host.

## Referensi teknis
- MapLibre GL JS: https://maplibre.org/maplibre-gl-js/docs/
- OpenFreeMap Quick Start/style: https://openfreemap.org/quick_start/
- osm2pgsql manual: https://osm2pgsql.org/doc/manual.html (flex output direkomendasikan untuk proyek baru; pgsql lama sudah deprecated).
- Martin: https://maplibre.org/martin/
- PostGIS container: https://hub.docker.com/r/postgis/postgis
