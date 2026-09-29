"""
Field alias helpers: admin-defined display names for dataset columns.

Default alias = raw column name with underscores removed, Title Case
(e.g. phone_number -> "Phone Number").
"""


def default_field_alias(col: str) -> str:
    """phone_number -> "Phone Number"; national_code -> "National Code"."""
    return str(col or "").replace("_", " ").replace("-", " ").strip().title()


def resolve_field_alias(dataset_id: str, col: str, aliases_cfg: dict | None) -> str:
    """Admin alias wins; otherwise fall back to the auto title-cased name."""
    if aliases_cfg:
        per_ds = aliases_cfg.get(dataset_id) or {}
        if isinstance(per_ds, dict):
            custom = per_ds.get(col)
            if custom and str(custom).strip():
                return str(custom).strip()
    return default_field_alias(col)


def alias_map(dataset_id: str, cols: list | None, aliases_cfg: dict | None) -> dict:
    """Full {col: alias} mapping for a dataset's visible columns."""
    return {c: resolve_field_alias(dataset_id, c, aliases_cfg) for c in (cols or [])}
