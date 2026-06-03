from __future__ import annotations

from pathlib import Path

import pytest

from tushare_viewer.registry_tools import audit_registry, export_registry


def test_audit_registry_classifies_files(tmp_path: Path) -> None:
    (tmp_path / "interfaces.yaml").write_text("interfaces: {}\n", encoding="utf-8")
    (tmp_path / ".env.example").write_text("TUSHARE_MYSQL_PWD=secret\n", encoding="utf-8")
    (tmp_path / "sql").mkdir()
    (tmp_path / "sql" / "001_create_tushare_trade_cal.sql").write_text("CREATE TABLE IF NOT EXISTS x (id int);\n", encoding="utf-8")

    result = audit_registry(tmp_path)

    assert "interfaces.yaml" in result.exportable_files
    assert ".env.example" in result.excluded_files
    assert "sql/001_create_tushare_trade_cal.sql" in result.exportable_files


def test_export_registry_sample_copies_safe_files(tmp_path: Path) -> None:
    source = tmp_path / "source"
    output = tmp_path / "out"
    source.mkdir()
    (source / "interfaces.yaml").write_text("interfaces: {}\n", encoding="utf-8")
    (source / "processed_interfaces.yaml").write_text("processed_interfaces: {}\n", encoding="utf-8")
    (source / ".env.example").write_text("TUSHARE_MYSQL_PWD=secret\n", encoding="utf-8")

    result = export_registry(source, "sample", output)

    assert (output / "interfaces.yaml").exists()
    assert not (output / ".env.example").exists()
    assert result.copied_files == ["interfaces.yaml", "processed_interfaces.yaml"]


def test_audit_registry_excludes_nested_blocked_paths(tmp_path: Path) -> None:
    (tmp_path / "sql").mkdir()
    (tmp_path / "sql" / ".env.example").write_text("TUSHARE_MYSQL_PWD=secret\n", encoding="utf-8")
    (tmp_path / ".runtime").mkdir()
    (tmp_path / ".runtime" / "foo").write_text("runtime data\n", encoding="utf-8")
    (tmp_path / ".superpowers").mkdir()
    (tmp_path / ".superpowers" / "foo").write_text("local data\n", encoding="utf-8")

    result = audit_registry(tmp_path)

    assert result.exportable_files == []
    assert result.excluded_files == [".runtime/foo", ".superpowers/foo", "sql/.env.example"]


def test_export_registry_does_not_copy_nested_excluded_paths(tmp_path: Path) -> None:
    source = tmp_path / "source"
    output = tmp_path / "out"
    (source / "sql").mkdir(parents=True)
    (source / "interfaces.yaml").write_text("interfaces: {}\n", encoding="utf-8")
    (source / "sql" / ".env.example").write_text("TUSHARE_MYSQL_PWD=secret\n", encoding="utf-8")
    (source / ".runtime").mkdir()
    (source / ".runtime" / "foo").write_text("runtime data\n", encoding="utf-8")
    (source / ".superpowers").mkdir()
    (source / ".superpowers" / "foo").write_text("local data\n", encoding="utf-8")

    result = export_registry(source, "sample", output)

    assert result.copied_files == ["interfaces.yaml"]
    assert not (output / "sql" / ".env.example").exists()
    assert not (output / ".runtime" / "foo").exists()
    assert not (output / ".superpowers" / "foo").exists()


def test_audit_registry_excludes_private_runtime_cache_sql_paths(tmp_path: Path) -> None:
    sql = tmp_path / "sql"
    (sql / "private").mkdir(parents=True)
    (sql / "runtime").mkdir()
    (sql / "cache").mkdir()
    (sql / "private" / "001_private.sql").write_text("CREATE TABLE private_x (id int);\n", encoding="utf-8")
    (sql / "runtime" / "001_runtime.sql").write_text("CREATE TABLE runtime_x (id int);\n", encoding="utf-8")
    (sql / "cache" / "001_cache.sql").write_text("CREATE TABLE cache_x (id int);\n", encoding="utf-8")

    result = audit_registry(tmp_path)

    assert result.exportable_files == []
    assert result.excluded_files == [
        "sql/cache/001_cache.sql",
        "sql/private/001_private.sql",
        "sql/runtime/001_runtime.sql",
    ]


