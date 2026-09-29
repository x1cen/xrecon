import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta
from typing import Optional, List, Tuple, Dict, Any
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import ApiToken, TokenUsageLog, Dataset
from app.schemas.token import (
    CreateTokenRequest,
    UpdateTokenRequest,
    TokenResponse,
    TokenCreateResponse,
    TokenDetailResponse,
    TokenUsageDocResponse,
)
from app.services.redis_service import (
    cache_token_auth,
    get_cached_token_auth,
    invalidate_token_cache,
    get_cached_rate_limits,
    get_cached_search_logs,
)

# Placeholder shown in sample code on public pages — the real key is never
# embedded in shared docs; clients paste their own out-of-band key.
SAMPLE_KEY_PLACEHOLDER = "YOUR_API_KEY"


def hash_api_key(api_key: str) -> str:
    """Hash API key using SHA-256."""
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


def generate_api_key() -> str:
    """Generate high-entropy API key."""
    return f"xrk_{secrets.token_urlsafe(32)}"


def mask_api_key(token: ApiToken) -> str:
    """Display-safe representation of the stored key (prefix only)."""
    prefix = token.api_key_prefix or "xrk_..."
    return f"{prefix}•••• (hashed — regenerate to issue a new key)"


def build_token_response(
    token: ApiToken, h: int = 0, d: int = 0, w: int = 0, raw_api_key: Optional[str] = None
) -> TokenResponse:
    """
    Build standardized TokenResponse with remaining limits and unlimited flag.

    The plaintext key is NEVER included from storage — only an explicit
    `raw_api_key` (returned exactly once at creation/rotation) is echoed back.
    """
    is_unlimited = (
        (token.rate_limit_hourly or 0) == 0
        and (token.rate_limit_daily or 0) == 0
        and (token.rate_limit_weekly or 0) == 0
    )
    rem_h = max(0, token.rate_limit_hourly - h) if token.rate_limit_hourly and token.rate_limit_hourly > 0 else None
    rem_d = max(0, token.rate_limit_daily - d) if token.rate_limit_daily and token.rate_limit_daily > 0 else None
    rem_w = max(0, token.rate_limit_weekly - w) if token.rate_limit_weekly and token.rate_limit_weekly > 0 else None

    return TokenResponse(
        id=token.id,
        token_uuid=token.token_uuid,
        api_key_prefix=token.api_key_prefix,
        api_key=raw_api_key if raw_api_key else mask_api_key(token),
        name=token.name,
        is_active=token.is_active,
        allowed_datasets=token.allowed_datasets,
        rate_limit_hourly=token.rate_limit_hourly or 0,
        rate_limit_daily=token.rate_limit_daily or 0,
        rate_limit_weekly=token.rate_limit_weekly or 0,
        is_unlimited=is_unlimited,
        expires_at=token.expires_at,
        created_at=token.created_at,
        last_used_at=token.last_used_at,
        total_requests=token.total_requests or 0,
        current_hourly_usage=h,
        current_daily_usage=d,
        current_weekly_usage=w,
        remaining_hourly=rem_h,
        remaining_daily=rem_d,
        remaining_weekly=rem_w,
    )


async def create_new_token(
    db: AsyncSession, req: CreateTokenRequest, base_url: str = "http://localhost:8000"
) -> Tuple[ApiToken, str]:
    """Create a new API token. Only the hash + prefix are persisted; the raw
    key is returned once to the caller for one-time display."""
    token_uuid = str(uuid.uuid4())
    raw_api_key = generate_api_key()
    key_hash = hash_api_key(raw_api_key)
    prefix = raw_api_key[:12] + "..."

    # Check if unlimited was requested
    if req.unlimited_rate_limits:
        h_lim = 0
        d_lim = 0
        w_lim = 0
    else:
        h_lim = req.rate_limit_hourly or 0
        d_lim = req.rate_limit_daily or 0
        w_lim = req.rate_limit_weekly or 0

    token = ApiToken(
        token_uuid=token_uuid,
        api_key_hash=key_hash,
        api_key_prefix=prefix,
        api_key=None,
        name=req.name,
        is_active=True,
        allowed_datasets=req.allowed_datasets,
        rate_limit_hourly=h_lim,
        rate_limit_daily=d_lim,
        rate_limit_weekly=w_lim,
        expires_at=req.expires_at,
        created_at=datetime.utcnow(),
    )
    db.add(token)
    await db.commit()
    await db.refresh(token)
    return token, raw_api_key


