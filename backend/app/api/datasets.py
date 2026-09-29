import asyncio
import datetime
import glob
import logging
import os
from typing import List, Optional, Dict, Any
import pyarrow.parquet as pq
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Response, Query
from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.db.models import Dataset, User
from app.db.clickhouse import get_clickhouse_client
from app.schemas.dataset import (
    InspectParquetRequest,
    ParquetInspectionResponse,
    CreateDatasetRequest,
    UpdateDatasetRequest,
    ReindexDatasetRequest,
    AutoIndexAllRequest,
    AutoIndexItemResult,
    AutoIndexAllResponse,
    DetectedUnindexedFile,
    DetectedUnindexedResponse,
    QuickIndexFileRequest,
    DatasetResponse,
)
from app.services.parquet_service import (
    inspect_parquet_file,
    calculate_file_sha256,
    generate_suggested_names,
    format_bytes,
)
from app.services.clickhouse_service import (
    create_clickhouse_table,
    run_ingestion_task,
    get_safe_table_name,
    sync_clickhouse_indices,
)
from app.services.dataset_cache import invalidate_dataset_cache
from app.api.deps import get_current_active_user, get_current_superuser
from app.input_utils import confine_to_base_dir, escape_like
from app.services.admin_log_service import record_admin_action
from app.logging_config import log_security_event
from app.config import settings

logger = logging.getLogger("xrecon.datasets")

router = APIRouter(prefix="/datasets", tags=["Datasets"])


def check_and_resolve_parquet_file(file_path: str) -> str:
    """
    Validate that a Parquet file exists, is accessible, has .parquet extension,
    is non-empty, and can be read by pyarrow.
    Returns the resolved absolute path.
    """
    if not file_path or not file_path.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="مسیر فایل parquet نمی‌تواند خالی باشد (Parquet file path cannot be empty).",
        )

    clean_path = file_path.strip().strip('"').strip("'")

    # Path confinement: only files inside PARQUETS_DIR may be ingested. This
    # blocks absolute paths elsewhere on disk and `..` traversal, and closes
    # the file-existence oracle.
    confined = confine_to_base_dir(clean_path, settings.PARQUETS_DIR) if settings.RESTRICT_PARQUETS_TO_DIR else None
    if settings.RESTRICT_PARQUETS_TO_DIR and confined is None:
        log_security_event(
            "parquet_path_blocked",
            level=30,
            requested=file_path,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="فایل باید داخل پوشه parquets تعریف‌شده در سیستم باشد (Path outside the configured parquets directory is not allowed).",
        )
    resolved = str(confined) if confined is not None else os.path.abspath(clean_path)

    if not os.path.exists(resolved):
        # Fallback check relative to configured parquets directory
        alt_path = os.path.abspath(os.path.join(settings.PARQUETS_DIR, os.path.basename(clean_path)))
        if os.path.exists(alt_path):
            resolved = alt_path
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"فایل parquet در مسیر مشخص شده یافت نشد: '{file_path}'. لطفاً مطمئن شوید فایل روی دیسک موجود است.",
            )

    if not os.path.isfile(resolved):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"مسیر داده شده یک فایل معتبر نیست: '{file_path}'.",
        )

    if not resolved.lower().endswith(".parquet"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"پسوند فایل باید parquet. باشد: '{file_path}'.",
        )

    if os.path.getsize(resolved) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"فایل parquet انتخاب شده خالی است (حجم ۰ بایت): '{file_path}'.",
        )

    try:
        pq_file = pq.ParquetFile(resolved)
        if pq_file.metadata.num_rows == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"فایل parquet هیچ رکوردی برای پردازش ندارد (۰ رکورد): '{file_path}'.",
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"خطا در خواندن فرمت فایل parquet (فایل خراب یا نامعتبر است): {str(e)}",
        )

    return resolved


