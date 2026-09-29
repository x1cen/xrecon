import os
import re
import hashlib
from datetime import datetime
from typing import Dict, Any, List
import pyarrow.parquet as pq
import pyarrow as pa
from app.schemas.dataset import ColumnInfo, ParquetInspectionResponse


def arrow_to_clickhouse_type(arrow_type: pa.DataType) -> str:
    """Map PyArrow data type to appropriate ClickHouse data type."""
    if pa.types.is_boolean(arrow_type):
        return "UInt8"
    elif pa.types.is_int8(arrow_type):
        return "Int8"
    elif pa.types.is_int16(arrow_type):
        return "Int16"
    elif pa.types.is_int32(arrow_type):
        return "Int32"
    elif pa.types.is_int64(arrow_type):
        return "Int64"
    elif pa.types.is_uint8(arrow_type):
        return "UInt8"
    elif pa.types.is_uint16(arrow_type):
        return "UInt16"
    elif pa.types.is_uint32(arrow_type):
        return "UInt32"
    elif pa.types.is_uint64(arrow_type):
        return "UInt64"
    elif pa.types.is_float32(arrow_type):
        return "Float32"
    elif pa.types.is_float64(arrow_type):
        return "Float64"
    elif pa.types.is_date(arrow_type):
        return "Date"
    elif pa.types.is_timestamp(arrow_type):
        return "DateTime64(3)"
    elif pa.types.is_string(arrow_type) or pa.types.is_large_string(arrow_type):
        return "String"
    elif pa.types.is_binary(arrow_type) or pa.types.is_large_binary(arrow_type):
        return "String"
    else:
        return "String"


def format_bytes(num_bytes: int) -> str:
    """Format bytes into human readable format."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if abs(num_bytes) < 1024.0:
            return f"{num_bytes:3.1f} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.1f} PB"


def generate_suggested_names(file_path: str) -> tuple[str, str]:
    """Generate clean slug dataset_id and display name from file path."""
    base_name = os.path.splitext(os.path.basename(file_path))[0]
    # Remove random hash suffixes like _fed823 or _c190c0 if present
    clean_name = re.sub(r"_[a-f0-9]{5,8}$", "", base_name)
    slug = re.sub(r"[^a-zA-Z0-9_]+", "_", clean_name).lower().strip("_")
    display = clean_name.replace("_", " ").title()
    return slug, display


def calculate_file_sha256(file_path: str, chunk_size: int = 4 * 1024 * 1024) -> str:
    """Calculate SHA-256 hash of local file in 4MB chunks."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            sha256.update(chunk)
    return sha256.hexdigest()


def inspect_parquet_file(file_path: str) -> ParquetInspectionResponse:
    """Inspect local Parquet file and return schema, rows, size, SHA-256, and preview rows."""
    resolved_path = os.path.abspath(file_path)
    if not os.path.exists(resolved_path):
        raise FileNotFoundError(f"Parquet file not found at: {file_path}")

    file_size = os.path.getsize(resolved_path)
    mod_time = datetime.fromtimestamp(os.path.getmtime(resolved_path)).strftime("%Y-%m-%d %H:%M:%S")

    # Fast chunked SHA-256 computation
    sha256_hash = calculate_file_sha256(resolved_path)

    parquet_file = pq.ParquetFile(resolved_path)
    schema = parquet_file.schema_arrow
    total_rows = parquet_file.metadata.num_rows

    # Read a preview batch of first 5 rows
    sample_values_by_col: Dict[str, List[Any]] = {name: [] for name in schema.names}
    preview_rows: List[Dict[str, Any]] = []

    try:
        sample_batch = next(parquet_file.iter_batches(batch_size=5))
        pydict = sample_batch.to_pydict()
        row_count = len(sample_batch)

        for col_name in schema.names:
            col_arr = sample_batch[col_name]
            vals = [
                str(v) if v is not None else ""
                for v in col_arr.to_pylist()[:3]
                if v is not None and str(v).strip()
            ]
            sample_values_by_col[col_name] = vals

        for r_idx in range(min(5, row_count)):
            row_dict = {col: str(pydict[col][r_idx]) if pydict[col][r_idx] is not None else None for col in schema.names}
            preview_rows.append(row_dict)
    except Exception:
        pass

    columns: List[ColumnInfo] = []
    for field in schema:
        ch_type = arrow_to_clickhouse_type(field.type)
        columns.append(
            ColumnInfo(
                name=field.name,
                type=str(field.type),
                clickhouse_type=ch_type,
                nullable=field.nullable,
                sample_values=sample_values_by_col.get(field.name, []),
            )
        )

    s_slug, s_display = generate_suggested_names(file_path)

    return ParquetInspectionResponse(
        file_path=file_path,
        total_rows=total_rows,
        file_size_bytes=file_size,
        file_size_formatted=format_bytes(file_size),
        sha256_hash=sha256_hash,
        columns=columns,
        preview_rows=preview_rows,
        suggested_dataset_id=s_slug,
        suggested_display_name=s_display,
        modified_at=mod_time,
    )
