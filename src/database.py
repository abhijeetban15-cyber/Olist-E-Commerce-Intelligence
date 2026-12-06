"""SQLite database creation, loading, and business query execution layer."""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Optional

import pandas as pd

from src.config import (
    BUSINESS_QUERIES_SQL_PATH,
    DB_PATH,
    REPORTS_DIR,
    SCHEMA_SQL_PATH,
)


@dataclass
class NamedQuery:
    """Represents a named SQL query parsed from business_queries.sql."""

    query_id: str
    title: str
    sql: str


def build_sqlite_database(
    tables: Mapping[str, pd.DataFrame],
    db_path: Path = DB_PATH,
    schema_sql_path: Path = SCHEMA_SQL_PATH,
) -> Path:
    """Create the SQLite database from schema.sql and populate all analytical tables."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    schema_sql = schema_sql_path.read_text(encoding="utf-8")

    conn = sqlite3.connect(str(db_path))
    try:
        conn.executescript(schema_sql)

        # Load dimensions first, then facts (consistent with FK hierarchy)
        load_order = [
            "dim_customers",
            "dim_products",
            "dim_sellers",
            "dim_geolocation",
            "fact_orders",
            "fact_order_items",
            "fact_payments",
            "fact_reviews",
        ]
        for table_name in load_order:
            df = tables.get(table_name)
            if df is None or df.empty:
                continue
            df_to_write = df.copy()
            # Serialize datetime columns to ISO strings for consistent SQLite sorting/filtering
            for col in df_to_write.columns:
                if pd.api.types.is_datetime64_any_dtype(df_to_write[col]):
                    df_to_write[col] = df_to_write[col].dt.strftime("%Y-%m-%d %H:%M:%S")
            df_to_write.to_sql(
                table_name,
                conn,
                if_exists="append",
                index=False,
                chunksize=5000,
            )
        conn.commit()
    finally:
        conn.close()

    return db_path


def parse_named_queries(
    sql_path: Path = BUSINESS_QUERIES_SQL_PATH,
) -> List[NamedQuery]:
    """Parse `-- name: <id> | <title>` blocks from a SQL file."""
    content = sql_path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"^--\s*name:\s*([a-zA-Z0-9_]+)\s*\|\s*(.+)$", re.MULTILINE
    )
    matches = list(pattern.finditer(content))
    queries: List[NamedQuery] = []

    for idx, m in enumerate(matches):
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(content)
        sql_body = content[start:end].strip()
        if sql_body:
            queries.append(
                NamedQuery(
                    query_id=m.group(1).strip(),
                    title=m.group(2).strip(),
                    sql=sql_body,
                )
            )
    return queries


def execute_sql_query(sql: str, db_path: Path = DB_PATH) -> pd.DataFrame:
    """Execute a read-only SQL query against the SQLite database."""
    conn = sqlite3.connect(str(db_path))
    try:
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


def run_all_business_queries(
    db_path: Path = DB_PATH,
    sql_path: Path = BUSINESS_QUERIES_SQL_PATH,
    export_csv_dir: Optional[Path] = None,
) -> Dict[str, Dict[str, object]]:
    """Run every named business query and return titles, SQL, and DataFrame results."""
    queries = parse_named_queries(sql_path)
    results: Dict[str, Dict[str, object]] = {}

    if export_csv_dir:
        export_csv_dir.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        for nq in queries:
            df = pd.read_sql_query(nq.sql, conn)
            results[nq.query_id] = {
                "title": nq.title,
                "sql": nq.sql,
                "data": df,
            }
            if export_csv_dir:
                df.to_csv(export_csv_dir / f"{nq.query_id}.csv", index=False)
    finally:
        conn.close()

    return results


def export_sql_summary_report(
    results: Mapping[str, Mapping[str, object]],
    reports_dir: Path = REPORTS_DIR,
) -> Path:
    """Save a Markdown summary of all executed SQL query outputs."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    out_path = reports_dir / "sql_query_results_summary.md"
    lines: List[str] = [
        "# SQL Business Query Execution Report",
        "",
        f"Total queries executed: **{len(results)}**",
        "",
    ]
    for qid, payload in results.items():
        df: pd.DataFrame = payload["data"]  # type: ignore[assignment]
        lines.append(f"## `{qid}` — {payload['title']}")
        lines.append(f"- Returned rows: **{len(df):,}**, columns: `{list(df.columns)}`")
        if not df.empty:
            preview = df.head(5)
            cols = list(preview.columns)
            lines.append("")
            lines.append("| " + " | ".join(cols) + " |")
            lines.append("| " + " | ".join(["---"] * len(cols)) + " |")
            for _, row in preview.iterrows():
                vals = [str(row[c]) for c in cols]
                lines.append("| " + " | ".join(vals) + " |")
        lines.append("")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path
