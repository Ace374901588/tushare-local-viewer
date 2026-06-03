from __future__ import annotations

from dataclasses import dataclass


RESERVED_QUERY_KEYS = {"page", "page_size", "start_date", "end_date"}
MAX_PREVIEW_PAGE = 10000


@dataclass(frozen=True)
class PreviewRequest:
    page: int
    page_size: int
    filters: dict[str, str]
    start_date: str | None
    end_date: str | None


def clamp_page_size(value: int) -> int:
    if value <= 0:
        return 50
    return min(value, 200)


def _first(query: dict[str, list[str]], key: str) -> str | None:
    values = query.get(key)
    return values[0] if values else None


def _parse_int(value: str, name: str) -> int:
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc


def parse_preview_request(
    query: dict[str, list[str]],
    allowed_filters: set[str],
) -> PreviewRequest:
    page = max(_parse_int(_first(query, "page") or "1", "page"), 1)
    if page > MAX_PREVIEW_PAGE:
        raise ValueError(f"page must be less than or equal to {MAX_PREVIEW_PAGE}")
    page_size = clamp_page_size(
        _parse_int(_first(query, "page_size") or "50", "page_size")
    )
    filters: dict[str, str] = {}
    for key, values in query.items():
        if key in RESERVED_QUERY_KEYS:
            continue
        if key not in allowed_filters:
            raise ValueError(f"Filter is not allowed: {key}")
        if values and values[0]:
            filters[key] = values[0]
    return PreviewRequest(
        page=page,
        page_size=page_size,
        filters=filters,
        start_date=_first(query, "start_date"),
        end_date=_first(query, "end_date"),
    )
