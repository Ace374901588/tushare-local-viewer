from __future__ import annotations

import pytest

from tushare_viewer.preview import (
    MAX_PREVIEW_PAGE,
    PreviewRequest,
    clamp_page_size,
    parse_preview_request,
)


def test_clamp_page_size_limits_large_values() -> None:
    assert clamp_page_size(5000) == 200
    assert clamp_page_size(0) == 50
    assert clamp_page_size(20) == 20


def test_parse_preview_request_accepts_allowed_filters() -> None:
    request = parse_preview_request(
        query={
            "page": ["2"],
            "page_size": ["25"],
            "ts_code": ["000001.SZ"],
            "start_date": ["20260101"],
            "end_date": ["20260131"],
        },
        allowed_filters={"ts_code"},
    )

    assert request == PreviewRequest(
        page=2,
        page_size=25,
        filters={"ts_code": "000001.SZ"},
        start_date="20260101",
        end_date="20260131",
    )


def test_parse_preview_request_rejects_unknown_filters() -> None:
    with pytest.raises(ValueError):
        parse_preview_request({"bad": ["x"]}, allowed_filters={"ts_code"})


def test_parse_preview_request_rejects_invalid_page() -> None:
    with pytest.raises(ValueError, match="page must be an integer"):
        parse_preview_request({"page": ["abc"]}, allowed_filters={"ts_code"})


def test_parse_preview_request_rejects_invalid_page_size() -> None:
    with pytest.raises(ValueError, match="page_size must be an integer"):
        parse_preview_request({"page_size": ["10;DROP"]}, allowed_filters={"ts_code"})


def test_parse_preview_request_rejects_page_above_cap() -> None:
    with pytest.raises(
        ValueError,
        match=f"page must be less than or equal to {MAX_PREVIEW_PAGE}",
    ):
        parse_preview_request(
            {"page": [str(MAX_PREVIEW_PAGE + 1)]},
            allowed_filters={"ts_code"},
        )


def test_parse_preview_request_normalizes_non_positive_page() -> None:
    request = parse_preview_request({"page": ["0"]}, allowed_filters={"ts_code"})

    assert request.page == 1


def test_parse_preview_request_ignores_empty_allowed_filter_value() -> None:
    request = parse_preview_request({"ts_code": [""]}, allowed_filters={"ts_code"})

    assert request.filters == {}


def test_parse_preview_request_passes_through_sql_looking_dates() -> None:
    request = parse_preview_request(
        {
            "start_date": ["20260101' OR '1'='1"],
            "end_date": ["20260131;DROP TABLE x"],
        },
        allowed_filters={"ts_code"},
    )

    assert request.start_date == "20260101' OR '1'='1"
    assert request.end_date == "20260131;DROP TABLE x"
