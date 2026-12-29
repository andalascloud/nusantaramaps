import os

os.environ.setdefault("API_KEY", "test-key")
os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://test:test@127.0.0.1:1/test"
)
os.environ["CACHE_ENABLED"] = "false"

from fastapi.testclient import TestClient

from app.cache import RedisCache
from app.main import app
from app.main import MARTIN_TILE_TIMEOUT_SECONDS


class MemoryRedis:
    def __init__(self):
        self.items = {}

    async def ping(self):
        return True

    async def get(self, key):
        return self.items.get(key)

    async def set(self, key, value, ex):
        self.items[key] = bytes(value)
        return True

    async def delete(self, key):
        self.items.pop(key, None)
        return 1

    async def aclose(self):
        return None


class UpstreamResponse:
    status_code = 200
    is_error = False
    content = b"vector-tile-payload"


class FakeMartinClient:
    def __init__(self):
        self.calls = []
        self.timeouts = []

    async def get(self, url, timeout=None):
        self.calls.append(url)
        self.timeouts.append(timeout)
        return UpstreamResponse()

    async def aclose(self):
        return None


def test_public_vector_tile_is_cached_as_binary_mvt():
    with TestClient(app) as client:
        fake_cache = RedisCache(MemoryRedis())
        fake_martin = FakeMartinClient()
        app.state.cache = fake_cache
        app.state.martin_client = fake_martin

        first = client.get("/tiles/osm_lines/4/10/5")
        second = client.get("/tiles/osm_lines/4/10/5.pbf")

        assert first.status_code == second.status_code == 200
        assert first.content == second.content == b"vector-tile-payload"
        assert first.headers["content-type"].startswith(
            "application/vnd.mapbox-vector-tile"
        )
        assert first.headers["x-geonusantara-cache"] == "MISS"
        assert second.headers["x-geonusantara-cache"] == "HIT"
        assert fake_martin.calls == ["http://tiles:3000/osm_lines/4/10/5"]
        assert fake_martin.timeouts[0].read == MARTIN_TILE_TIMEOUT_SECONDS
        assert fake_martin.timeouts[0].connect == min(
            2.0, float(MARTIN_TILE_TIMEOUT_SECONDS)
        )
