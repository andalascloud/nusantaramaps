from __future__ import annotations

import json
import logging
import os
import re
import time
from contextlib import asynccontextmanager
from typing import Any, cast

import httpx
from fastapi import FastAPI, Header, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.cache import RedisCache, RedisClient

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://geonusa:geonusa@localhost:5432/geonusa",
)
API_KEY = os.getenv("API_KEY", "")
MARTIN_URL = os.getenv("MARTIN_URL", "http://tiles:3000").rstrip("/")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
CACHE_ENABLED = os.getenv("CACHE_ENABLED", "true").strip().lower() not in {
    "0",
    "false",
    "no",
    "off",
}
TILE_CACHE_VERSION = re.sub(
    r"[^A-Za-z0-9_.-]", "_", os.getenv("TILE_CACHE_VERSION", "v1")
)[:64] or "v1"


def _positive_int_env(name: str, default: int) -> int:
    try:
        return max(1, int(os.getenv(name, str(default))))
    except ValueError:
        return default


CACHE_TTL_SUMMARY = _positive_int_env("CACHE_TTL_SUMMARY", 30)
CACHE_TTL_METADATA = _positive_int_env("CACHE_TTL_METADATA", 300)
TILE_CACHE_TTL = _positive_int_env("TILE_CACHE_TTL", 3600)
MAX_CACHEABLE_TILE_BYTES = _positive_int_env(
    "MAX_CACHEABLE_TILE_BYTES", 2 * 1024 * 1024
)
MARTIN_TILE_TIMEOUT_SECONDS = _positive_int_env("MARTIN_TILE_TIMEOUT_SECONDS", 30)

engine = create_async_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    connect_args={"server_settings": {"application_name": "geonusa-api"}},
)
REQS = Counter("geonusa_http_requests", "HTTP requests", ["method", "path", "status"])
LATENCY = Histogram(
    "geonusa_http_request_seconds", "Request duration", ["method", "path"]
)
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(message)s")
log = logging.getLogger("geonusa")


@asynccontextmanager
async def lifespan(app: FastAPI):
    redis_client = (
        Redis.from_url(
            REDIS_URL,
            decode_responses=False,
            socket_connect_timeout=0.5,
            socket_timeout=0.5,
            health_check_interval=30,
        )
        if CACHE_ENABLED
        else None
    )
    app.state.cache = RedisCache(
        cast(RedisClient | None, redis_client), enabled=CACHE_ENABLED
    )
    app.state.martin_client = httpx.AsyncClient(
        timeout=httpx.Timeout(4.0, connect=1.0)
    )
    if CACHE_ENABLED:
        await app.state.cache.ping()
    try:
        yield
    finally:
        await app.state.cache.close()
        await app.state.martin_client.aclose()
        await engine.dispose()


app = FastAPI(
    title="GeoNusantara API",
    version="1.0.0",
    description=(
        "Geospatial API for Indonesia: health, metadata and vector tiles. "
        "Redis is an optional cache; PostGIS and Martin remain the source of truth."
    ),
    openapi_url="/api/v1/openapi.json",
    docs_url="/api/v1/docs",
    redoc_url=None,
    lifespan=lifespan,
)


def _metric_path(request: Request) -> str:
    path = request.url.path
    if re.fullmatch(r"/tiles/[^/]+/\d+/\d+/\d+(?:\.pbf)?", path):
        return "/tiles/{source}/{z}/{x}/{y}"
    if path.startswith("/tiles/") and len(path.split("/")) > 2:
        return "/tiles/{source}/metadata"
    return path


@app.middleware("http")
async def telemetry(request: Request, call_next):
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        path = request.url.path
        if path != "/metrics":
            elapsed = time.perf_counter() - start
            metric_path = _metric_path(request)
            LATENCY.labels(request.method, metric_path).observe(elapsed)
            REQS.labels(request.method, metric_path, str(status)).inc()
            log.info(
                json.dumps(
                    {
                        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                        "level": "INFO" if status < 500 else "ERROR",
                        "event": "http_request",
                        "method": request.method,
                        "path": path,
                        "status": status,
                        "duration_ms": round(elapsed * 1000, 2),
                    }
                )
            )