async def verify_token_credentials(
    db: AsyncSession, token_uuid: str, provided_key: str
) -> Optional[ApiToken]:
    """Verify token credentials with Redis caching to avoid Postgres bottlenecks."""
    key_hash = hash_api_key(provided_key.strip())

    # 1. Fast Redis cache check
    cached = get_cached_token_auth(token_uuid, key_hash)
    if cached is not None:
        # Load from DB or return cached token representation
        result = await db.execute(
            select(ApiToken).where(ApiToken.token_uuid == token_uuid)
        )
        token = result.scalar_one_or_none()
        # Re-check expiry on the cache path too — a cached hit must not extend
        # the life of an expired token by the cache TTL.
        if (
            token
            and token.is_active
            and not (token.expires_at and token.expires_at < datetime.utcnow())
        ):
            return token

    # 2. Database verification
    result = await db.execute(
        select(ApiToken).where(
            ApiToken.token_uuid == token_uuid,
            ApiToken.is_active == True,
        )
    )
    token = result.scalar_one_or_none()
    if not token:
        return None

    # Check expiration
    if token.expires_at and token.expires_at < datetime.utcnow():
        return None

    # Verify key hash (constant-time comparison)
    if not hmac.compare_digest(token.api_key_hash or "", key_hash):
        return None

    # Cache positive authentication in Redis for 5 minutes
    cache_token_auth(
        token_uuid,
        key_hash,
        {"id": token.id, "uuid": token.token_uuid, "name": token.name},
        ttl_sec=300,
    )

    return token


async def get_token_usage_stats(
    db: AsyncSession, token_id: int
) -> Tuple[int, int, int]:
    """Get current usage in last hour, day, and week (Redis cached or DB count)."""
    # 1. Check Redis in-memory counters first
    cached = get_cached_rate_limits(token_id)
    if cached is not None and any(cached):
        return cached

    now = datetime.utcnow()
    one_hour_ago = now - timedelta(hours=1)
    one_day_ago = now - timedelta(days=1)
    one_week_ago = now - timedelta(days=7)

    # Hourly count
    h_res = await db.execute(
        select(func.count(TokenUsageLog.id)).where(
            and_(
                TokenUsageLog.token_id == token_id,
                TokenUsageLog.timestamp >= one_hour_ago,
            )
        )
    )
    hourly = h_res.scalar() or 0

    # Daily count
    d_res = await db.execute(
        select(func.count(TokenUsageLog.id)).where(
            and_(
                TokenUsageLog.token_id == token_id,
                TokenUsageLog.timestamp >= one_day_ago,
            )
        )
    )
    daily = d_res.scalar() or 0

    # Weekly count
    w_res = await db.execute(
        select(func.count(TokenUsageLog.id)).where(
            and_(
                TokenUsageLog.token_id == token_id,
                TokenUsageLog.timestamp >= one_week_ago,
            )
        )
    )
    weekly = w_res.scalar() or 0

    return hourly, daily, weekly


