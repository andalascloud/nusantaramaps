# Deployment dan operasi

## Jalankan lokal

1. Pasang Docker Engine/Compose plugin. Salin `.env.example` menjadi `.env`; isi password Postgres, API key, dan password Grafana yang panjang dan acak. Jangan commit `.env`.
2. Letakkan Geofabrik Indonesia PBF di `./data/indonesia-latest.osm.pbf` atau atur `PBF_PATH` di `.env`. Pastikan kapasitas disk memadai: PBF, database hasil impor, WAL dan indeks memerlukan ruang beberapa kali ukuran ekstrak.
3. Jalankan `docker compose up -d --build`. Dashboard tersedia pada `http://localhost:8080`; Grafana hanya bind ke loopback `http://localhost:3001`; Prometheus `http://localhost:9090` hanya bind localhost.
4. Impor dilakukan manual: `docker compose --profile import run --rm osm-import`. Job gagal jelas jika PBF tidak ada. Jangan menjalankan ulang `--create` pada database yang telah terisi; untuk impor ulang siapkan database/volume baru dan lakukan backup lebih dahulu.
5. Verifikasi `curl http://localhost:8080/healthz`, `curl http://localhost:8080/readyz`, kemudian panggil `/api/v1/metrics/summary` dengan header `X-API-Key` dari `.env`.

## Endpoint

Buka `http://localhost:8080/api/v1/docs` untuk Swagger UI. Vector tiles dikirim Martin dari tabel PostGIS; proxy dashboard ada di `/tiles/`. OpenFreeMap Liberty adalah style demo eksternal; gaya, sprites/glyphs dan atribusi harus sesuai kontrak tile provider. Ganti style untuk produksi dengan style self-hosted dan arahkan source tile ke Martin.

## Monitoring dan log

Grafana menyediakan datasource Prometheus dan Loki. API mengekspos counter request, histogram durasi dan readiness. Container logs API berupa JSON, Promtail mengumpulkan Docker logs lalu mengirim ke Loki. Grafana kredensial sesuai `.env`; jangan expose Grafana/Prometheus/Loki tanpa TLS, autentikasi, firewall dan kebijakan retensi. Akses Docker socket oleh Promtail memiliki implikasi keamanan; batasi host dan permission. Folder data Grafana/Loki/Prometheus adalah volume lokal, bukan backup.

## Produksi

Pasang TLS dan reverse proxy/WAF; batasi ukuran request, rate-limit per client, autentikasi layanan, rotasi key dan secret manager. Ganti open access `tiles` menjadi signed/authorized access bila dataset sensitif. Jalankan Postgres private-only dengan backup teruji (dump plus volume strategy), pemulihan point-in-time, retensi dan alert. Atur pool, RAM, cache/import parallelism menurut benchmark; default importer (`--cache=2048`, 4 proses) harus disesuaikan mesin. Tambah OSM replication diff/update pipeline bila perlu data terkini; PBF awal adalah snapshot, bukan live-sync. Nilai p95/volume pada dashboard preview merupakan data demonstrasi.
