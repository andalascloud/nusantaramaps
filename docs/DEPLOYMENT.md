# Deployment dan operasi

## Jalankan lokal

1. Pasang Docker Engine/Compose plugin. Salin `.env.example` menjadi `.env`; isi password Postgres, API key, dan password Grafana yang panjang dan acak. Jangan commit `.env`. Redis berjalan privat dalam Compose; sesuaikan `REDIS_MAXMEMORY`, `CACHE_TTL_SUMMARY`, `CACHE_TTL_METADATA`, dan `TILE_CACHE_TTL` sesuai pola beban.
2. Letakkan Geofabrik Indonesia PBF di `./data/indonesia-latest.osm.pbf` atau atur `PBF_PATH` di `.env`. Pastikan kapasitas disk memadai: PBF, database hasil impor, WAL dan indeks memerlukan ruang beberapa kali ukuran ekstrak.
3. Jalankan `docker compose up -d --build`. Dashboard tersedia pada `http://127.0.0.1:8080` melalui layanan `dashboard-proxy`; hanya proxy yang mempublikasikan port dashboard, dan bind-nya terbatas ke loopback. Untuk port lain, atur `DASHBOARD_PORT` di `.env`. Grafana hanya bind ke loopback `http://127.0.0.1:3001`; Prometheus `http://127.0.0.1:9090` dan Loki `http://127.0.0.1:3100` juga hanya bind localhost. API, Martin, PostGIS, dan Redis tidak mempublikasikan port host; layanan aplikasi/data tetap berada pada network backend internal. Redis tidak menyimpan data permanen dan membatasi memori dengan kebijakan `allkeys-lru`.
4. Impor dilakukan manual: `docker compose --profile import run --rm osm-import`. Job gagal jelas jika PBF tidak ada. Jangan menjalankan ulang `--create` pada database yang telah terisi; untuk impor ulang siapkan database/volume baru dan lakukan backup lebih dahulu.
5. Verifikasi `docker compose ps dashboard dashboard-proxy`, lalu `docker compose port dashboard-proxy 80` (hasilnya harus menunjukkan `127.0.0.1:8080`, atau nilai `DASHBOARD_PORT`), `curl http://127.0.0.1:8080/healthz`, dan `curl http://127.0.0.1:8080/readyz`. Kemudian panggil `/api/v1/metrics/summary` dengan header `X-API-Key` dari `.env`. `readyz` mensyaratkan PostGIS; Redis bersifat akselerator opsional, sehingga status `degraded` tidak menghentikan API.

## Endpoint

Buka `http://localhost:8080/api/v1/docs` untuk Swagger UI. Vector tiles dikirim Martin dari tabel PostGIS melalui jalur `/tiles/{source}/{z}/{x}/{y}`; FastAPI menyimpan byte MVT di Redis (default TTL satu jam, maksimum 2 MiB per tile) dan mengembalikan `X-GeoNusantara-Cache: HIT|MISS|BYPASS`. Metadata memakai TTL 30 detik untuk summary dan 5 menit untuk katalog/TileJSON. Objek yang melebihi ukuran maksimum tetap dilayani tetapi tidak disimpan ke Redis. Permintaan tile menunggu Martin sampai 30 detik secara default (`MARTIN_TILE_TIMEOUT_SECONDS`); Nginx dashboard meneruskan respons tile hingga 60 detik. OpenFreeMap Liberty adalah style demo eksternal; gaya, sprites/glyphs dan atribusi harus sesuai kontrak tile provider. Ganti style untuk produksi dengan style self-hosted dan arahkan source tile ke Martin.

Setelah mengganti snapshot PBF lalu berhasil mengimpor ulang, pilih salah satu invalidasi: naikkan `TILE_CACHE_VERSION` di `.env` lalu `docker compose up -d --force-recreate api`, atau hapus isi Redis cache khusus GeoNusantara dengan `docker compose exec redis redis-cli FLUSHDB`. `FLUSHDB` aman untuk service Redis khusus ini karena Redis tidak dipakai sebagai penyimpanan aplikasi lain.

## Monitoring dan log

Grafana menyediakan datasource Prometheus dan Loki, termasuk panel rasio hit tile serta laju operasi cache. API mengekspos `geonusa_cache_operations_total{cache,operation,outcome}` dan gauge `geonusa_cache_backend_up`, selain counter request, histogram durasi dan readiness. Container logs API berupa JSON (termasuk transisi Redis ke fallback), Promtail mengumpulkan Docker logs lalu mengirim ke Loki. Grafana kredensial sesuai `.env`; jangan expose Grafana/Prometheus/Loki tanpa TLS, autentikasi, firewall dan kebijakan retensi. Akses Docker socket oleh Promtail memiliki implikasi keamanan; batasi host dan permission. Folder data Grafana/Loki/Prometheus adalah volume lokal, bukan backup.

## Produksi

Pasang TLS dan reverse proxy/WAF; batasi ukuran request, rate-limit per client, autentikasi layanan, rotasi key dan secret manager. Ganti open access `tiles` menjadi signed/authorized access bila dataset sensitif. Jalankan Postgres private-only dengan backup teruji (dump plus volume strategy), pemulihan point-in-time, retensi dan alert. Atur pool, RAM, cache/import parallelism menurut benchmark; default importer (`--cache=2048`, 4 proses) harus disesuaikan mesin. Tambah OSM replication diff/update pipeline bila perlu data terkini; PBF awal adalah snapshot, bukan live-sync. Nilai p95/volume pada dashboard preview merupakan data demonstrasi.