async def get_token_detail_analytics(
    db: AsyncSession, token: ApiToken, base_url: str = ""
) -> TokenDetailResponse:
    """
    Generate comprehensive analytics, last 100 search logs (24h retention),
    hourly query volume points for graph, and latency distribution.
    """
    h, d, w = await get_token_usage_stats(db, token.id)
    token_resp = build_token_response(token, h, d, w)

    # 1. Fetch last 100 searches (Redis 24h cache first)
    recent_searches = get_cached_search_logs(token.token_uuid, limit=100)

    # Fallback to DB logs if Redis is cold
    if not recent_searches:
        now = datetime.utcnow()
        day_ago = now - timedelta(hours=24)
        db_logs_res = await db.execute(
            select(TokenUsageLog)
            .where(
                and_(
                    TokenUsageLog.token_id == token.id,
                    TokenUsageLog.timestamp >= day_ago,
                )
            )
            .order_by(TokenUsageLog.timestamp.desc())
            .limit(100)
        )
        db_logs = db_logs_res.scalars().all()
        recent_searches = [
            {
                "query": log.field or "search",
                "dataset_id": log.dataset_id or "-",
                "field": log.field or "all",
                "match_type": "contains",
                "latency_ms": log.latency_ms or 0.0,
                "status_code": log.status_code or 200,
                "timestamp": log.timestamp.isoformat() if log.timestamp else now.isoformat(),
                "ip_address": log.ip_address,
            }
            for log in db_logs
        ]

    # 2. Hourly Graph traffic datapoints over last 24 hours
    now = datetime.utcnow()
    hourly_traffic = []
    status_counts = {"200": 0, "429": 0}
    total_lat = 0.0
    valid_lat_count = 0

    # Build hourly buckets
    hours_map = {}
    for i in range(23, -1, -1):
        slot_dt = now - timedelta(hours=i)
        slot_label = slot_dt.strftime("%H:00")
        hours_map[slot_label] = 0

    for s in recent_searches:
        code_str = str(s.get("status_code", 200))
        status_counts[code_str] = status_counts.get(code_str, 0) + 1

        lat = float(s.get("latency_ms", 0.0))
        if lat > 0:
            total_lat += lat
            valid_lat_count += 1

        # Map to bucket
        ts_str = s.get("timestamp")
        if ts_str:
            try:
                dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                label = dt.strftime("%H:00")
                if label in hours_map:
                    hours_map[label] += 1
            except Exception:
                pass

    for label, count in hours_map.items():
        hourly_traffic.append({"hour": label, "queries": count})

    avg_latency = round(total_lat / valid_lat_count, 2) if valid_lat_count > 0 else 2.5

    # client_url is a frontend route — use a placeholder that frontend will replace with window.origin
    client_url = f"__FRONTEND_ORIGIN__/token/{token.token_uuid}/detail"
    client_usage_url = f"__FRONTEND_ORIGIN__/token/{token.token_uuid}/usage"
    api_base = base_url.rstrip("/") if base_url else ""
    sample_url = f"{api_base}/api/v1/{token.token_uuid}/search?dataset_id=DATASET_ID&q=QUERY"
    curl_cmd = f'curl -X GET "{sample_url}" -H "X-API-Key: {SAMPLE_KEY_PLACEHOLDER}"'

    return TokenDetailResponse(
        token=token_resp,
        recent_searches=recent_searches[:100],
        hourly_traffic=hourly_traffic,
        status_distribution=status_counts,
        avg_latency_ms=avg_latency,
        client_detail_url=client_url,
        client_usage_url=client_usage_url,
        sample_search_url=sample_url,
        sample_curl_command=curl_cmd,
    )


async def regenerate_token_api_key(
    db: AsyncSession, token_id: int
) -> Tuple[ApiToken, str]:
    """
    Revoke current API key and issue a new secret API key for the token.
    Invalidates existing Redis auth cache immediately. Only the hash + prefix
    are persisted; the raw key is returned once to the admin.
    """
    result = await db.execute(select(ApiToken).where(ApiToken.id == token_id))
    token = result.scalar_one_or_none()
    if not token:
        raise ValueError(f"Token {token_id} not found")

    new_key = generate_api_key()
    token.api_key = None
    token.api_key_hash = hash_api_key(new_key)
    token.api_key_prefix = new_key[:12] + "..."

    await db.commit()
    await db.refresh(token)

    invalidate_token_cache(token.token_uuid)
    return token, new_key


