from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from zoneinfo import ZoneInfo


BEIJING_TZ = ZoneInfo("Asia/Shanghai")


@dataclass(frozen=True)
class MySQLConfig:
    host: str
    port: int
    user: str
    password: str = field(repr=False)
    database: str


def load_dotenv_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def load_env_files(project_root: Path | None = None) -> None:
    root = project_root or Path.cwd()
    load_dotenv_file(root / ".env")
    load_dotenv_file(root / ".env.example")


def mysql_config_from_env() -> MySQLConfig:
    try:
        port = int(os.getenv("TUSHARE_MYSQL_PORT", "3306"))
    except ValueError as exc:
        raise ValueError("TUSHARE_MYSQL_PORT must be an integer") from exc
    return MySQLConfig(
        host=os.getenv("TUSHARE_MYSQL_HOST", "127.0.0.1"),
        port=port,
        user=os.getenv("TUSHARE_MYSQL_USER", "root"),
        password=os.getenv("TUSHARE_MYSQL_PWD", ""),
        database=os.getenv("TUSHARE_MYSQL_DATABASE", "tushare_data"),
    )


def mysql_config(project_root: Path | None = None) -> MySQLConfig:
    load_env_files(project_root)
    return mysql_config_from_env()


def registry_path(project_root: Path | None = None) -> Path:
    load_env_files(project_root)
    configured = os.getenv("TUSHARE_VIEWER_REGISTRY")
    if configured:
        return Path(configured)
    return (project_root or Path.cwd()) / "registry" / "sample"


def trade_calendar_exchange(project_root: Path | None = None) -> str:
    load_env_files(project_root)
    return os.getenv("TUSHARE_TRADE_CAL_EXCHANGE", "SSE")


def redact(message: str, secrets: list[str]) -> str:
    redacted = message
    for secret in secrets:
        if secret:
            redacted = redacted.replace(secret, "<redacted>")
    return redacted


def check_config() -> None:
    cfg = mysql_config()
    if cfg.port <= 0 or cfg.port > 65535:
        raise ValueError("TUSHARE_MYSQL_PORT must be between 1 and 65535")
