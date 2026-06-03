from __future__ import annotations

import pytest

from tushare_viewer.config import MySQLConfig
from tushare_viewer.db import DatabaseError, build_preview_sql, connect, preview_rows, quote_identifier


class FakeCursor:
    def __init__(self) -> None:
        self.executed: list[tuple[str, object | None]] = []

    def __enter__(self) -> FakeCursor:
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        return None

    def execute(self, sql: str, params: object | None = None) -> None:
        self.executed.append((sql, params))

    def fetchall(self) -> list[dict[str, object]]:
        return [{"ts_code": "000001.SZ"}]


class FakeConnection:
    def __init__(self) -> None:
        self.cursor_obj = FakeCursor()

    def cursor(self) -> FakeCursor:
        return self.cursor_obj


def test_quote_identifier_accepts_plain_identifiers() -> None:
    assert quote_identifier("tushare_daily") == "`tushare_daily`"
    assert quote_identifier("trade_date") == "`trade_date`"


def test_quote_identifier_rejects_injection() -> None:
    with pytest.raises(DatabaseError):
        quote_identifier("daily;drop table users")


def test_build_preview_sql_uses_limit_and_offset_parameters() -> None:
    sql, params = build_preview_sql(
        table="tushare_daily",
        columns=["ts_code", "trade_date", "close"],
        filters={"ts_code": "000001.SZ"},
        date_field="trade_date",
        start_date="20260101",
        end_date="20260131",
        order_field="trade_date",
        page=2,
        page_size=50,
    )

    assert "FROM `tushare_daily`" in sql
    assert "`ts_code` = %s" in sql
    assert "`trade_date` BETWEEN %s AND %s" in sql
    assert "LIMIT %s OFFSET %s" in sql
    assert params == ["000001.SZ", "20260101", "20260131", 50, 50]


@pytest.mark.parametrize(
    ("page", "page_size"),
    [
        (0, 50),
        (1, 0),
        (1, 1001),
    ],
)
def test_build_preview_sql_rejects_invalid_pagination(page: int, page_size: int) -> None:
    with pytest.raises(DatabaseError):
        build_preview_sql(
            table="tushare_daily",
            columns=["ts_code"],
            filters={},
            date_field=None,
            start_date=None,
            end_date=None,
            order_field=None,
            page=page,
            page_size=page_size,
        )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"table": "tushare_daily;drop"},
        {"columns": ["ts_code;drop"]},
        {"filters": {"ts_code;drop": "000001.SZ"}},
        {"date_field": "trade_date;drop", "start_date": "20260101", "end_date": "20260131"},
        {"order_field": "trade_date;drop"},
    ],
)
def test_build_preview_sql_rejects_invalid_identifier_paths(kwargs: dict[str, object]) -> None:
    params = {
        "table": "tushare_daily",
        "columns": ["ts_code"],
        "filters": {},
        "date_field": None,
        "start_date": None,
        "end_date": None,
        "order_field": None,
        "page": 1,
        "page_size": 50,
    }
    params.update(kwargs)

    with pytest.raises(DatabaseError):
        build_preview_sql(**params)


def test_build_preview_sql_keeps_sql_looking_filter_values_as_parameters() -> None:
    sql, params = build_preview_sql(
        table="tushare_daily",
        columns=["ts_code"],
        filters={"ts_code": "000001.SZ'; DROP TABLE users; --"},
        date_field=None,
        start_date=None,
        end_date=None,
        order_field=None,
        page=1,
        page_size=50,
    )

    assert "DROP TABLE" not in sql
    assert params == ["000001.SZ'; DROP TABLE users; --", 50, 0]


def test_preview_rows_rejects_non_select_sql() -> None:
    conn = FakeConnection()

    with pytest.raises(DatabaseError):
        preview_rows(conn, "  UPDATE tushare_daily SET close = 1", [])

    assert conn.cursor_obj.executed == []


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT 1; UPDATE tushare_daily SET close = 1",
        "SELECT 1; DROP TABLE tushare_daily",
    ],
)
def test_preview_rows_rejects_stacked_sql(sql: str) -> None:
    conn = FakeConnection()

    with pytest.raises(DatabaseError):
        preview_rows(conn, sql, [])

    assert conn.cursor_obj.executed == []


def test_preview_rows_allows_select_sql() -> None:
    conn = FakeConnection()

    rows = preview_rows(conn, "  SELECT ts_code FROM tushare_daily", [])

    assert rows == [{"ts_code": "000001.SZ"}]
    assert conn.cursor_obj.executed == [("  SELECT ts_code FROM tushare_daily", [])]


def test_connect_enforces_read_only_session_and_does_not_print_password(monkeypatch, capsys) -> None:
    fake_conn = FakeConnection()
    calls: list[dict[str, object]] = []

    def fake_connect(**kwargs: object) -> FakeConnection:
        calls.append(kwargs)
        return fake_conn

    monkeypatch.setattr("tushare_viewer.db.pymysql.connect", fake_connect)

    cfg = MySQLConfig(
        host="127.0.0.1",
        port=3306,
        user="reader",
        password="secret-password",
        database="tushare_data",
    )

    assert connect(cfg) is fake_conn
    assert fake_conn.cursor_obj.executed == [("SET SESSION TRANSACTION READ ONLY", None)]
    assert calls[0]["password"] == "secret-password"
    captured = capsys.readouterr()
    assert "secret-password" not in captured.out
    assert "secret-password" not in captured.err
