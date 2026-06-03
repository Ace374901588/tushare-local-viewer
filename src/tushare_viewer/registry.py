from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class CoverageConfig:
    enabled: bool
    calendar_gap_capable: bool = False
    calendar_gap_check: bool = False
    date_field: str | None = None
    date_field_type: str = "yyyymmdd"
    role: str | None = None
    optional_group_filters: tuple[str, ...] = ()


@dataclass(frozen=True)
class InterfaceMeta:
    api_name: str
    local_table: str
    tushare_hierarchy: tuple[str, ...]
    description: str
    purpose: tuple[str, ...]
    database: str
    primary_key: tuple[str, ...]
    fields: tuple[str, ...]
    coverage: CoverageConfig
    raw: dict[str, Any]
    kind: str = "raw"


@dataclass(frozen=True)
class Registry:
    root: Path
    interfaces: tuple[InterfaceMeta, ...]


def _coverage_from(raw: dict[str, Any]) -> CoverageConfig:
    coverage = raw.get("coverage") or {}
    return CoverageConfig(
        enabled=bool(coverage.get("enabled", False)),
        calendar_gap_capable=bool(coverage.get("calendar_gap_capable", False)),
        calendar_gap_check=bool(coverage.get("calendar_gap_check", False)),
        date_field=coverage.get("date_field"),
        date_field_type=coverage.get("date_field_type", "yyyymmdd"),
        role=coverage.get("role"),
        optional_group_filters=tuple(coverage.get("optional_group_filters") or ()),
    )


def _interface_from(key: str, raw: dict[str, Any], kind: str) -> InterfaceMeta:
    storage = raw.get("local_storage") or {}
    fields = raw.get("fields") or {}
    default_fields = tuple(fields.get("default") or raw.get("output_fields") or ())
    optional_fields = tuple(fields.get("optional_used") or ())
    hierarchy = tuple(raw.get("tushare_hierarchy") or ())
    if len(hierarchy) > 3:
        raise ValueError(f"{key}.tushare_hierarchy must have at most 3 levels")
    return InterfaceMeta(
        api_name=raw.get("api_name", key),
        local_table=raw.get("local_table") or storage.get("table") or key,
        tushare_hierarchy=hierarchy,
        description=raw.get("description", ""),
        purpose=tuple(raw.get("purpose") or ()),
        database=storage.get("database", "tushare_data"),
        primary_key=tuple(storage.get("primary_key") or ()),
        fields=default_fields + optional_fields,
        coverage=_coverage_from(raw),
        raw=raw,
        kind=kind,
    )


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data or {}


def load_registry(root: Path) -> Registry:
    interfaces_data = _load_yaml(root / "interfaces.yaml")
    processed_data = _load_yaml(root / "processed_interfaces.yaml")
    interfaces: list[InterfaceMeta] = []
    for key, raw in (interfaces_data.get("interfaces") or {}).items():
        interfaces.append(_interface_from(key, raw, "raw"))
    for key, raw in (processed_data.get("processed_interfaces") or {}).items():
        interfaces.append(_interface_from(key, raw, "processed"))
    return Registry(root=root, interfaces=tuple(interfaces))