def test_export_registry_does_not_copy_private_runtime_cache_sql_paths(tmp_path: Path) -> None:
    source = tmp_path / "source"
    output = tmp_path / "out"
    sql = source / "sql"
    (sql / "private").mkdir(parents=True)
    (sql / "runtime").mkdir()
    (sql / "cache").mkdir()
    (source / "interfaces.yaml").write_text("interfaces: {}\n", encoding="utf-8")
    (sql / "private" / "001_private.sql").write_text("CREATE TABLE private_x (id int);\n", encoding="utf-8")
    (sql / "runtime" / "001_runtime.sql").write_text("CREATE TABLE runtime_x (id int);\n", encoding="utf-8")
    (sql / "cache" / "001_cache.sql").write_text("CREATE TABLE cache_x (id int);\n", encoding="utf-8")

    result = export_registry(source, "sample", output)

    assert result.copied_files == ["interfaces.yaml"]
    assert not (output / "sql" / "private" / "001_private.sql").exists()
    assert not (output / "sql" / "runtime" / "001_runtime.sql").exists()
    assert not (output / "sql" / "cache" / "001_cache.sql").exists()


def test_audit_registry_ignores_non_migration_sql_artifacts(tmp_path: Path) -> None:
    sql = tmp_path / "sql"
    sql.mkdir()
    (sql / "001_create_tushare_trade_cal.sql").write_text("CREATE TABLE trade_cal (id int);\n", encoding="utf-8")
    (sql / "012_create_processed_market_daily_overview.sql").write_text("CREATE TABLE overview (id int);\n", encoding="utf-8")
    (sql / "local_dump.txt").write_text("dump\n", encoding="utf-8")
    (sql / "schema.bak").write_text("backup\n", encoding="utf-8")
    (sql / "create_table.sql").write_text("CREATE TABLE x (id int);\n", encoding="utf-8")
    (sql / "1_create.sql").write_text("CREATE TABLE x (id int);\n", encoding="utf-8")

    result = audit_registry(tmp_path)

    assert result.exportable_files == [
        "sql/001_create_tushare_trade_cal.sql",
        "sql/012_create_processed_market_daily_overview.sql",
    ]


def test_export_registry_ignores_non_migration_sql_artifacts(tmp_path: Path) -> None:
    source = tmp_path / "source"
    output = tmp_path / "out"
    sql = source / "sql"
    sql.mkdir(parents=True)
    (source / "interfaces.yaml").write_text("interfaces: {}\n", encoding="utf-8")
    (sql / "001_create_tushare_trade_cal.sql").write_text("CREATE TABLE trade_cal (id int);\n", encoding="utf-8")
    (sql / "012_create_processed_market_daily_overview.sql").write_text("CREATE TABLE overview (id int);\n", encoding="utf-8")
    (sql / "local_dump.txt").write_text("dump\n", encoding="utf-8")
    (sql / "schema.bak").write_text("backup\n", encoding="utf-8")
    (sql / "create_table.sql").write_text("CREATE TABLE x (id int);\n", encoding="utf-8")
    (sql / "1_create.sql").write_text("CREATE TABLE x (id int);\n", encoding="utf-8")

    result = export_registry(source, "sample", output)

    assert result.copied_files == [
        "interfaces.yaml",
        "sql/001_create_tushare_trade_cal.sql",
        "sql/012_create_processed_market_daily_overview.sql",
    ]
    assert not (output / "sql" / "local_dump.txt").exists()
    assert not (output / "sql" / "schema.bak").exists()
    assert not (output / "sql" / "create_table.sql").exists()
    assert not (output / "sql" / "1_create.sql").exists()


def test_export_registry_blocks_malformed_yaml(tmp_path: Path) -> None:
    source = tmp_path / "source"
    output = tmp_path / "out"
    source.mkdir()
    (source / "interfaces.yaml").write_text("interfaces:\n  - broken: [\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid YAML"):
        export_registry(source, "sample", output)

    assert not output.exists()


