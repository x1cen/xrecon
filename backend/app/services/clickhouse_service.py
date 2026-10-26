import asyncio
import datetime
import gc
import logging
import os
import re
import time
from typing import List, Dict, Any, Optional, Tuple
import pyarrow as pa
import pyarrow.parquet as pq
from sqlalchemy import select, update
from app.config import settings
from app.db.clickhouse import get_clickhouse_client, is_clickhouse_available
from app.db.session import AsyncSessionLocal
from app.db.models import Dataset

logger = logging.getLogger("xrecon.clickhouse_service")

# A ClickHouse query is a blocking network I/O call. Running it directly inside
# an `async def` request handler would block the single-threaded asyncio event
# loop and stall every other concurrent request on this worker process. Under
# high request volume that turns "sub-10ms ClickHouse" into a serialized queue.
# `asyncio.to_thread` (Python 3.9+) dispatches the call onto the default
# executor's worker threadpool so many searches can execute concurrently.
_SEARCH_THREADPOOL_SIZE_HINT = 64


def get_safe_table_name(dataset_id: str) -> str:
    """Format safe table name for ClickHouse."""
    clean = re.sub(r"[^a-zA-Z0-9_]+", "_", dataset_id).lower()
    return f"ds_{clean}"


def sanitize_column_name(col: str) -> str:
    """Sanitize column name for ClickHouse SQL."""
    return re.sub(r"[^a-zA-Z0-9_]+", "_", col)


def create_clickhouse_table(
    dataset_id: str,
    schema_info: List[Dict[str, Any]],
    indexed_columns: List[str],
    order_by_columns: Optional[List[str]] = None,
) -> str:
    """Create ClickHouse table with appropriate MergeTree engine and skip indices."""
    client = get_clickhouse_client()
    table_name = get_safe_table_name(dataset_id)

    col_definitions = []
    for col in schema_info:
        c_name = sanitize_column_name(col["name"])
        c_type = col.get("clickhouse_type", "String")
        # Store as Nullable or standard type
        col_definitions.append(f"`{c_name}` Nullable({c_type})")

    # Build secondary indices for indexed columns
    index_definitions = []
    for idx_col in indexed_columns:
        clean_idx = sanitize_column_name(idx_col)
        # Use bloom_filter for fast string matching & skip-indexing
        index_definitions.append(
            f"INDEX `idx_{clean_idx}` `{clean_idx}` TYPE bloom_filter() GRANULARITY 1"
        )

    # Determine ORDER BY clause
    # If order_by_columns are specified, use them; otherwise use first 1 or 2 indexed columns
    order_source = (
        order_by_columns
        if (order_by_columns and len(order_by_columns) > 0)
        else indexed_columns
    )
    valid_order_cols = [
        f"`{sanitize_column_name(c)}`" for c in order_source[:2] if c
    ]
    if valid_order_cols:
        # In ClickHouse, ORDER BY expressions cannot contain nullable columns directly
        # or we wrap with assumeNotNull
        order_clause = f"ORDER BY ({', '.join(valid_order_cols)})"
    else:
        order_clause = "ORDER BY tuple()"

    all_defs = col_definitions + index_definitions
    columns_sql = ",\n    ".join(all_defs)

    create_sql = f"""
    CREATE TABLE IF NOT EXISTS `{settings.CLICKHOUSE_DB}`.`{table_name}` (
        {columns_sql}
    )
    ENGINE = MergeTree()
    {order_clause}
    SETTINGS allow_nullable_key = 1, index_granularity = 8192;
    """

    logger.info(f"Creating ClickHouse table {table_name}")
    client.command(create_sql)
    return table_name


def sync_clickhouse_indices(
    table_name: str,
    old_indexed: List[str],
    new_indexed: List[str],
):
    """Dynamically add or drop bloom filter indexes in ClickHouse table."""
    try:
        client = get_clickhouse_client()
        to_add = set(new_indexed) - set(old_indexed)
        to_drop = set(old_indexed) - set(new_indexed)

        for col in to_add:
            clean_idx = sanitize_column_name(col)
            try:
                client.command(
                    f"ALTER TABLE `{settings.CLICKHOUSE_DB}`.`{table_name}` "
                    f"ADD INDEX IF NOT EXISTS `idx_{clean_idx}` `{clean_idx}` TYPE bloom_filter() GRANULARITY 1"
                )
                client.command(
                    f"ALTER TABLE `{settings.CLICKHOUSE_DB}`.`{table_name}` "
                    f"MATERIALIZE INDEX `idx_{clean_idx}`"
                )
            except Exception as e:
                logger.warning(f"Could not add bloom filter index for {col}: {e}")

        for col in to_drop:
            clean_idx = sanitize_column_name(col)
            try:
                client.command(
                    f"ALTER TABLE `{settings.CLICKHOUSE_DB}`.`{table_name}` "
                    f"DROP INDEX IF EXISTS `idx_{clean_idx}`"
                )
            except Exception as e:
                logger.warning(f"Could not drop bloom filter index for {col}: {e}")
    except Exception as e:
        logger.warning(f"Failed to sync ClickHouse indices: {e}")