def validate_column_subset(
    cols: Optional[List[str]],
    available_cols: List[str],
    field_label: str,
    allow_empty: bool = True,
):
    """Validate that all provided columns exist in the dataset schema."""
    if cols is None:
        return
    if not isinstance(cols, list):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"مقدار {field_label} باید آرایه‌ای از نام ستون‌ها باشد.",
        )
    if not allow_empty and len(cols) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"حداقل یک ستون باید برای {field_label} انتخاب شود.",
        )
    for c in cols:
        if not isinstance(c, str) or not c.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"نام ستون نامعتبر در {field_label}.",
            )
        if c.strip() not in available_cols:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"ستون '{c}' در {field_label} در اسکیما فایل وجود ندارد. ستون‌های مجاز: {available_cols}",
            )


@router.post("/inspect", response_model=ParquetInspectionResponse)
async def inspect_parquet(
    req: InspectParquetRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Inspect local Parquet file to extract column names, data types,
    SHA-256 checksum, preview data, and verify if it was already imported.
    Includes strict file existence and format checks.
    """
    resolved_path = check_and_resolve_parquet_file(req.file_path)

    try:
        inspection = await asyncio.to_thread(inspect_parquet_file, resolved_path)
    except HTTPException:
        raise
    except Exception:
        logger.exception("Parquet inspection failed")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="خطا در استخراج متادیتای parquet (فایل خراب یا نامعتبر است).",
        )

    # Check for duplicate import using SHA-256 hash
    existing = await db.execute(
        select(Dataset).where(Dataset.file_hash == inspection.sha256_hash)
    )
    existing_ds = existing.scalar_one_or_none()
    if existing_ds:
        inspection.is_already_imported = True
        inspection.existing_dataset_id = existing_ds.dataset_id
        inspection.existing_display_name = existing_ds.display_name

    return inspection


@router.post("", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
async def create_dataset(
    req: CreateDatasetRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new dataset entry, initialize the ClickHouse table with
    selected index columns, and start background ingestion.
    Prevents duplicate imports using SHA-256 hash.
    """
    # Check if dataset_id already exists
    existing = await db.execute(
        select(Dataset).where(Dataset.dataset_id == req.dataset_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Dataset with ID '{req.dataset_id}' already exists",
        )

    # Inspect file to extract full schema and SHA-256. Uses the same strict
    # resolver as /inspect (path confinement + extension + readability) and
    # runs off the event loop — full-file SHA-256 blocks otherwise.
    resolved_path = check_and_resolve_parquet_file(req.file_path)
    try:
        inspection = await asyncio.to_thread(inspect_parquet_file, resolved_path)
    except HTTPException:
        raise
    except Exception:
        logger.exception(f"Parquet inspection failed for dataset '{req.dataset_id}'")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="فایل parquet نامعتبر است یا قابل خواندن نیست (Invalid or unreadable parquet file).",
        )

    # Check if file has already been imported by SHA-256 hash
    existing_hash = await db.execute(
        select(Dataset).where(Dataset.file_hash == inspection.sha256_hash)
    )
    dup = existing_hash.scalar_one_or_none()
    if dup:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Duplicate dataset prevented: This file has already been imported as '{dup.display_name}' (ID: {dup.dataset_id}).",
        )

    # Validate that selected indexed columns exist in the file schema
    available_cols = [c.name for c in inspection.columns]
    for col in req.indexed_columns:
        if col not in available_cols:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Indexed column '{col}' is not present in file schema: {available_cols}",
            )

    # Validate order_by_columns if provided
    if req.order_by_columns:
        for col in req.order_by_columns:
            if col not in available_cols:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Order by column '{col}' is not present in file schema: {available_cols}",
                )

    # Validate display_columns if provided
    if req.display_columns:
        for col in req.display_columns:
            if col not in available_cols:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Display column '{col}' is not present in file schema: {available_cols}",
                )

    schema_info = [c.model_dump() for c in inspection.columns]

    # Create table in ClickHouse
    try:
        table_name = create_clickhouse_table(
            dataset_id=req.dataset_id,
            schema_info=schema_info,
            indexed_columns=req.indexed_columns,
            order_by_columns=req.order_by_columns,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"ClickHouse table creation failed: {str(e)}",
        )

    dataset = Dataset(
        dataset_id=req.dataset_id,
        display_name=req.display_name,
        description=req.description.strip() if req.description and req.description.strip() else None,
        file_path=req.file_path,
        file_hash=inspection.sha256_hash,
        clickhouse_table=table_name,
        total_rows=inspection.total_rows,
        file_size_bytes=inspection.file_size_bytes,
        schema_info=schema_info,
        indexed_columns=req.indexed_columns,
        order_by_columns=req.order_by_columns or [],
        order_by_direction=(req.order_by_direction or "asc").lower(),
        display_columns=req.display_columns or [],
        status="pending",
        indexed_rows=0,
        progress_percent=0.0,
    )
    db.add(dataset)
    await db.commit()
    await db.refresh(dataset)

    # Trigger background ingestion
    background_tasks.add_task(run_ingestion_task, req.dataset_id)

    return DatasetResponse.model_validate(dataset)


