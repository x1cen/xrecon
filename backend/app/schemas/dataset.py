from typing import List, Optional, Any, Dict
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class ColumnInfo(BaseModel):
    name: str
    type: str
    clickhouse_type: str
    nullable: bool = True
    sample_values: List[Any] = Field(default_factory=list)


class InspectParquetRequest(BaseModel):
    file_path: str = Field(..., description="Absolute or relative local path to the Parquet file")


class ParquetInspectionResponse(BaseModel):
    file_path: str
    total_rows: int
    file_size_bytes: int
    file_size_formatted: str
    sha256_hash: str
    columns: List[ColumnInfo]
    preview_rows: List[Dict[str, Any]] = Field(default_factory=list)
    suggested_dataset_id: str
    suggested_display_name: str
    modified_at: Optional[str] = None
    is_already_imported: bool = False
    existing_dataset_id: Optional[str] = None
    existing_display_name: Optional[str] = None


class CreateDatasetRequest(BaseModel):
    dataset_id: str = Field(
        ...,
        pattern="^[a-zA-Z0-9_-]+$",
        description="Unique identifier slug for the dataset (e.g. bank_mellat)",
    )
    display_name: str = Field(..., description="Human readable name for the dataset")
    description: Optional[str] = Field(None, description="Optional description/notes for the dataset")
    file_path: str = Field(..., description="Local path to the Parquet file")
    indexed_columns: List[str] = Field(
        ..., min_length=1, description="Columns to index for search"
    )
    order_by_columns: Optional[List[str]] = Field(
        default_factory=list, description="Columns to order by"
    )
    order_by_direction: Optional[str] = Field(
        "asc", pattern="^(?i)(asc|desc)$", description="Default sort direction"
    )
    display_columns: Optional[List[str]] = Field(
        default_factory=list, description="Columns to display in output; empty means all"
    )


class UpdateDatasetRequest(BaseModel):
    display_name: Optional[str] = Field(
        None, min_length=1, max_length=255, description="Human readable name for the dataset"
    )
    description: Optional[str] = Field(
        None, max_length=2000, description="Optional description/notes for the dataset"
    )
    file_path: Optional[str] = Field(
        None, min_length=1, max_length=1024, description="Updated path to Parquet file if relocated"
    )
    indexed_columns: Optional[List[str]] = Field(
        None, min_length=1, description="Columns to index for search"
    )
    order_by_columns: Optional[List[str]] = Field(
        None, description="Columns to order by"
    )
    order_by_direction: Optional[str] = Field(
        None, pattern="^(?i)(asc|desc)$", description="Default sort direction"
    )
    display_columns: Optional[List[str]] = Field(
        None, description="Columns to display in output; empty means all"
    )


class ReindexDatasetRequest(BaseModel):
    file_path: Optional[str] = Field(
        None, description="Optional new path if file was moved or renamed"
    )
    force_recreate_table: bool = Field(
        True, description="Whether to drop and recreate ClickHouse table before re-streaming"
    )


class AutoIndexAllRequest(BaseModel):
    skip_already_imported: bool = Field(
        True, description="If True, skip files that have already been imported into ClickHouse"
    )
    force_reindex_existing: bool = Field(
        False, description="If True, re-stream and re-index datasets that were previously imported"
    )


class AutoIndexItemResult(BaseModel):
    filename: str
    file_path: str
    dataset_id: str
    display_name: str
    status: str  # "queued", "reindexing", "skipped", "failed"
    total_rows: int = 0
    message: str = ""


class AutoIndexAllResponse(BaseModel):
    total_scanned: int
    new_indexed_count: int
    reindexed_count: int
    skipped_count: int
    failed_count: int
    items: List[AutoIndexItemResult]


class DetectedUnindexedFile(BaseModel):
    filename: str
    file_path: str
    relative_path: str
    size_bytes: int
    size_formatted: str
    modified_at: str
    suggested_dataset_id: str
    suggested_display_name: str


class DetectedUnindexedResponse(BaseModel):
    count: int
    files: List[DetectedUnindexedFile]


class QuickIndexFileRequest(BaseModel):
    file_path: str = Field(..., description="Local path to the unindexed parquet file")


class DatasetResponse(BaseModel):
    id: int
    dataset_id: str
    display_name: str
    description: Optional[str] = None
    file_path: str
    file_hash: Optional[str] = None
    clickhouse_table: str
    total_rows: int
    file_size_bytes: int
    schema_info: List[Dict[str, Any]]
    indexed_columns: List[str] = Field(default_factory=list)
    order_by_columns: List[str] = Field(default_factory=list)
    order_by_direction: str = "asc"
    display_columns: List[str] = Field(default_factory=list)
    status: str
    indexed_rows: int
    progress_percent: float
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    indexed_at: Optional[datetime] = None

    @field_validator("order_by_columns", "display_columns", "indexed_columns", "schema_info", mode="before")
    @classmethod
    def ensure_list(cls, v):
        if v is None:
            return []
        return v

    @field_validator("order_by_direction", mode="before")
    @classmethod
    def ensure_direction(cls, v):
        if not v:
            return "asc"
        return str(v).lower()

    class Config:
        from_attributes = True
