from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    dataset_id: str = Field(..., description="ID of the dataset to search within")
    field: Optional[str] = Field(
        None,
        description="Specific indexed column to search. If omitted, searches across all indexed columns.",
    )
    query: str = Field(..., min_length=1, max_length=150, description="Search term or value")
    match_type: str = Field(
        "contains",
        description="Search mode: 'contains' (substring/ILIKE), 'exact' (=), or 'prefix' (LIKE 'val%')",
    )
    page: int = Field(1, ge=1, description="Page number starting from 1")
    page_size: int = Field(25, ge=1, le=1000, description="Results per page (max 1000)")
    sort_by: Optional[str] = Field(None, description="Column to sort by")
    sort_order: str = Field("asc", pattern="^(asc|desc|ASC|DESC)$")
    columns: Optional[List[str]] = Field(
        None, description="Specific columns to project. If omitted, returns all columns."
    )


class SearchResponse(BaseModel):
    dataset_id: str
    display_name: str
    total: int
    page: int
    page_size: int
    total_pages: int
    took_ms: float
    indexed_columns: List[str]
    columns: List[str]
    results: List[Dict[str, Any]]