@router.put("/{dataset_id}", response_model=DatasetResponse)
async def update_dataset(
    dataset_id: str,
    req: UpdateDatasetRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """
    Update dataset configuration:
    - display_name
    - description (optional notes/summary)
    - indexed_columns (searchable fields)
    - order_by_columns (fields to order by)
    - order_by_direction (asc or desc)
    - display_columns (fields to display in search output)
    """
    result = await db.execute(
        select(Dataset).where(Dataset.dataset_id == dataset_id)
    )
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' not found",
        )

    available_cols = [c["name"] for c in (dataset.schema_info or [])]

    if req.file_path is not None:
        resolved_path = check_and_resolve_parquet_file(req.file_path)
        try:
            inspection = inspect_parquet_file(resolved_path)
            dataset.file_path = resolved_path
            dataset.file_hash = inspection.sha256_hash
            dataset.total_rows = inspection.total_rows
            dataset.file_size_bytes = inspection.file_size_bytes
            dataset.schema_info = [c.model_dump() for c in inspection.columns]
            available_cols = [c.name for c in inspection.columns]
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"فایل parquet جدید نامعتبر است: {str(e)}",
            )

    if req.display_name is not None:
        clean_name = req.display_name.strip()
        if not clean_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="نام نمایشی نمی‌تواند خالی باشد (Display name cannot be empty).",
            )
        dataset.display_name = clean_name

    if req.description is not None:
        dataset.description = req.description.strip() if req.description.strip() else None

    if req.indexed_columns is not None:
        validate_column_subset(req.indexed_columns, available_cols, "فیلدهای قابل سرچ (indexed_columns)", allow_empty=False)
        old_indexed = dataset.indexed_columns or []
        dataset.indexed_columns = req.indexed_columns
        # Attempt to synchronize ClickHouse secondary skip indices
        sync_clickhouse_indices(dataset.clickhouse_table, old_indexed, req.indexed_columns)

    if req.order_by_columns is not None:
        validate_column_subset(req.order_by_columns, available_cols, "فیلدهای مرتب‌سازی (order_by_columns)", allow_empty=True)
        dataset.order_by_columns = req.order_by_columns

    if req.order_by_direction is not None:
        clean_dir = req.order_by_direction.strip().lower()
        if clean_dir not in ("asc", "desc"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="جهت مرتب‌سازی باید 'asc' یا 'desc' باشد.",
            )
        dataset.order_by_direction = clean_dir

    if req.display_columns is not None:
        validate_column_subset(req.display_columns, available_cols, "فیلدهای قابل نمایش (display_columns)", allow_empty=True)
        dataset.display_columns = req.display_columns

    dataset.updated_at = datetime.datetime.utcnow()
    await db.commit()
    await db.refresh(dataset)

    # Invalidate the search hot-path cache so subsequent searches immediately
    # observe the new indexed/order-by/display columns instead of stale data.
    invalidate_dataset_cache(dataset.dataset_id)

    return DatasetResponse.model_validate(dataset)


