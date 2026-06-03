from __future__ import annotations

from pathlib import Path

import pytest

from tushare_viewer.config import (
    MySQLConfig,
    check_config,
    load_dotenv_file,
    mysql_config_from_env,
    redact,
)


def test_load_dotenv_file_does_not_override_existing_env(tmp_path: Path, monkeypatch) -> None:
    env_file = tmp_path / ".env.example"
    env_file.write_text(
        "TUSHARE_MYSQL_HOST=192.168.1.10\n"
        "TUSHARE_MYSQL_USER=root\n"
        "TUSHARE_MYSQL_PWD=secret\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("TUSHARE_MYSQL_HOST", "127.0.0.1")
    monkeypatch.delenv("TUSHARE_MYSQL_USER", raising=False)
    monkeypatch.delenv("TUSHARE_MYSQL_PWD", raising=False)

    load_dotenv_file(env_file)

    assert mysql_config_from_env().host == "127.0.0.1"
    assert mysql_config_from_env().user == "root"
    assert mysql_config_from_env().password == "secret"


def test_mysql_config_defaults(monkeypatch) -> None:
    monkeypatch.delenv("TUSHARE_MYSQL_HOST", raising=False)
    monkeypatch.delenv("TUSHARE_MYSQL_PORT", raising=False)
    monkeypatch.delenv("TUSHARE_MYSQL_USER", raising=False)
    monkeypatch.delenv("TUSHARE_MYSQL_PWD", raising=False)
    monkeypatch.delenv("TUSHARE_MYSQL_DATABASE", raising=False)

    assert mysql_config_from_env() == MySQLConfig(
        host="127.0.0.1",
        port=3306,
        user="root",
        password="",
        database="tushare_data",
    )


def test_redact_removes_password_values() -> None:
    message = "Access denied for user root with password super-secret-value"

    assert "super-secret-value" not in redact(message, ["super-secret-value"])
    assert "<redacted>" in redact(message, ["super-secret-value"])


def test_mysql_config_repr_hides_password() -> None:
    cfg = MySQLConfig(
        host="127.0.0.1",
        port=3306,
        user="root",
        password="super-secret-value",
        database="tushare_data",
    )

    assert "super-secret-value" not in repr(cfg)


@pytest.mark.parametrize("port", ["1", "65535"])
def test_check_config_accepts_valid_port_bounds(tmp_path: Path, monkeypatch, port: str) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TUSHARE_MYSQL_PORT", port)

    check_config()


@pytest.mark.parametrize("port", ["0", "65536"])
def test_check_config_rejects_invalid_port_bounds(tmp_path: Path, monkeypatch, port: str) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TUSHARE_MYSQL_PORT", port)

    with pytest.raises(ValueError, match="TUSHARE_MYSQL_PORT must be between 1 and 65535"):
        check_config()