async def run_ingestion_task(dataset_id: str):
    """
    Background worker that streams rows from local Parquet into ClickHouse
    and tracks progress in PostgreSQL.
    """
    async with AsyncSessionLocal() as db:
        res = await db.execute(
            select(Dataset).where(Dataset.dataset_id == dataset_id)
        )
        dataset = res.scalar_one_or_none()
        if not dataset:
            logger.error(f"Dataset {dataset_id} not found for ingestion")
            return

        dataset.status = "indexing"
        dataset.indexed_rows = 0
        dataset.progress_percent = 0.0
        await db.commit()

        file_path = dataset.file_path
        table_name = dataset.clickhouse_table
        total_rows = dataset.total_rows or 1

    try:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Parquet file {file_path} not found on disk")

        client = get_clickhouse_client()

        # Truncate table to ensure idempotent clean ingestion if retried or resumed after a crash
        try:
            client.command(f"TRUNCATE TABLE IF EXISTS `{settings.CLICKHOUSE_DB}`.`{table_name}`")
        except Exception as e:
            logger.warning(f"Could not truncate table {table_name}: {e}")

        parquet_file = pq.ParquetFile(file_path)
        col_names = parquet_file.schema_arrow.names
        sanitized_cols = [sanitize_column_name(c) for c in col_names]

        indexed_rows = 0
        last_update_time = time.time()
        num_row_groups = parquet_file.num_row_groups

        if num_row_groups > 0:
            for rg_idx in range(num_row_groups):
                tbl = parquet_file.read_row_group(rg_idx)
                tbl = tbl.rename_columns(sanitized_cols)

                client.insert_arrow(
                    table=table_name,
                    arrow_table=tbl,
                    database=settings.CLICKHOUSE_DB,
                )

                row_count = len(tbl)
                indexed_rows += row_count
                del tbl

                now = time.time()
                if now - last_update_time >= 1.5 or indexed_rows >= total_rows:
                    progress = min(100.0, round((indexed_rows / total_rows) * 100, 2))
                    async with AsyncSessionLocal() as db:
                        await db.execute(
                            update(Dataset)
                            .where(Dataset.dataset_id == dataset_id)
                            .values(
                                indexed_rows=indexed_rows,
                                progress_percent=progress,
                            )
                        )
                        await db.commit()
                    last_update_time = now

                if rg_idx % 20 == 0:
                    gc.collect()

                # Yield control so event loop remains responsive
                await asyncio.sleep(0.001)
        else:
            # Fallback for unchunked files
            batch_size = 50_000
            for batch in parquet_file.iter_batches(batch_size=batch_size):
                tbl = pa.Table.from_batches([batch])
                tbl = tbl.rename_columns(sanitized_cols)
                client.insert_arrow(
                    table=table_name,
                    arrow_table=tbl,
                    database=settings.CLICKHOUSE_DB,
                )
                row_count = len(batch)
                indexed_rows += row_count
                del tbl, batch

                now = time.time()
                if now - last_update_time >= 1.5 or indexed_rows >= total_rows:
                    progress = min(100.0, round((indexed_rows / total_rows) * 100, 2))
                    async with AsyncSessionLocal() as db:
                        await db.execute(
                            update(Dataset)
                            .where(Dataset.dataset_id == dataset_id)
                            .values(
                                indexed_rows=indexed_rows,
                                progress_percent=progress,
                            )
                        )
                        await db.commit()
                    last_update_time = now

                await asyncio.sleep(0.001)

        # Mark as completed
        async with AsyncSessionLocal() as db:
            await db.execute(
                update(Dataset)
                .where(Dataset.dataset_id == dataset_id)
                .values(
                    status="ready",
                    indexed_rows=indexed_rows,
                    progress_percent=100.0,
                    indexed_at=datetime.datetime.utcnow(),
                    error_message=None,
                )
            )
            await db.commit()
        # Ready to search now — drop the stale cached row (if any) so the
        # new status/columns are visible immediately instead of after TTL expiry.
        from app.services.dataset_cache import invalidate_dataset_cache
        invalidate_dataset_cache(dataset_id)
        logger.info(f"Ingestion completed for dataset {dataset_id}: {indexed_rows} rows.")

    except Exception as e:
        logger.exception(f"Error during ingestion for dataset {dataset_id}: {e}")
        async with AsyncSessionLocal() as db:
            await db.execute(
                update(Dataset)
                .where(Dataset.dataset_id == dataset_id)
                .values(
                    status="failed",
                    error_message=str(e),
                )
            )
            await db.commit()


