import logging
import threading
from typing import Optional
import clickhouse_connect
from clickhouse_connect.driver.client import Client
from app.config import settings

logger = logging.getLogger("xrecon.clickhouse")

# clickhouse-connect's Client is a blocking, stateful object that is NOT safe
# to share across concurrently-running threads. Because search queries are
# dispatched to a worker threadpool (see search_clickhouse_async), each worker
# thread gets its own lazily-created client via thread-local storage. This
# lets many searches run truly in parallel against ClickHouse instead of
# serializing on a single shared connection.
_thread_local = threading.local()
_init_lock = threading.Lock()
_db_ensured = False


def _ensure_database_once():
    """Create the target database if needed. Done once, guarded by a lock."""
    global _db_ensured
    if _db_ensured:
        return
    with _init_lock:
        if _db_ensured:
            return
        init_client = clickhouse_connect.get_client(
            host=settings.CLICKHOUSE_HOST,
            port=settings.CLICKHOUSE_PORT,
            username=settings.CLICKHOUSE_USER,
            password=settings.CLICKHOUSE_PASSWORD,
            connect_timeout=10,
            send_receive_timeout=60,
        )
        try:
            init_client.command(f"CREATE DATABASE IF NOT EXISTS {settings.CLICKHOUSE_DB}")
        finally:
            init_client.close()
        _db_ensured = True


def get_clickhouse_client() -> Client:
    """Get (or lazily create) a ClickHouse client scoped to the current thread."""
    client: Optional[Client] = getattr(_thread_local, "client", None)
    if client is not None:
        try:
            client.ping()
            return client
        except Exception:
            client = None

    try:
        _ensure_database_once()
        client = clickhouse_connect.get_client(
            host=settings.CLICKHOUSE_HOST,
            port=settings.CLICKHOUSE_PORT,
            username=settings.CLICKHOUSE_USER,
            password=settings.CLICKHOUSE_PASSWORD,
            database=settings.CLICKHOUSE_DB,
            connect_timeout=10,
            send_receive_timeout=120,
        )
        _thread_local.client = client
        logger.info(
            f"[thread={threading.get_ident()}] Connected to ClickHouse at "
            f"{settings.CLICKHOUSE_HOST}:{settings.CLICKHOUSE_PORT}/{settings.CLICKHOUSE_DB}"
        )
        return client
    except Exception as e:
        logger.error(f"Failed to connect to ClickHouse: {e}")
        raise


def is_clickhouse_available() -> bool:
    """Check if ClickHouse is reachable."""
    try:
        c = get_clickhouse_client()
        return c.ping()
    except Exception:
        return False