async def get_token_usage_doc(
    db: AsyncSession, token: ApiToken, base_url: str = ""
) -> TokenUsageDocResponse:
    """
    Generate comprehensive, interactive API documentation data for a token holder,
    including available datasets, exact code snippets, and curl commands.
    """
    h, d, w = await get_token_usage_stats(db, token.id)
    token_resp = build_token_response(token, h, d, w)

    api_base = base_url.rstrip("/") if base_url else "http://localhost:8000"

    # Query ready datasets that this token is allowed to access
    ds_query = select(Dataset).where(Dataset.status == "ready")
    if token.allowed_datasets:
        ds_query = ds_query.where(Dataset.dataset_id.in_(token.allowed_datasets))
    ds_res = await db.execute(ds_query)
    datasets = ds_res.scalars().all()

    def _clean_schema_info(raw_schema):
        clean = []
        for c in (raw_schema or []):
            samples = []
            for s in c.get("sample_values", [])[:3]:
                s_str = str(s).strip()
                if len(s_str) > 60:
                    s_str = s_str[:57] + "..."
                samples.append(s_str)
            clean.append({
                "name": c.get("name"),
                "type": c.get("type"),
                "clickhouse_type": c.get("clickhouse_type"),
                "nullable": c.get("nullable", True),
                "sample_values": samples,
            })
        return clean

    datasets_meta = [
        {
            "dataset_id": d.dataset_id,
            "display_name": d.display_name,
            "description": d.description,
            "total_rows": d.total_rows,
            "schema_info": _clean_schema_info(d.schema_info),
            "indexed_columns": d.indexed_columns or [],
            "display_columns": d.display_columns or [],
        }
        for d in datasets
    ]

    sample_ds = datasets[0].dataset_id if datasets else "sample_dataset"
    sample_field = datasets[0].indexed_columns[0] if (datasets and datasets[0].indexed_columns) else "q"
    sample_key = SAMPLE_KEY_PLACEHOLDER

    curl_get = (
        f'curl -X GET "{api_base}/api/v1/{token.token_uuid}/search?dataset_id={sample_ds}&q=TEST_QUERY&match_type=contains&page=1&page_size=25" \\\n'
        f'     -H "X-API-Key: {sample_key}"'
    )

    curl_post = (
        f'curl -X POST "{api_base}/api/v1/{token.token_uuid}/search" \\\n'
        f'     -H "X-API-Key: {sample_key}" \\\n'
        f'     -H "Content-Type: application/json" \\\n'
        f'     -d \'{{ "dataset_id": "{sample_ds}", "query": "TEST_QUERY", "match_type": "contains", "page": 1, "page_size": 25 }}\''
    )

    python_code = f"""import requests

url = "{api_base}/api/v1/{token.token_uuid}/search"
headers = {{
    "X-API-Key": "{sample_key}",
    "Content-Type": "application/json"
}}
payload = {{
    "dataset_id": "{sample_ds}",
    "query": "TEST_QUERY",
    "match_type": "contains",
    "page": 1,
    "page_size": 25
}}

response = requests.post(url, json=payload, headers=headers)
data = response.json()
print(f"Total found: {{data.get('total')}} in {{data.get('took_ms')}}ms")
for row in data.get("results", []):
    print(row)
"""

    js_code = f"""const response = await fetch("{api_base}/api/v1/{token.token_uuid}/search", {{
  method: "POST",
  headers: {{
    "X-API-Key": "{sample_key}",
    "Content-Type": "application/json"
  }},
  body: JSON.stringify({{
    dataset_id: "{sample_ds}",
    query: "TEST_QUERY",
    match_type: "contains",
    page: 1,
    page_size: 25
  }})
}});

const data = await response.json();
console.log(`Found ${{data.total}} records in ${{data.took_ms}}ms`);
console.table(data.results);
"""

    client_url = f"__FRONTEND_ORIGIN__/token/{token.token_uuid}/detail"

    return TokenUsageDocResponse(
        token=token_resp,
        api_base_url=api_base,
        available_datasets=datasets_meta,
        client_detail_url=client_url,
        sample_curl_get=curl_get,
        sample_curl_post=curl_post,
        sample_python_requests=python_code,
        sample_javascript_fetch=js_code,
    )