def test_export_registry_rejects_output_inside_source_before_copying(tmp_path: Path) -> None:
    source = tmp_path / "source"
    output = source / "out"
    source.mkdir()
    (source / "interfaces.yaml").write_text("interfaces: {}\n", encoding="utf-8")

    with pytest.raises(ValueError, match="inside source"):
        export_registry(source, "sample", output)

    assert not output.exists()


def test_export_registry_rejects_existing_output_with_env_file(tmp_path: Path) -> None:
    source = tmp_path / "source"
    output = tmp_path / "out"
    source.mkdir()
    output.mkdir()
    (source / "interfaces.yaml").write_text("interfaces: {}\n", encoding="utf-8")
    (output / ".env.example").write_text("TUSHARE_MYSQL_PWD=secret\n", encoding="utf-8")

    with pytest.raises(ValueError, match="empty or absent"):
        export_registry(source, "sample", output)

    assert not (output / "interfaces.yaml").exists()


def test_export_registry_rejects_existing_output_with_private_sql(tmp_path: Path) -> None:
    source = tmp_path / "source"
    output = tmp_path / "out"
    source.mkdir()
    (output / "sql" / "private").mkdir(parents=True)
    (source / "interfaces.yaml").write_text("interfaces: {}\n", encoding="utf-8")
    (output / "sql" / "private" / "001_private.sql").write_text("CREATE TABLE private_x (id int);\n", encoding="utf-8")

    with pytest.raises(ValueError, match="empty or absent"):
        export_registry(source, "sample", output)

    assert not (output / "interfaces.yaml").exists()


def test_export_registry_allows_existing_empty_output(tmp_path: Path) -> None:
    source = tmp_path / "source"
    output = tmp_path / "out"
    source.mkdir()
    output.mkdir()
    (source / "interfaces.yaml").write_text("interfaces: {}\n", encoding="utf-8")

    result = export_registry(source, "sample", output)

    assert result.copied_files == ["interfaces.yaml"]
    assert (output / "interfaces.yaml").exists()


def test_export_registry_rejects_symlinked_exportable_sql(tmp_path: Path) -> None:
    source = tmp_path / "source"
    output = tmp_path / "out"
    target = tmp_path / "target.sql"
    (source / "sql").mkdir(parents=True)
    target.write_text("CREATE TABLE IF NOT EXISTS x (id int);\n", encoding="utf-8")
    link = source / "sql" / "001_create_tushare_trade_cal.sql"
    try:
        link.symlink_to(target)
    except OSError as exc:
        pytest.skip(f"platform blocks symlink creation: {exc}")

    with pytest.raises(ValueError, match="symlink"):
        export_registry(source, "sample", output)


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("interfaces.yaml", "interfaces:\n  token: TUSHARE_TOKEN\n"),
        ("TABLES.md", "password=secret\n"),
        ("sql/001_create_tushare_trade_cal.sql", "CREATE TABLE x (api_key varchar(32));\n"),
    ],
)
def test_export_registry_blocks_secret_content(tmp_path: Path, name: str, content: str) -> None:
    source = tmp_path / "source"
    output = tmp_path / "out"
    source.mkdir()
    path = source / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match="secret"):
        export_registry(source, "sample", output)


def test_export_registry_allows_plain_secret_word_without_assignment(tmp_path: Path) -> None:
    source = tmp_path / "source"
    output = tmp_path / "out"
    source.mkdir()
    (source / "PROCESSED_TABLES.md").write_text(
        "This document explains secret-like scanning rules without storing credentials.\n",
        encoding="utf-8",
    )

    result = export_registry(source, "sample", output)

    assert result.copied_files == ["PROCESSED_TABLES.md"]
    assert (output / "PROCESSED_TABLES.md").exists()


def test_export_registry_rejects_invalid_profile(tmp_path: Path) -> None:
    source = tmp_path / "source"
    output = tmp_path / "out"
    source.mkdir()

    with pytest.raises(ValueError, match="Unknown profile"):
        export_registry(source, "unknown", output)
