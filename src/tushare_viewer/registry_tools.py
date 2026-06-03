from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path

import yaml


EXCLUDED_NAMES = {
    ".env",
    ".env.example",
    ".runtime",
    ".superpowers",
    "__pycache__",
    ".pytest_cache",
    "private",
    "runtime",
    "cache",
    "caches",
}
BASE_EXPORT_FILES = ["interfaces.yaml", "processed_interfaces.yaml", "TABLES.md", "PROCESSED_TABLES.md"]
SQL_MIGRATION_NAME = re.compile(r"^[0-9]{3,}_.*\.sql$")
VALID_PROFILES = {"sample", "full-local", "custom"}
SECRET_PATTERNS = [
    re.compile(r"\btushare_token\b", re.IGNORECASE),
    re.compile(r"\btushare_mysql_pwd\b", re.IGNORECASE),
    re.compile(r"\bpassword\s*[=:]", re.IGNORECASE),
    re.compile(r"\bapi_key\b", re.IGNORECASE),
    re.compile(r"\btoken\s*[=:]", re.IGNORECASE),
    re.compile(r"\bsecret(?:[_-]?(?:key|token|value))?\s*[=:]", re.IGNORECASE),
]


@dataclass(frozen=True)
class AuditResult:
    source: Path
    exportable_files: list[str]
    excluded_files: list[str]
    generated_templates: list[str]

    def to_text(self) -> str:
        return "\n".join(
            [
                f"Source: {self.source}",
                "Exportable:",
                *[f"  - {item}" for item in self.exportable_files],
                "Excluded:",
                *[f"  - {item}" for item in self.excluded_files],
                "Generated templates:",
                *[f"  - {item}" for item in self.generated_templates],
            ]
        )


@dataclass(frozen=True)
class ExportResult:
    output: Path
    copied_files: list[str]

    def to_text(self) -> str:
        return "\n".join([f"Output: {self.output}", "Copied:", *[f"  - {item}" for item in self.copied_files]])


def _relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _is_excluded(path: Path, root: Path) -> bool:
    rel_parts = path.relative_to(root).parts
    return any(part in EXCLUDED_NAMES for part in rel_parts)


def _is_exportable_sql(path: Path, root: Path) -> bool:
    rel = path.relative_to(root).as_posix()
    return rel.startswith("sql/") and SQL_MIGRATION_NAME.fullmatch(path.name) is not None


def _validate_yaml(path: Path) -> None:
    try:
        yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in exportable file: {path}") from exc


def _has_secret_content(path: Path) -> bool:
    content = path.read_text(encoding="utf-8")
    return any(pattern.search(content) for pattern in SECRET_PATTERNS)


def _is_relative_to(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _exportable_candidates(root: Path) -> list[str]:
    candidates = [item for item in BASE_EXPORT_FILES if (root / item).exists()]
    sql_root = root / "sql"
    if sql_root.exists():
        for path in sql_root.rglob("*"):
            if path.is_dir():
                continue
            rel = _relative(path, root)
            if not _is_excluded(path, root) and _is_exportable_sql(path, root):
                candidates.append(rel)
    return sorted(set(candidates))


def _is_empty_directory(path: Path) -> bool:
    return path.is_dir() and next(path.iterdir(), None) is None


def audit_registry(source: str | Path) -> AuditResult:
    root = Path(source)
    exportable: list[str] = []
    excluded: list[str] = []
    for path in root.rglob("*"):
        if path.is_dir():
            continue
        rel = _relative(path, root)
        if _is_excluded(path, root):
            excluded.append(rel)
            continue
        if path.is_symlink():
            continue
        if rel in BASE_EXPORT_FILES or _is_exportable_sql(path, root):
            exportable.append(rel)
    return AuditResult(
        source=root,
        exportable_files=sorted(exportable),
        excluded_files=sorted(excluded),
        generated_templates=["README.md", "AGENTS.md", "AI_QUICKSTART.md", ".env.template"],
    )


def export_registry(source: str | Path, profile: str, output: str | Path) -> ExportResult:
    if profile not in VALID_PROFILES:
        raise ValueError(f"Unknown profile: {profile}")

    root_path = Path(source)
    if not root_path.exists() or not root_path.is_dir():
        raise ValueError(f"Source must exist and be a directory: {root_path}")

    root = root_path.resolve()
    target = Path(output).resolve(strict=False)
    if target == root or _is_relative_to(target, root):
        raise ValueError("Output must not be equal to or inside source")
    if target.exists() and not _is_empty_directory(target):
        raise ValueError("Output directory must be empty or absent")

    copied: list[str] = []
    allowed = _exportable_candidates(root)

    for rel in allowed:
        src = root / rel
        if not src.exists() or _is_excluded(src, root):
            continue
        if src.is_symlink():
            raise ValueError(f"Refusing to export symlink file: {rel}")
        resolved_src = src.resolve()
        if not _is_relative_to(resolved_src, root):
            raise ValueError(f"Refusing to export file outside source: {rel}")
        if src.suffix in {".yaml", ".yml"}:
            _validate_yaml(src)
        if _has_secret_content(src):
            raise ValueError(f"Refusing to export file with secret-like content: {rel}")

    target.mkdir(parents=True, exist_ok=True)
    for rel in allowed:
        src = root / rel
        if not src.exists() or _is_excluded(src, root):
            continue
        dst = target / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied.append(rel)
    return ExportResult(output=target, copied_files=copied)
