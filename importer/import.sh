#!/bin/sh
set -eu
PBF="${OSM_PBF:-/data/indonesia-latest.osm.pbf}"
if [ ! -r "$PBF" ]; then echo "PBF tidak ditemukan: $PBF. Unduh Geofabrik Indonesia extract dan simpan di ./data/indonesia-latest.osm.pbf, lalu ulangi perintah import." >&2; exit 2; fi
printf 'Memulai import %s (osm2pgsql flex); pastikan RAM/disk mencukupi.\n' "$PBF"
exec osm2pgsql --create --slim --output=flex --style=/profiles/indonesia.lua --database="$PGDATABASE" --host="$PGHOST" --port="$PGPORT" --username="$PGUSER" --cache=2048 --number-processes=4 "$PBF"
