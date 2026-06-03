from __future__ import annotations

from pathlib import Path

from tushare_viewer.registry import CoverageConfig, load_registry


def test_load_registry_reads_interfaces(tmp_path: Path) -> None:
    (tmp_path / "interfaces.yaml").write_text(
        """
interfaces:
  trade_cal:
    api_name: trade_cal
    local_table: tushare_trade_cal
    tushare_hierarchy: [股票数据, 基础数据, 交易日历]
    description: 交易日历
    purpose: [提供交易日覆盖基准]
    local_storage:
      database: tushare_data
      table: tushare_trade_cal
      primary_key: [exchange, cal_date]
    fields:
      default: [exchange, cal_date, is_open]
    coverage:
      enabled: true
      role: trade_calendar_source
      calendar_gap_capable: false
      calendar_gap_check: false
""",
        encoding="utf-8",
    )
    (tmp_path / "processed_interfaces.yaml").write_text("processed_interfaces: {}\n", encoding="utf-8")

    registry = load_registry(tmp_path)

    assert registry.root == tmp_path
    assert registry.interfaces[0].api_name == "trade_cal"
    assert registry.interfaces[0].coverage == CoverageConfig(
        enabled=True,
        calendar_gap_capable=False,
        calendar_gap_check=False,
        date_field=None,
        date_field_type="yyyymmdd",
        role="trade_calendar_source",
        optional_group_filters=(),
    )


def test_tushare_hierarchy_rejects_more_than_three_levels(tmp_path: Path) -> None:
    (tmp_path / "interfaces.yaml").write_text(
        """
interfaces:
  bad:
    api_name: bad
    local_table: bad_table
    tushare_hierarchy: [a, b, c, d]
    description: bad
    purpose: []
    fields:
      default: []
    coverage:
      enabled: false
""",
        encoding="utf-8",
    )
    (tmp_path / "processed_interfaces.yaml").write_text("processed_interfaces: {}\n", encoding="utf-8")

    try:
        load_registry(tmp_path)
    except ValueError as exc:
        assert "tushare_hierarchy" in str(exc)
    else:
        raise AssertionError("expected ValueError")