def require_key(x_api_key: str | None) -> None:
    if not API_KEY:
        raise HTTPException(
            503, "API_KEY belum dikonfigurasi; set secret sebelum menggunakan API."
        )
    if x_api_key != API_KEY:
        raise HTTPException(401, "API key tidak valid atau tidak tersedia.")


def _valid_source(source: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_]+", source))


async def _martin_json(request: Request, path: str, not_found_message: str) -> Any:
    try:
        response = await request.app.state.martin_client.get(f"{MARTIN_URL}{path}")
    except httpx.HTTPError as exc:
        raise HTTPException(503, "Martin belum siap; periksa layanan tiles dan PostGIS.") from exc
    if response.status_code == 404:
        raise HTTPException(404, not_found_message)
    if response.is_error:
        raise HTTPException(503, "Martin gagal memproses permintaan metadata.")
    try:
        return response.json()
    except ValueError as exc:
        raise HTTPException(503, "Martin mengembalikan metadata yang tidak valid.") from exc


@app.get("/healthz", tags=["system"])
async def health():
    return {"status": "ok", "service": "geonusa-api", "version": "1.0.0"}


@app.get("/readyz", tags=["system"])
async def ready(request: Request):
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception as exc:
        log.error(
            json.dumps(
                {
                    "event": "readiness_failed",
                    "component": "database",
                    "error_type": type(exc).__name__,
                }
            )
        )
        raise HTTPException(
            503,
            {"status": "not_ready", "checks": {"database": "failed"}},
        ) from exc

    cache = request.app.state.cache
    if not cache.enabled:
        cache_status = "disabled"
    else:
        cache_status = "ok" if await cache.ping() else "degraded"
    return {
        "status": "ready",
        "checks": {"database": "ok", "redis_cache": cache_status},
        "cache_required": False,
    }


@app.get("/api/v1/metrics/summary", tags=["operations"])
async def summary(
    request: Request,
    response: Response,
    x_api_key: str | None = Header(default=None),
):
    require_key(x_api_key)

    async def load_summary() -> dict[str, Any]:
        try:
            async with engine.connect() as conn:
                result = await conn.execute(
                    text("SELECT current_database() db, postgis_version() postgis")
                )
                row = result.mappings().one()
                table_result = await conn.execute(
                    text(
                        "SELECT count(*) FROM information_schema.tables "
                        "WHERE table_schema='public' AND table_name LIKE 'osm_%'"
                    )
                )
                table_count = table_result.scalar_one()
            return {
                "database": row["db"],
                "postgis": row["postgis"].split(" ")[0],
                "osm_tables": table_count,
                "api_version": "1.0.0",
                "tile_server": MARTIN_URL,
                "status": "operational",
            }
        except Exception as exc:
            raise HTTPException(
                503, "Database belum siap atau extension PostGIS belum aktif."
            ) from exc

    value, cache_status = await request.app.state.cache.get_or_load_json(
        "geonusa:v1:metadata:summary",
        CACHE_TTL_SUMMARY,
        "metadata",
        load_summary,
    )
    response.headers["X-GeoNusantara-Cache"] = cache_status
    return value


@app.get("/api/v1/tiles", tags=["tiles"])
async def tiles(
    request: Request,
    response: Response,
    x_api_key: str | None = Header(default=None),
):
    require_key(x_api_key)

    async def load_catalog() -> dict[str, Any]:
        catalog = await _martin_json(
            request, "/catalog", "Tile catalog tidak ditemukan."
        )
        return {
            "tilejson": "2.2.0",
            "server": "Martin",
            "tiles_base": "/tiles",
            "sources": catalog,
            "tile_template": "/tiles/{source}/{z}/{x}/{y}",
            "attribution": "© OpenStreetMap contributors",
        }

    value, cache_status = await request.app.state.cache.get_or_load_json(
        "geonusa:v1:metadata:catalog",
        CACHE_TTL_METADATA,
        "metadata",
        load_catalog,
    )
    response.headers["X-GeoNusantara-Cache"] = cache_status
    return value


