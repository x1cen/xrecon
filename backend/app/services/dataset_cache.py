import json
import logging
from typing import Optional, Dict, Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import Dataset
from app.services.redis_service import get_redis_client, _mark_redis_dead

logger = logging.getLogger("xrecon.dataset_cache")

# Dataset rows change rarely (edit/reindex actions), but are read on the hot
# path of *every single search request*. Caching the row for a short TTL in
# Redis removes a Postgres round-trip from that hot path entirely under
# sustained high traffic, while still picking up edits within a few seconds.
DATASET_CACHE_TTL_SEC = 30
_CACHE_KEY_PREFIX = "xrecon:dataset:"

# Fallback in-process cache used only if Redis itself is unavailable, so a
# Redis outage degrades to "slightly stale reads from RAM" instead of forcing
# every search back onto Postgres.
_local_cache: Dict[str, tuple] = {}
_LOCAL_CACHE_MAX = 500


def _dataset_to_dict(ds: Dataset) -> Dict[str, Any]:
    return {
        "dataset_id": ds.dataset_id,
        "display_name": ds.display_name,
        "clickhouse_table": ds.clickhouse_table,
        "status": ds.status,
        "progress_percent": ds.progress_percent,
        "indexed_columns": ds.indexed_columns or [],
        "order_by_columns": ds.order_by_columns or [],
        "order_by_direction": ds.order_by_direction or "asc",
        "display_columns": ds.display_columns or [],
        "schema_info": ds.schema_info or [],
    }


async def get_dataset_cached(db: AsyncSession, dataset_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch dataset metadata needed for the search hot path, preferring a Redis
    cache entry over a Postgres query. Falls back transparently to Postgres
    (and repopulates the cache) on a cache miss or Redis outage.
    """
    cache_key = f"{_CACHE_KEY_PREFIX}{dataset_id}"

    client = get_redis_client()
    if client:
        try:
            cached = client.get(cache_key)
            if cached:
                return json.loads(cached)
        except Exception as e:
            logger.warning(f"Dataset cache read error: {e}")
            _mark_redis_dead()
            client = None
    else:
        import time
        entry = _local_cache.get(dataset_id)
        if entry and time.time() < entry[0]:
            return entry[1]

    result = await db.execute(select(Dataset).where(Dataset.dataset_id == dataset_id))
    ds = result.scalar_one_or_none()
    if not ds:
        return None

    data = _dataset_to_dict(ds)

    client = get_redis_client()
    if client:
        try:
            client.setex(cache_key, DATASET_CACHE_TTL_SEC, json.dumps(data))
        except Exception:
            pass
    else:
        import time
        if len(_local_cache) > _LOCAL_CACHE_MAX:
            for k in list(_local_cache.keys())[: len(_local_cache) - _LOCAL_CACHE_MAX]:
                _local_cache.pop(k, None)
        _local_cache[dataset_id] = (time.time() + DATASET_CACHE_TTL_SEC, data)

    return data


def invalidate_dataset_cache(dataset_id: str):
    """Call after any dataset mutation (create/update/reindex/delete) so
    subsequent searches don't read stale metadata for the TTL window."""
    cache_key = f"{_CACHE_KEY_PREFIX}{dataset_id}"
    client = get_redis_client()
    if client:
        try:
            client.delete(cache_key)
        except Exception:
            pass
    _local_cache.pop(dataset_id, None)
