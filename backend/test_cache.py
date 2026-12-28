import asyncio

from app.cache import RedisCache


class MemoryRedis:
    def __init__(self):
        self.items = {}
        self.ttls = {}

    async def ping(self):
        return True

    async def get(self, key):
        return self.items.get(key)

    async def set(self, key, value, ex):
        self.items[key] = bytes(value)
        self.ttls[key] = ex
        return True

    async def delete(self, key):
        self.items.pop(key, None)
        return 1

    async def aclose(self):
        return None


class UnavailableRedis(MemoryRedis):
    async def get(self, key):
        raise OSError("Redis unreachable")


def test_binary_cache_miss_then_hit_respects_ttl():
    async def run():
        client = MemoryRedis()
        cache = RedisCache(client)
        calls = 0

        async def load_tile():
            nonlocal calls
            calls += 1
            return b"mvt-payload"

        first, first_status = await cache.get_or_load_bytes(
            "tile:1/0/0", 73, "mvt", load_tile
        )
        second, second_status = await cache.get_or_load_bytes(
            "tile:1/0/0", 73, "mvt", load_tile
        )

        assert first == second == b"mvt-payload"
        assert first_status == "MISS"
        assert second_status == "HIT"
        assert client.ttls["tile:1/0/0"] == 73
        assert calls == 1

    asyncio.run(run())


def test_json_cache_serializes_values_and_falls_back_when_redis_is_unavailable():
    async def run():
        cache = RedisCache(UnavailableRedis(), retry_interval_seconds=0.01)
        calls = 0

        async def load_metadata():
            nonlocal calls
            calls += 1
            return {"sources": ["osm_lines"]}

        value, cache_status = await cache.get_or_load_json(
            "metadata:catalog", 300, "metadata", load_metadata
        )
        assert value == {"sources": ["osm_lines"]}
        assert cache_status == "BYPASS"
        assert calls == 1

    asyncio.run(run())


def test_oversized_tile_is_served_without_being_cached():
    async def run():
        client = MemoryRedis()
        cache = RedisCache(client)

        async def load_tile():
            return b"large tile"

        value, cache_status = await cache.get_or_load_bytes(
            "tile:large", 60, "mvt", load_tile, max_value_bytes=3
        )
        assert value == b"large tile"
        assert cache_status == "BYPASS"
        assert "tile:large" not in client.items

    asyncio.run(run())