@router.post("/{dataset_id}/reindex", response_model=DatasetResponse)
async def reindex_dataset(
    dataset_id: str,
    background_tasks: BackgroundTasks,
    req: Optional[ReindexDatasetRequest] = None,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """
    Re-index an existing dataset:
    - Verifies Parquet file exists on disk and is readable.
    - Refreshes row counts, file size, and SHA-256 hash.
    - Drops and recreates ClickHouse table with current index/order setup.
    - Dispatches background ingestion worker to stream data into ClickHouse.
    """
    result = await db.execute(
        select(Dataset).where(Dataset.dataset_id == dataset_id)
    )
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"دیتاست با شناسه '{dataset_id}' پیدا نشد (Dataset not found).",
        )

    target_path = req.file_path if (req and req.file_path) else dataset.file_path
    resolved_path = check_and_resolve_parquet_file(target_path)

    try:
        inspection = inspect_parquet_file(resolved_path)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"خطا در بررسی فایل parquet: {str(e)}",
        )

    # Validate that current indexed_columns and order_by_columns are still present in schema
    available_cols = [c.name for c in inspection.columns]
    for col in (dataset.indexed_columns or []):
        if col not in available_cols:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"ستون ایندکس شده '{col}' در فایل parquet وجود ندارد. لطفاً ابتدا تنظیمات ایندکس را در ویرایش اصلاح کنید.",
            )

    dataset.file_path = resolved_path
    dataset.file_hash = inspection.sha256_hash
    dataset.total_rows = inspection.total_rows
    dataset.file_size_bytes = inspection.file_size_bytes
    dataset.schema_info = [c.model_dump() for c in inspection.columns]
    dataset.status = "pending"
    dataset.indexed_rows = 0
    dataset.progress_percent = 0.0
    dataset.error_message = None
    dataset.updated_at = datetime.datetime.utcnow()

    # Recreate ClickHouse table
    force_recreate = req.force_recreate_table if req else True
    if force_recreate:
        try:
            client = get_clickhouse_client()
            client.command(
                f"DROP TABLE IF EXISTS `{settings.CLICKHOUSE_DB}`.`{dataset.clickhouse_table}`"
            )
        except Exception as e:
            logger.warning(f"Could not drop old ClickHouse table: {e}")

        try:
            table_name = create_clickhouse_table(
                dataset_id=dataset.dataset_id,
                schema_info=dataset.schema_info,
                indexed_columns=dataset.indexed_columns,
                order_by_columns=dataset.order_by_columns,
            )
            dataset.clickhouse_table = table_name
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"خطا در ایجاد مجدد جدول ClickHouse: {str(e)}",
            )

    await db.commit()
    await db.refresh(dataset)
    invalidate_dataset_cache(dataset.dataset_id)

    # Start background ingestion
    background_tasks.add_task(run_ingestion_task, dataset.dataset_id)

    return DatasetResponse.model_validate(dataset)


