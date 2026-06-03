from __future__ import annotations

import json
import mimetypes
import os
from datetime import date, datetime
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .config import MySQLConfig, mysql_config, registry_path, redact
from .db import build_preview_sql, columns_for_table, connect, preview_rows, table_exists
from .preview import parse_preview_request
from .registry import InterfaceMeta, load_registry

STATIC_DIR = Path(__file__).resolve().parent / "static"


def json_response(payload: dict, status: int = 200) -> tuple[int, dict[str, str], bytes]:
    body = json.dumps(payload, ensure_ascii=False, default=json_default).encode("utf-8")
    return status, {
        "Content-Type": "application/json; charset=utf-8",
        "Content-Length": str(len(body)),
    }, body


def json_default(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def format_api_error(exc: Exception, config: MySQLConfig | None = None) -> tuple[int, dict]:
    secrets = [os.environ.get("TUSHARE_MYSQL_PWD")]
    if config is not None:
        secrets.append(config.password)
    if isinstance(exc, ValueError):
        message = redact(str(exc), [secret for secret in secrets if secret])
        return 400, {"error": type(exc).__name__, "message": message}
    return 500, {"error": type(exc).__name__, "message": "internal server error"}


def _purpose_text(meta: InterfaceMeta) -> str:
    return meta.purpose[0] if meta.purpose else meta.description


def build_overview_payload(registry_root: Path | None = None, include_database: bool = True) -> dict:
    root = registry_root or registry_path()
    registry = load_registry(root)
    cfg = mysql_config()
    exists_by_table: dict[str, bool | None] = {}
    if include_database:
        with connect(cfg) as conn:
            for meta in registry.interfaces:
                exists_by_table[meta.local_table] = table_exists(conn, meta.local_table, cfg.database)
    rows = []
    for meta in registry.interfaces:
        rows.append(
            {
                "api_name": meta.api_name,
                "kind": meta.kind,
                "local_table": meta.local_table,
                "purpose": _purpose_text(meta),
                "coverage_enabled": meta.coverage.enabled,
                "calendar_gap_check": meta.coverage.calendar_gap_check,
                "date_field": meta.coverage.date_field,
                "table_exists": exists_by_table.get(meta.local_table),
                "window_label": "按 registry 配置",
                "recent_days": [],
                "missing_count": None,
            }
        )
    return {"registry": str(root), "rows": rows}


def build_detail_payload(api_name: str) -> dict:
    registry = load_registry(registry_path())
    metas = {meta.api_name: meta for meta in registry.interfaces}
    if api_name not in metas:
        raise ValueError(f"接口未登记: {api_name}")
    meta = metas[api_name]
    return {
        "api_name": meta.api_name,
        "local_table": meta.local_table,
        "purpose": _purpose_text(meta),
        "coverage_enabled": meta.coverage.enabled,
        "calendar_gap_check": meta.coverage.calendar_gap_check,
        "date_field": meta.coverage.date_field,
        "filters": list(meta.coverage.optional_group_filters),
    }


def build_preview_payload(api_name: str, query: dict[str, list[str]]) -> dict:
    registry = load_registry(registry_path())
    metas = {meta.api_name: meta for meta in registry.interfaces}
    if api_name not in metas:
        raise ValueError(f"接口未登记: {api_name}")
    meta = metas[api_name]
    allowed_filters = set(meta.coverage.optional_group_filters)
    if "ts_code" in meta.fields:
        allowed_filters.add("ts_code")
    request = parse_preview_request(query, allowed_filters)
    cfg = mysql_config()
    with connect(cfg) as conn:
        if not table_exists(conn, meta.local_table, cfg.database):
            raise ValueError(f"本地表不存在: {meta.local_table}")
        columns = columns_for_table(conn, meta.local_table, cfg.database)
        if not columns:
            raise ValueError(f"本地表没有可预览字段: {meta.local_table}")
        selected = [field for field in meta.fields if field in columns] or columns[:20]
        sql, params = build_preview_sql(
            table=meta.local_table,
            columns=selected,
            filters=request.filters,
            date_field=meta.coverage.date_field,
            start_date=request.start_date,
            end_date=request.end_date,
            order_field=meta.coverage.date_field if meta.coverage.date_field in columns else None,
            page=request.page,
            page_size=request.page_size,
        )
        rows = preview_rows(conn, sql, params)
    return {"api_name": api_name, "columns": selected, "rows": rows, "page": request.page, "page_size": request.page_size}


class ViewerRequestHandler(BaseHTTPRequestHandler):
    server_version = "TuShareLocalViewer/0.1"

    def log_message(self, fmt: str, *args) -> None:
        print(f"{self.address_string()} - {fmt % args}")

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._send_file(STATIC_DIR / "index.html")
            return
        if parsed.path.startswith("/static/"):
            self._send_file(STATIC_DIR / parsed.path.removeprefix("/static/"))
            return
        if parsed.path == "/api/health":
            self._send_json({"ok": True})
            return
        if parsed.path == "/api/overview":
            self._handle_api(lambda: build_overview_payload())
            return
        if parsed.path == "/api/detail":
            query = parse_qs(parsed.query)
            api_name = (query.get("api") or [""])[0]
            self._handle_api(lambda: build_detail_payload(api_name))
            return
        if parsed.path == "/api/preview":
            query = parse_qs(parsed.query)
            api_name = (query.get("api") or [""])[0]
            query.pop("api", None)
            self._handle_api(lambda: build_preview_payload(api_name, query))
            return
        if parsed.path.startswith("/api/"):
            self._send_json({"error": "not_found", "path": parsed.path}, status=404)
            return
        self.send_error(404, "Not Found")

    def _handle_api(self, build_payload) -> None:
        try:
            self._send_json(build_payload())
        except Exception as exc:
            try:
                cfg = mysql_config()
            except Exception:
                cfg = None
            status, payload = format_api_error(exc, cfg)
            self._send_json(payload, status=status)

    def _send_json(self, payload: dict, status: int = 200) -> None:
        status_code, headers, body = json_response(payload, status)
        self.send_response(status_code)
        for key, value in headers.items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path) -> None:
        resolved = path.resolve()
        if STATIC_DIR not in resolved.parents and resolved != STATIC_DIR / "index.html":
            self.send_error(403, "Forbidden")
            return
        if not resolved.exists() or not resolved.is_file():
            self.send_error(404, "Not Found")
            return
        body = resolved.read_bytes()
        content_type = mimetypes.guess_type(str(resolved))[0] or "application/octet-stream"
        if resolved.suffix in {".html", ".css", ".js"}:
            content_type += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve(host: str = "127.0.0.1", port: int = 8770) -> None:
    server = ThreadingHTTPServer((host, port), ViewerRequestHandler)
    print(f"TuShare Local Viewer: http://{host}:{port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopping TuShare Local Viewer")
    finally:
        server.server_close()
