from __future__ import annotations

from tushare_viewer.coverage import build_year_calendar, status_for_date


def test_status_for_date_marks_expected_states() -> None:
    calendar = {"20260101": 0, "20260102": 1, "20260105": 1}
    present = {"20260102"}

    assert status_for_date("20260101", calendar, present, "20260101", "20260105") == "closed"
    assert status_for_date("20260102", calendar, present, "20260101", "20260105") == "present"
    assert status_for_date("20260105", calendar, present, "20260101", "20260105") == "missing"
    assert status_for_date("20260106", calendar, present, "20260101", "20260105") == "future"
    assert status_for_date("20251231", calendar, present, "20260101", "20260105") == "inactive"
    assert status_for_date("20260103", calendar, present, "20260101", "20260105") == "inactive"


def test_build_year_calendar_counts_missing_days() -> None:
    months = build_year_calendar(
        year=2026,
        calendar_rows={"20260101": 0, "20260102": 1, "20260105": 1},
        present_dates={"20260102"},
        window_start="20260101",
        window_end="20260105",
    )

    january = months[0]
    assert january["month"] == 1
    assert january["missing_count"] == 1
    missing_cells = [cell for cell in january["cells"] if cell.get("status") == "missing"]
    assert missing_cells[0]["date"] == "20260105"