@router.get("", response_model=List[DatasetResponse])
async def list_datasets(
    response: Response,
    limit: Optional[int] = Query(None, ge=1, le=1000),
    offset: Optional[int] = Query(0, ge=0),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List registered datasets with optional pagination, search, status filter, and memory safety."""
    stmt = select(Dataset)
    if status and status != "all":
        stmt = stmt.where(Dataset.status == status)
    if search and search.strip():
        q = f"%{escape_like(search.strip())}%"
        stmt = stmt.where(
            Dataset.display_name.ilike(q) | Dataset.dataset_id.ilike(q) | Dataset.description.ilike(q)
        )

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_count = (await db.execute(count_stmt)).scalar() or 0
    response.headers["X-Total-Count"] = str(total_count)

    effective_limit = limit if limit is not None else 500
    stmt = stmt.order_by(Dataset.created_at.desc()).limit(effective_limit).offset(offset or 0)
    datasets = (await db.execute(stmt)).scalars().all()
    return [DatasetResponse.model_validate(d) for d in datasets]


def smart_select_indexed_columns(column_names: List[str]) -> List[str]:
    keywords = ["phone", "mobile", "tel", "national", "code", "id", "card", "account", "user", "name", "mail"]
    matched = []
    for col in column_names:
        lower = col.lower()
        if any(k in lower for k in keywords):
            matched.append(col)
    return matched if matched else column_names


@router.get("/detected-unindexed", response_model=DetectedUnindexedResponse)
async def get_detected_unindexed_files(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Auto-detect unindexed Parquet files in the local parquets directory.
    Compares disk files against registered database datasets (by path and by SHA-256 hash).
    Returns unindexed files with suggested names and sizes so the UI can prompt the user.
    """
    dir_path = os.path.abspath(settings.PARQUETS_DIR)
    if not os.path.exists(dir_path):
        return DetectedUnindexedResponse(count=0, files=[])

    pattern = os.path.join(dir_path, "**", "*.parquet")
    found_files = sorted(glob.glob(pattern, recursive=True))

    res = await db.execute(select(Dataset))
    existing_datasets = res.scalars().all()
    hash_set = {d.file_hash for d in existing_datasets if d.file_hash}
    path_set = {os.path.abspath(d.file_path) for d in existing_datasets if d.file_path}
    filename_set = {os.path.basename(d.file_path) for d in existing_datasets if d.file_path}

    unindexed_files: List[DetectedUnindexedFile] = []

    for f in found_files:
        resolved = os.path.abspath(f)
        bname = os.path.basename(f)

        if resolved in path_set or bname in filename_set:
            continue

        try:
            sz = os.path.getsize(resolved)
            if sz == 0:
                continue
            mtime = os.path.getmtime(resolved)
            mod_time = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
            slug, display = generate_suggested_names(f)

            file_hash = calculate_file_sha256(resolved)
            if file_hash in hash_set:
                continue

            unindexed_files.append(
                DetectedUnindexedFile(
                    filename=bname,
                    file_path=f,
                    relative_path=os.path.relpath(f, os.getcwd()),
                    size_bytes=sz,
                    size_formatted=format_bytes(sz),
                    modified_at=mod_time,
                    suggested_dataset_id=slug,
                    suggested_display_name=display,
                )
            )
        except Exception:
            continue

    return DetectedUnindexedResponse(count=len(unindexed_files), files=unindexed_files)


@router.post("/auto-index-all", response_model=AutoIndexAllResponse)
async def auto_index_all_datasets(
    req: AutoIndexAllRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """
    Automatically scan the configured parquets directory for all .parquet files.
    - If skip_already_imported is True (default) and force_reindex_existing is False:
      skips files already indexed (matching SHA-256 or file_path).
    - If force_reindex_existing is True:
      re-creates ClickHouse table and re-indexes already imported datasets.
    - For unindexed parquet files:
      inspects schema, auto-selects indexed columns via smart keyword matching,
      creates ClickHouse table, and queues background streaming.
    """
    dir_path = os.path.abspath(settings.PARQUETS_DIR)
    if not os.path.exists(dir_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Parquets directory '{dir_path}' does not exist on disk.",
        )

    pattern = os.path.join(dir_path, "**", "*.parquet")
    found_files = sorted(glob.glob(pattern, recursive=True))

    res = await db.execute(select(Dataset))
    existing_datasets = res.scalars().all()
    hash_to_ds = {d.file_hash: d for d in existing_datasets if d.file_hash}
    existing_ids = {d.dataset_id for d in existing_datasets}

    items: List[AutoIndexItemResult] = []
    new_indexed_count = 0
    reindexed_count = 0
    skipped_count = 0
    failed_count = 0

    for f in found_files:
        resolved_path = os.path.abspath(f)
        filename = os.path.basename(f)

        try:
            inspection = inspect_parquet_file(resolved_path)
        except Exception as e:
            failed_count += 1
            items.append(
                AutoIndexItemResult(
                    filename=filename,
                    file_path=f,
                    dataset_id="-",
                    display_name=filename,
                    status="failed",
                    total_rows=0,
                    message=f"Inspection failed: {str(e)}",
                )
            )
            continue

        existing_ds = hash_to_ds.get(inspection.sha256_hash)
        if not existing_ds:
            for d in existing_datasets:
                if os.path.abspath(d.file_path) == resolved_path:
                    existing_ds = d
                    break

        if existing_ds:
            if req.force_reindex_existing:
                existing_ds.status = "pending"
                existing_ds.indexed_rows = 0
                existing_ds.progress_percent = 0.0
                existing_ds.error_message = None
                existing_ds.updated_at = datetime.datetime.utcnow()

                try:
                    client = get_clickhouse_client()
                    client.command(
                        f"DROP TABLE IF EXISTS `{settings.CLICKHOUSE_DB}`.`{existing_ds.clickhouse_table}`"
                    )
                    table_name = create_clickhouse_table(
                        dataset_id=existing_ds.dataset_id,
                        schema_info=existing_ds.schema_info,
                        indexed_columns=existing_ds.indexed_columns,
                        order_by_columns=existing_ds.order_by_columns,
                    )
                    existing_ds.clickhouse_table = table_name
                except Exception as e:
                    logger.warning(f"Error recreating ClickHouse table: {e}")

                await db.commit()
                invalidate_dataset_cache(existing_ds.dataset_id)
                background_tasks.add_task(run_ingestion_task, existing_ds.dataset_id)

                reindexed_count += 1
                items.append(
                    AutoIndexItemResult(
                        filename=filename,
                        file_path=f,
                        dataset_id=existing_ds.dataset_id,
                        display_name=existing_ds.display_name,
                        status="reindexing",
                        total_rows=existing_ds.total_rows,
                        message=f"Recreated table and started re-indexing ({existing_ds.total_rows:,} rows)",
                    )
                )
            else:
                skipped_count += 1
                items.append(
                    AutoIndexItemResult(
                        filename=filename,
                        file_path=f,
                        dataset_id=existing_ds.dataset_id,
                        display_name=existing_ds.display_name,
                        status="skipped",
                        total_rows=existing_ds.total_rows,
                        message=f"Already imported as '{existing_ds.display_name}' ({existing_ds.dataset_id})",
                    )
                )
            continue

        # New dataset
        base_slug = inspection.suggested_dataset_id
        slug = base_slug
        counter = 1
        while slug in existing_ids:
            slug = f"{base_slug}_{counter}"
            counter += 1
        existing_ids.add(slug)

        all_col_names = [c.name for c in inspection.columns]
        indexed_cols = smart_select_indexed_columns(all_col_names)
        primary_key = indexed_cols[0] if indexed_cols else all_col_names[0]
        schema_info = [c.model_dump() for c in inspection.columns]

        try:
            table_name = create_clickhouse_table(
                dataset_id=slug,
                schema_info=schema_info,
                indexed_columns=indexed_cols,
                order_by_columns=[primary_key],
            )
        except Exception as e:
            failed_count += 1
            items.append(
                AutoIndexItemResult(
                    filename=filename,
                    file_path=f,
                    dataset_id=slug,
                    display_name=inspection.suggested_display_name,
                    status="failed",
                    total_rows=inspection.total_rows,
                    message=f"ClickHouse table creation failed: {str(e)}",
                )
            )
            continue

        new_ds = Dataset(
            dataset_id=slug,
            display_name=inspection.suggested_display_name,
            description=f"Auto-indexed from {filename}",
            file_path=resolved_path,
            file_hash=inspection.sha256_hash,
            clickhouse_table=table_name,
            total_rows=inspection.total_rows,
            file_size_bytes=inspection.file_size_bytes,
            schema_info=schema_info,
            indexed_columns=indexed_cols,
            order_by_columns=[primary_key],
            order_by_direction="asc",
            display_columns=[],
            status="pending",
            indexed_rows=0,
            progress_percent=0.0,
        )
        db.add(new_ds)
        await db.commit()
        await db.refresh(new_ds)

        invalidate_dataset_cache(slug)
        background_tasks.add_task(run_ingestion_task, slug)

        new_indexed_count += 1
        items.append(
            AutoIndexItemResult(
                filename=filename,
                file_path=f,
                dataset_id=slug,
                display_name=inspection.suggested_display_name,
                status="queued",
                total_rows=inspection.total_rows,
                message=f"Created dataset and started background indexing ({inspection.total_rows:,} rows)",
            )
        )

    return AutoIndexAllResponse(
        total_scanned=len(found_files),
        new_indexed_count=new_indexed_count,
        reindexed_count=reindexed_count,
        skipped_count=skipped_count,
        failed_count=failed_count,
        items=items,
    )


@router.post("/quick-index-file", response_model=DatasetResponse)
async def quick_index_single_file(
    req: QuickIndexFileRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """
    Quickly index a single detected Parquet file with smart defaults:
    - inspects schema and validates file
    - prevents duplicate import by hash
    - generates unique dataset_id and display_name
    - selects primary search columns
    - creates ClickHouse table and starts background ingestion
    """
    resolved_path = check_and_resolve_parquet_file(req.file_path)
    inspection = inspect_parquet_file(resolved_path)

    existing_hash = await db.execute(
        select(Dataset).where(Dataset.file_hash == inspection.sha256_hash)
    )
    dup = existing_hash.scalar_one_or_none()
    if dup:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"This file has already been imported as '{dup.display_name}' ({dup.dataset_id}).",
        )

    res_all = await db.execute(select(Dataset))
    existing_ids = {d.dataset_id for d in res_all.scalars().all()}

    base_slug = inspection.suggested_dataset_id
    slug = base_slug
    counter = 1
    while slug in existing_ids:
        slug = f"{base_slug}_{counter}"
        counter += 1

    all_col_names = [c.name for c in inspection.columns]
    indexed_cols = smart_select_indexed_columns(all_col_names)
    primary_key = indexed_cols[0] if indexed_cols else all_col_names[0]
    schema_info = [c.model_dump() for c in inspection.columns]

    table_name = create_clickhouse_table(
        dataset_id=slug,
        schema_info=schema_info,
        indexed_columns=indexed_cols,
        order_by_columns=[primary_key],
    )

    new_ds = Dataset(
        dataset_id=slug,
        display_name=inspection.suggested_display_name,
        description=f"Quick-indexed from {os.path.basename(resolved_path)}",
        file_path=resolved_path,
        file_hash=inspection.sha256_hash,
        clickhouse_table=table_name,
        total_rows=inspection.total_rows,
        file_size_bytes=inspection.file_size_bytes,
        schema_info=schema_info,
        indexed_columns=indexed_cols,
        order_by_columns=[primary_key],
        order_by_direction="asc",
        display_columns=[],
        status="pending",
        indexed_rows=0,
        progress_percent=0.0,
    )
    db.add(new_ds)
    await db.commit()
    await db.refresh(new_ds)

    invalidate_dataset_cache(slug)
    background_tasks.add_task(run_ingestion_task, slug)

    return DatasetResponse.model_validate(new_ds)


@router.get("/{dataset_id}", response_model=DatasetResponse)
async def get_dataset(
    dataset_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get details of a specific dataset."""
    result = await db.execute(
        select(Dataset).where(Dataset.dataset_id == dataset_id)
    )
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' not found",
        )
    return DatasetResponse.model_validate(dataset)


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dataset(
    dataset_id: str,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Delete a dataset and drop its ClickHouse table."""
    result = await db.execute(
        select(Dataset).where(Dataset.dataset_id == dataset_id)
    )
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' not found",
        )

    # Drop ClickHouse table
    try:
        client = get_clickhouse_client()
        client.command(
            f"DROP TABLE IF EXISTS `{settings.CLICKHOUSE_DB}`.`{dataset.clickhouse_table}`"
        )
    except Exception:
        pass

    dataset_id_for_cache = dataset.dataset_id
    await db.delete(dataset)
    await db.commit()
    invalidate_dataset_cache(dataset_id_for_cache)
    return None


@router.post("/{dataset_id}/retry", response_model=DatasetResponse)
async def retry_dataset_ingestion(
    dataset_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Retry indexing a failed dataset."""
    result = await db.execute(
        select(Dataset).where(Dataset.dataset_id == dataset_id)
    )
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' not found",
        )

    dataset.status = "pending"
    dataset.error_message = None
    dataset.progress_percent = 0.0
    await db.commit()
    await db.refresh(dataset)
    invalidate_dataset_cache(dataset.dataset_id)

    background_tasks.add_task(run_ingestion_task, dataset_id)
    return DatasetResponse.model_validate(dataset)