@app.get("/api/v1/tiles/{source}/tilejson.json", tags=["tiles"])
async def tilejson(
    source: str,
    request: Request,
    response: Response,
    x_api_key: str | None = Header(default=None),
):
    require_key(x_api_key)
    if not _valid_source(source):
        raise HTTPException(400, "Nama source tidak valid.")

    value, cache_status = await request.app.state.cache.get_or_load_json(
        f"geonusa:v1:metadata:tilejson:{source}",
        CACHE_TTL_METADATA,
        "metadata",
        lambda: _martin_json(
            request, f"/{source}", "Tile source tidak ditemukan."
        ),
    )
    response.headers["X-GeoNusantara-Cache"] = cache_status
    return value


@app.get("/tiles/catalog", tags=["tiles"])
async def public_catalog(request: Request, response: Response):
    catalog, cache_status = await request.app.state.cache.get_or_load_json(
        "geonusa:v1:metadata:martin-catalog",
        CACHE_TTL_METADATA,
        "metadata",
        lambda: _martin_json(request, "/catalog", "Tile catalog tidak ditemukan."),
    )
    response.headers["X-GeoNusantara-Cache"] = cache_status
    return catalog


@app.get("/tiles/{source}/tilejson.json", tags=["tiles"])
async def public_tilejson(source: str, request: Request, response: Response):
    if not _valid_source(source):
        raise HTTPException(400, "Nama source tidak valid.")
    tilejson_value, cache_status = await request.app.state.cache.get_or_load_json(
        f"geonusa:v1:metadata:tilejson:{source}",
        CACHE_TTL_METADATA,
        "metadata",
        lambda: _martin_json(request, f"/{source}", "Tile source tidak ditemukan."),
    )
    response.headers["X-GeoNusantara-Cache"] = cache_status
    return tilejson_value


async def _fetch_martin_tile(
    request: Request, source: str, z: int, x: int, y: int
) -> bytes:
    try:
        upstream = await request.app.state.martin_client.get(
            f"{MARTIN_URL}/{source}/{z}/{x}/{y}",
            timeout=httpx.Timeout(
                MARTIN_TILE_TIMEOUT_SECONDS,
                connect=min(2.0, float(MARTIN_TILE_TIMEOUT_SECONDS)),
            ),
        )
    except httpx.HTTPError as exc:
        raise HTTPException(503, "Martin belum siap; tile tidak dapat diambil.") from exc
    if upstream.status_code == 404:
        raise HTTPException(404, "Tile tidak ditemukan untuk source/koordinat tersebut.")
    if upstream.is_error:
        raise HTTPException(503, "Martin gagal menghasilkan vector tile.")
    return upstream.content


async def _cached_tile_response(
    request: Request, source: str, z: int, x: int, y_value: str
) -> Response:
    if not _valid_source(source):
        raise HTTPException(400, "Nama source tidak valid.")
    try:
        y = int(y_value.removesuffix(".pbf"))
    except ValueError as exc:
        raise HTTPException(400, "Koordinat tile harus berupa bilangan bulat.") from exc
    if z < 0 or z > 22 or x < 0 or y < 0 or x >= 2**z or y >= 2**z:
        raise HTTPException(400, "Koordinat tile di luar rentang zoom yang diizinkan.")

    key = f"geonusa:v1:mvt:{TILE_CACHE_VERSION}:{source}:{z}:{x}:{y}"
    content, cache_status = await request.app.state.cache.get_or_load_bytes(
        key,
        TILE_CACHE_TTL,
        "mvt",
        lambda: _fetch_martin_tile(request, source, z, x, y),
        max_value_bytes=MAX_CACHEABLE_TILE_BYTES,
    )
    return Response(
        content=content,
        media_type="application/vnd.mapbox-vector-tile",
        headers={
            "Cache-Control": f"public, max-age={min(TILE_CACHE_TTL, 86400)}",
            "X-GeoNusantara-Cache": cache_status,
        },
    )


@app.get("/tiles/{source}/{z}/{x}/{y}", tags=["tiles"])
@app.get("/tiles/{source}/{z}/{x}/{y}.pbf", tags=["tiles"])
async def vector_tile(
    source: str, z: int, x: int, y: str, request: Request
) -> Response:
    return await _cached_tile_response(request, source, z, x, y)


@app.get("/metrics", include_in_schema=False)
def prometheus_metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