def search_clickhouse(
    table_name: str,
    indexed_columns: List[str],
    query: str,
    field: Optional[str] = None,
    match_type: str = "contains",
    page: int = 1,
    page_size: int = 25,
    sort_by: Optional[str] = None,
    sort_order: str = "asc",
    projected_columns: Optional[List[str]] = None,
    custom_offset: Optional[int] = None,
    custom_limit: Optional[int] = None,
) -> Tuple[int, List[Dict[str, Any]], float]:
    """
    Execute high-speed search in ClickHouse.
    Returns: (total_count, results, execution_time_ms)
    """
    client = get_clickhouse_client()
    start_time = time.perf_counter()

    # Determine which columns to search across
    if field and field in indexed_columns:
        search_cols = [field]
    else:
        search_cols = indexed_columns

    if not search_cols:
        raise ValueError("No indexed columns available to search on")

    conditions = []
    parameters: Dict[str, Any] = {"q": query}

    for idx, col in enumerate(search_cols):
        s_col = sanitize_column_name(col)
        param_name = f"q_{idx}"
        if match_type == "exact":
            conditions.append(f"`{s_col}` = %({param_name})s")
            parameters[param_name] = query
        elif match_type == "prefix":
            conditions.append(f"startsWith(toString(`{s_col}`), %({param_name})s)")
            parameters[param_name] = query
        else:  # contains
            conditions.append(
                f"positionCaseInsensitive(toString(`{s_col}`), %({param_name})s) > 0"
            )
            parameters[param_name] = query

    where_clause = " OR ".join(conditions)

    # Columns to select
    if projected_columns:
        select_cols_sql = ", ".join(
            [f"`{sanitize_column_name(c)}`" for c in projected_columns]
        )
    else:
        select_cols_sql = "*"

    # Order by clause
    order_clause = ""
    if sort_by:
        s_sort = sanitize_column_name(sort_by)
        direction = "DESC" if sort_order.lower() == "desc" else "ASC"
        order_clause = f"ORDER BY `{s_sort}` {direction}"

    if custom_offset is not None and custom_limit is not None:
        offset = max(0, int(custom_offset))
        limit = max(1, int(custom_limit))
    else:
        offset = max(0, (page - 1) * page_size)
        limit = max(1, page_size)

    parameters["limit"] = limit
    parameters["offset"] = offset

    # Count query
    count_sql = f"""
    SELECT count() as total
    FROM `{settings.CLICKHOUSE_DB}`.`{table_name}`
    WHERE {where_clause}
    """
    count_res = client.query(count_sql, parameters=parameters)
    total_count = count_res.first_row[0] if count_res.result_rows else 0

    # Data query
    data_sql = f"""
    SELECT {select_cols_sql}
    FROM `{settings.CLICKHOUSE_DB}`.`{table_name}`
    WHERE {where_clause}
    {order_clause}
    LIMIT %(limit)s OFFSET %(offset)s
    """
    data_res = client.query(data_sql, parameters=parameters)

    # Format result rows into dictionaries
    results: List[Dict[str, Any]] = []
    col_names = data_res.column_names
    for row in data_res.result_rows:
        results.append(dict(zip(col_names, row)))

    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
    return total_count, results, elapsed_ms


async def search_clickhouse_async(
    table_name: str,
    indexed_columns: List[str],
    query: str,
    field: Optional[str] = None,
    match_type: str = "contains",
    page: int = 1,
    page_size: int = 25,
    sort_by: Optional[str] = None,
    sort_order: str = "asc",
    projected_columns: Optional[List[str]] = None,
    custom_offset: Optional[int] = None,
    custom_limit: Optional[int] = None,
) -> Tuple[int, List[Dict[str, Any]], float]:
    """
    Non-blocking wrapper around `search_clickhouse`. Runs the blocking
    ClickHouse network call in a worker thread so the asyncio event loop stays
    free to serve other concurrent requests — essential for handling many
    simultaneous search requests without one slow query stalling the rest.
    """
    return await asyncio.to_thread(
        search_clickhouse,
        table_name=table_name,
        indexed_columns=indexed_columns,
        query=query,
        field=field,
        match_type=match_type,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
        projected_columns=projected_columns,
        custom_offset=custom_offset,
        custom_limit=custom_limit,
    )
