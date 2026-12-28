# GeoNusantara

Fondasi backend peta Indonesia: PostGIS + osm2pgsql flex + Martin vector tiles + FastAPI, Redis cache-aside untuk metadata/MVT, dashboard MapLibre, dan observability Prometheus/Grafana/Loki.

## Mulai

`cp .env.example .env` → ganti secret → letakkan `indonesia-latest.osm.pbf` di `data/` → `docker compose up -d --build` → impor eksplisit `docker compose --profile import run --rm osm-import`. Detail dan catatan kapasitas ada di [Deployment](docs/DEPLOYMENT.md). Periksa API/SDK pada [API](docs/API.md) dan [SDK quick starts](docs/SDKs.md).

Dashboard local ada di `http://localhost:8080`. Untuk preview proyek, jalankan `pnpm dev` setelah install. Preview menggunakan data observability contoh dan style peta OpenFreeMap; bukan koneksi ke PostGIS Compose.

### Bagian repo

`backend/` FastAPI; `importer/` profil osm2pgsql flex; `database/init/` bootstrap SQL; `src/` dashboard React/MapLibre; `observability/` konfigurasi monitoring; `docs/` API, SDK dan operasi.

### Catatan penting

API key di header `X-API-Key` wajib untuk endpoint operasi. Secret contoh tidak layak produksi. Tile MVT tetap publik tanpa API key untuk kompatibilitas klien peta; pasang proxy/auth/rate limit sebelum mengekspos. Redis bersifat cache sementara dan opsional, bukan source of truth. Data OSM tunduk atribusi © OpenStreetMap contributors. Tinjau `requirements.md` dan `architecture.md` sebelum menyesuaikan deployment.
