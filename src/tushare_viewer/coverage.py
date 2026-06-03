from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta
from typing import Any


class CoverageError(RuntimeError):
    pass


def parse_yyyymmdd(value: str) -> date:
    return datetime.strptime(value, "%Y%m%d").date()


def yyyymmdd(value: date) -> str:
    return value.strftime("%Y%m%d")


def format_yyyymmdd(value: str | None) -> str:
    if not value:
        return "-"
    return f"{value[0:4]}-{value[4:6]}-{value[6:8]}"


def natural_dates(start: str, end: str) -> list[str]:
    current = parse_yyyymmdd(start)
    final = parse_yyyymmdd(end)
    result: list[str] = []
    while current <= final:
        result.append(yyyymmdd(current))
        current += timedelta(days=1)
    return result


def status_for_date(
    day: str,
    calendar_rows: dict[str, int],
    present_dates: set[str],
    window_start: str,
    window_end: str,
) -> str:
    if day > window_end:
        return "future"
    if day < window_start:
        return "inactive"
    is_open = calendar_rows.get(day)
    if is_open != 1:
        return "closed" if is_open == 0 else "inactive"
    return "present" if day in present_dates else "missing"


def build_year_calendar(
    year: int,
    calendar_rows: dict[str, int],
    present_dates: set[str],
    window_start: str,
    window_end: str,
) -> list[dict[str, Any]]:
    months: list[dict[str, Any]] = []
    for month in range(1, 13):
        first_weekday, days_in_month = calendar.monthrange(year, month)
        cells: list[dict[str, Any]] = [
            {"status": "blank", "day": None, "date": None}
            for _ in range(first_weekday)
        ]
        missing_count = 0
        for day_num in range(1, days_in_month + 1):
            day = yyyymmdd(date(year, month, day_num))
            status = status_for_date(day, calendar_rows, present_dates, window_start, window_end)
            if status == "missing":
                missing_count += 1
            cells.append(
                {
                    "date": day,
                    "date_label": format_yyyymmdd(day),
                    "day": day_num,
                    "is_today": day == window_end,
                    "status": status,
                }
            )
        months.append({"month": month, "name": f"{month}月", "missing_count": missing_count, "cells": cells})
    return months
