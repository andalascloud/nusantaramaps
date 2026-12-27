# GeoNusantara HTTP API

Base URL lokal: `http://localhost:8080`; API root: `/api/v1`. Semua endpoint operasi memerlukan header `X-API-Key` kecuali readiness/liveness dan OpenAPI docs. Ganti API key sebelum dipakai di jaringan publik.

| Method | Path | Auth | Fungsi |
|---|---|---:|---|
| GET | `/healthz` | Tidak | Liveness API |
| GET | `/readyz` | Tidak | Kesiapan koneksi PostGIS |
| GET | `/api/v1/metrics/summary` | Ya | Versi PostGIS, jumlah tabel OSM, status API |
| GET | `/api/v1/tiles` | Ya | Katalog sumber Martin dan tile template |
| GET | `/api/v1/tiles/{source}/tilejson.json` | Ya | Metadata TileJSON sumber |
| GET | `/metrics` | Internal | Format scrape Prometheus |
| GET | `/api/v1/docs` | Tidak | Swagger UI |
| GET | `/api/v1/openapi.json` | Tidak | OpenAPI 3 schema |

## Contoh

```bash
curl -s http://localhost:8080/healthz
curl -s http://localhost:8080/readyz
curl -s -H "X-API-Key: $API_KEY" http://localhost:8080/api/v1/metrics/summary
curl -s -H "X-API-Key: $API_KEY" http://localhost:8080/api/v1/tiles
```

Ringkasan sukses mengembalikan `database`, `postgis`, `osm_tables`, `api_version`, `tile_server`, dan `status`. `/api/v1/tiles` mengembalikan katalog sumber Martin, atribusi OSM dan template `/tiles/{source}/{z}/{x}/{y}`. Nginx Compose mem-proxy `/tiles/` ke Martin; Martin sendiri adalah layanan internal dan bukan endpoint publik yang diamankan API key oleh aplikasi ini. Untuk akses publik, aktifkan autentikasi/rate limit reverse proxy atau gateway sebelum mengekspos tile server.

## Error dan praktik pemanggilan

`401` berarti key hilang/tidak cocok, `503` berarti key belum dikonfigurasi atau dependency belum siap, `404` berarti sumber tidak dikenal, `400` berarti format parameter tidak valid. Gunakan timeout, retry eksponensial terbatas khusus 429/5xx, batasi concurrency, dan jangan retry mutasi tanpa idempotency key. API versi awal ini bersifat read-only. Endpoint geocoding/routing/editing tidak termasuk dalam versi ini.

Metrik Prometheus `/metrics` hanya boleh dapat diakses pada network internal monitoring. Log request JSON tidak merekam nilai API key. Detail PBF impor dan command disediakan di [Deployment](DEPLOYMENT.md).
