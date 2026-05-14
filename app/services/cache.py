"""
app/services/cache.py
─────────────────────────────────────────────────────────────────────────────
Redis Cache-Aside Pattern implementation.

Cache-Aside means:
  1. On READ  → check cache first; on miss, load from DB and populate cache
  2. On WRITE → write to DB first, then invalidate / update cache

This service exposes:
  - get()         : fetch a value (returns None on miss)
  - set()         : store a JSON-serialisable value with optional TTL
  - delete()      : remove a single key
  - delete_pattern(): remove all keys matching a glob pattern (e.g. "products:*")
  - get_or_set()  : convenience helper implementing Cache-Aside in one call

Keys follow the pattern:  <resource>:<id>  e.g. "products:42", "products:all"
─────────────────────────────────────────────────────────────────────────────
Member responsibility: Member 2 (products-categories branch)
"""

import json
from typing import Any, Callable

import redis
from loguru import logger

from app.config import settings

# ─── Redis client (connection pool for thread safety) ────────────────────────
_pool = redis.ConnectionPool.from_url(
    settings.redis_url,
    decode_responses=True,   # Return str not bytes
    max_connections=20,
)

def get_redis_client() -> redis.Redis:
    """Return a Redis client backed by the shared connection pool."""
    return redis.Redis(connection_pool=_pool)


# ─── Cache helpers ────────────────────────────────────────────────────────────

def cache_get(key: str) -> Any | None:
    """
    Retrieve and deserialise a value from Redis.

    Returns:
        The Python object on a cache HIT, or None on a MISS / Redis error.
    """
    try:
        client = get_redis_client()
        raw = client.get(key)
        if raw is None:
            logger.debug("Cache MISS  key={}", key)
            return None
        logger.debug("Cache HIT   key={}", key)
        return json.loads(raw)
    except redis.RedisError as exc:
        # Treat Redis errors as cache misses — never block the request
        logger.warning("Redis GET error key={}: {}", key, exc)
        return None


def cache_set(key: str, value: Any, ttl: int | None = None) -> bool:
    """
    Serialise and store a value in Redis.

    Args:
        key:   Cache key string.
        value: Any JSON-serialisable Python object.
        ttl:   Time-to-live in seconds. Defaults to settings.cache_expire_seconds.

    Returns:
        True on success, False on Redis error.
    """
    expire = ttl if ttl is not None else settings.cache_expire_seconds
    try:
        client = get_redis_client()
        client.setex(key, expire, json.dumps(value, default=str))
        logger.debug("Cache SET   key={} ttl={}s", key, expire)
        return True
    except redis.RedisError as exc:
        logger.warning("Redis SET error key={}: {}", key, exc)
        return False


def cache_delete(key: str) -> bool:
    """
    Remove a single key from Redis (cache invalidation).

    Returns:
        True on success, False on Redis error.
    """
    try:
        client = get_redis_client()
        deleted = client.delete(key)
        logger.debug("Cache DEL   key={} (deleted={})", key, deleted)
        return True
    except redis.RedisError as exc:
        logger.warning("Redis DEL error key={}: {}", key, exc)
        return False


def cache_delete_pattern(pattern: str) -> int:
    """
    Remove all keys matching a glob pattern via SCAN + DEL.
    Uses SCAN instead of KEYS to avoid blocking Redis on large datasets.

    Args:
        pattern: Glob pattern, e.g. "products:*"

    Returns:
        Number of keys deleted.
    """
    deleted_count = 0
    try:
        client = get_redis_client()
        cursor = 0
        while True:
            cursor, keys = client.scan(cursor=cursor, match=pattern, count=100)
            if keys:
                client.delete(*keys)
                deleted_count += len(keys)
            if cursor == 0:
                break
        logger.debug("Cache DEL pattern={} deleted={}", pattern, deleted_count)
    except redis.RedisError as exc:
        logger.warning("Redis SCAN/DEL error pattern={}: {}", pattern, exc)
    return deleted_count


def cache_get_or_set(
    key: str,
    loader: Callable[[], Any],
    ttl: int | None = None,
) -> Any:
    """
    Cache-Aside helper: return cached value or load from DB and cache it.

    Args:
        key:    Cache key.
        loader: Zero-argument callable that queries the database and returns
                a JSON-serialisable value (typically a .model_dump() call).
        ttl:    Override the default TTL.

    Returns:
        Cached or freshly loaded value.
    """
    cached = cache_get(key)
    if cached is not None:
        return cached

    # Cache miss — load from DB
    value = loader()
    cache_set(key, value, ttl)
    return value


def check_redis_health() -> dict:
    """
    Ping Redis and return a health-check dict for the dashboard.
    """
    try:
        client = get_redis_client()
        client.ping()
        info = client.info("memory")
        return {
            "status": "healthy",
            "used_memory_human": info.get("used_memory_human", "unknown"),
        }
    except redis.RedisError as exc:
        return {"status": "unhealthy", "error": str(exc)}