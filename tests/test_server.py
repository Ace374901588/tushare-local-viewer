from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

import tushare_viewer.server as server
from tushare_viewer.server import (
    ViewerRequestHandler,
    build_overview_payload,
    build_preview_payload,
    format_api_error,
    json_response,
)


def test_json_response_uses_utf8_and_no_ascii_escape() -> None:
    status, headers, body = json_response({"message": "交易日历"})

    assert status == 200
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    assert "交易日历".encode("utf-8") in body


def test_json_response_allows_404_status() -> None:
    status, headers, body = json_response({"error": "not_found"}, status=404)

    assert status == 404
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    assert body == b'{"error": "not_found"}'


def test_json_response_serializes_database_scalar_types() -> None:
    status, _, body = json_response(
        {
            "row": {
                "amount": Decimal("12.30"),
                "day": date(2026, 6, 2),
                "at": datetime(2026, 6, 2, 9, 30),
            }
        }
    )

    assert status == 200
    assert json.loads(body.decode("utf-8")) == {
        "row": {"amount": "12.30", "day": "2026-06-02", "at": "2026-06-02T09:30:00"}
    }


def test_build_overview_payload_uses_registry_without_database(tmp_path: Path) -> None:
    (tmp_path / "interfaces.yaml").write_text(
        """
interfaces:
  daily:
    api_name: daily
    local_table: tushare_daily
    tushare_hierarchy: [股票数据, 行情数据, 日线行情]
    description: 股票日线行情
    purpose: [浏览股票日线行情覆盖和明细]
    local_storage:
      database: tushare_data
      table: tushare_daily
      primary_key: [ts_code, trade_date]
    fields:
      default: [ts_code, trade_date, close]
    coverage:
      enabled: true
      calendar_gap_capable: true
      calendar_gap_check: true
      date_field: trade_date
""",
        encoding="utf-8",
    )
    (tmp_path / "processed_interfaces.yaml").write_text("processed_interfaces: {}\n", encoding="utf-8")

    payload = build_overview_payload(registry_root=tmp_path, include_database=False)

    assert payload["rows"][0]["api_name"] == "daily"
    assert payload["rows"][0]["local_table"] == "tushare_daily"
    assert payload["rows"][0]["table_exists"] is None


def test_format_api_error_redacts_env_password_when_config_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TUSHARE_MYSQL_PWD", "env-secret")

    status, payload = format_api_error(ValueError("bad password env-secret"))

    assert status == 400
    assert payload["message"] == "bad password <redacted>"


def test_handle_api_maps_value_error_to_400_and_redacts_env_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TUSHARE_MYSQL_PWD", "env-secret")
    monkeypatch.setattr(server, "mysql_config", lambda: (_ for _ in ()).throw(RuntimeError("config failed")))
    captured: dict[str, object] = {}
    handler = object.__new__(ViewerRequestHandler)
    handler._send_json = lambda payload, status=200: captured.update(payload=payload, status=status)

    handler._handle_api(lambda: (_ for _ in ()).throw(ValueError("bad password env-secret")))

    assert captured["status"] == 400
    assert captured["payload"] == {"error": "ValueError", "message": "bad password <redacted>"}


def test_handle_api_maps_internal_error_to_500_without_leaking_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TUSHARE_MYSQL_PWD", "env-secret")
    monkeypatch.setattr(
        server,
        "mysql_config",
        lambda: SimpleNamespace(password="config-secret"),
    )
    captured: dict[str, object] = {}
    handler = object.__new__(ViewerRequestHandler)
    handler._send_json = lambda payload, status=200: captured.update(payload=payload, status=status)

    handler._handle_api(lambda: (_ for _ in ()).throw(RuntimeError("leaked env-secret config-secret")))

    assert captured["status"] == 500
    assert captured["payload"] == {"error": "RuntimeError", "message": "internal server error"}


def test_build_preview_payload_raises_value_error_for_missing_local_table(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / "interfaces.yaml").write_text(
        """
interfaces:
  daily:
    api_name: daily
    local_table: tushare_daily
    tushare_hierarchy: [股票数据, 行情数据, 日线行情]
    description: 股票日线行情
    purpose: [浏览股票日线行情覆盖和明细]
    local_storage:
      database: tushare_data
      table: tushare_daily
      primary_key: [ts_code, trade_date]
    fields:
      default: [ts_code, trade_date, close]
    coverage:
      enabled: true
      date_field: trade_date
""",
        encoding="utf-8",
    )
    (tmp_path / "processed_interfaces.yaml").write_text("processed_interfaces: {}\n", encoding="utf-8")
    conn = object()

    class DummyConnection:
        def __enter__(self):
            return conn

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(server, "registry_path", lambda: tmp_path)
    monkeypatch.setattr(server, "mysql_config", lambda: SimpleNamespace(database="tushare_data"))
    monkeypatch.setattr(server, "connect", lambda cfg: DummyConnection())
    monkeypatch.setattr(server, "table_exists", lambda actual_conn, table, database: False)
    monkeypatch.setattr(
        server,
        "columns_for_table",
        lambda actual_conn, table, database: (_ for _ in ()).throw(AssertionError("columns_for_table called")),
    )

    with pytest.raises(ValueError, match="本地表不存在: tushare_daily"):
        build_preview_payload("daily", {})
