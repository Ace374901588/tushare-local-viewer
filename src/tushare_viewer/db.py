from __future__ import annotations

import re
from typing import Any

import pymysql
from pymysql.cursors import DictCursor

from .config import MySQLConfig, mysql_config


IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
SELECT_RE = re.compile(r"^\s*SELECT\b", re.IGNORECASE)
MAX_PREVIEW_PAGE_SIZE = 1000


class DatabaseError(RuntimeError):
    pass


def quote_identifier(identifier: str) -> str:
    if not IDENTIFIER_RE.fullmatch(identifier):
        raise DatabaseError(f"Unsafe SQL identifier: {identifier!r}")
    return f"`{identifier}`"


def connect(config: MySQLConfig | None = None):
    cfg = config or mysql_config()
    conn = pymysql.connect(
        host=cfg.host,
        port=cfg.port,
        user=cfg.user,
        password=cfg.password,
        database=cfg.database,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=True,
    )
    with conn.cursor() as cur:
        cur.execute("SET SESSION TRANSACTION READ ONLY")
    return conn


def table_exists(conn, table: str, database: str) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*) AS n
            FROM information_schema.tables
            WHERE table_schema = %s AND table_name = %s
            """,
            (database, table),
        )
        return int(cur.fetchone()["n"]) > 0


def columns_for_table(conn, table: str, database: str) -> list[str]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT column_name AS column_name
            FROM information_schema.columns
            WHERE table_schema = %s AND table_name = %s
            ORDER BY ordinal_position
            """,
            (database, table),
        )
        return [row["column_name"] for row in cur.fetchall()]


def build_preview_sql(
    table: str,
    columns: list[str],
    filters: dict[str, Any],
    date_field: str | None,
    start_date: str | None,
    end_date: str | None,
    order_field: str | None,
    page: int,
    page_size: int,
) -> tuple[str, list[Any]]:
    if page < 1:
        raise DatabaseError("page must be greater than or equal to 1")
    if page_size < 1:
        raise DatabaseError("page_size must be greater than or equal to 1")
    if page_size > MAX_PREVIEW_PAGE_SIZE:
        raise DatabaseError(f"page_size must be less than or equal to {MAX_PREVIEW_PAGE_SIZE}")

    selected = ", ".join(quote_identifier(column) for column in columns) if columns else "*"
    where: list[str] = []
    params: list[Any] = []
    for key, value in filters.items():
        where.append(f"{quote_identifier(key)} = %s")
        params.append(value)
    if date_field and start_date and end_date:
        where.append(f"{quote_identifier(date_field)} BETWEEN %s AND %s")
        params.extend([start_date, end_date])
    where_sql = f" WHERE {' AND '.join(where)}" if where else ""
    order_sql = f" ORDER BY {quote_identifier(order_field)} DESC" if order_field else ""
    limit = page_size
    offset = (page - 1) * page_size
    params.extend([limit, offset])
    sql = f"SELECT {selected} FROM {quote_identifier(table)}{where_sql}{order_sql} LIMIT %s OFFSET %s"
    return sql, params


def preview_rows(conn, sql: str, params: list[Any]) -> list[dict[str, Any]]:
    if not SELECT_RE.match(sql):
        raise DatabaseError("Preview queries must be SELECT statements")
    if ";" in sql:
        raise DatabaseError("Preview queries must not contain multiple statements")
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return list(cur.fetchall())
