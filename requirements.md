# Kebutuhan GeoNusantara

## Tujuan
Menyediakan fondasi backend geospasial untuk berbagai aplikasi yang menggunakan peta interaktif Indonesia, dengan PostGIS, impor OpenStreetMap PBF, vector tiles, SDK lintas bahasa, dashboard operasional, observability terpadu, serta deployment Docker Compose.

## Lingkup yang diminta
- API HTTP terdokumentasi berbasis FastAPI/OpenAPI; API key melalui `X-API-Key`; readiness, health, metrik dan metadata tile.
- PostGIS sebagai penyimpanan data geospasial; impor file `indonesia-latest.osm.pbf` menggunakan `osm2pgsql` sebagai job eksplisit.
- Martin sebagai vector tile server yang membaca sumber PostGIS; dashboard MapLibre.
- SDK/contoh Kotlin, Swift, Flutter/Dart, Go, Python dan Node.js, dengan contoh API yang konsisten.
- Monitoring Prometheus + Grafana serta log teragregasi Loki + Promtail; Docker Compose dan panduan operasi.
- Preview dashboard menampilkan contoh operasional; preview Manus tidak terkoneksi otomatis ke stack PostGIS Compose.

## Batasan dan asumsi
- Compose menjalankan semua layanan lokal/mandiri; file PBF besar disediakan pemilik dan dipasang di `./data`.
- Impor tidak berjalan otomatis pada setiap startup. Operasi impor dapat memerlukan RAM, CPU, disk, dan waktu besar; nilai limit bergantung mesin dan ukuran ekstrak.
- Ganti semua secret contoh sebelum deployment publik. API key demo tidak boleh dipakai di produksi.
- Gaya peta demo menggunakan OpenFreeMap Liberty; untuk produksi disarankan menggunakan tile/style yang di-host sendiri atau memastikan kebijakan dan kapasitas penyedia dipatuhi.
- Data OSM wajib menampilkan atribusi © OpenStreetMap contributors.
- Monitoring lokal tidak menyediakan retensi, alerting eksternal, HA, backup offsite, atau manajemen secret produksi tanpa konfigurasi tambahan.

## Kriteria penerimaan
- `docker compose config` memvalidasi struktur Compose setelah `.env` disiapkan.
- API dapat menjawab `/healthz`, `/readyz`, `/api/v1/metrics/summary`, `/api/v1/tiles` dan menghasilkan OpenAPI.
- File PBF yang hilang menghasilkan pesan tindakan yang jelas, bukan import otomatis diam-diam.
- Dashboard memuat peta Indonesia, menampilkan status layanan/metrik, panel endpoint dan aktivitas log sampel.
- Dokumen memuat langkah deploy/import, kontrak API, SDK/contoh seluruh enam bahasa serta catatan keamanan/operasi.
- Tes unit menguji autentikasi dan kontrak health/summary.
