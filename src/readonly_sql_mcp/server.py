"""MCP server exposing a company ERP database to Claude -- read-only, allow-listed, audited.

Run:   RO_SQL_URL=sqlite:///examples/demo_erp.sqlite python -m readonly_sql_mcp.server
Tools: list_tables, describe_table, run_query, sample_rows
"""
from __future__ import annotations

import os

from mcp.server.mcpserver import MCPServer

from .db import from_env
from .guard import QueryRejected, check

MAX_ROWS = int(os.environ.get("RO_SQL_MAX_ROWS", "500"))
ALLOW = {t.strip().lower() for t in os.environ.get("RO_SQL_ALLOW", "").split(",") if t.strip()} or None

db = from_env()
server = MCPServer(
    name="readonly-erp-sql",
    instructions=(
        "Read-only access to the ERP database. Always call list_tables and describe_table before "
        "writing SQL. Only single SELECT statements run; results are capped at %d rows. "
        "Aggregate in SQL (GROUP BY) instead of pulling raw rows." % MAX_ROWS),
)


def _allowed(tables: list[str]) -> list[str]:
    return [t for t in tables if ALLOW is None or t.lower() in ALLOW]


@server.tool(description="List the tables and views Claude is allowed to query.")
def list_tables() -> list[str]:
    return _allowed(db.tables())


@server.tool(description="Column names and types for one table. Use before writing SQL.")
def describe_table(table: str) -> list[dict]:
    if table.lower() not in {t.lower() for t in list_tables()}:
        raise ValueError(f"Unknown or not allowed table: {table}")
    return db.columns(table)


@server.tool(description="Run ONE read-only SELECT. Writes, batches, system procedures and "
                         "non-allow-listed tables are rejected with a reason. Max %d rows." % MAX_ROWS)
def run_query(sql: str) -> dict:
    try:
        checked = check(sql, dialect=db.dialect, max_rows=MAX_ROWS, allowed_tables=ALLOW)
    except QueryRejected as e:
        return {"rejected": True, "reason": str(e)}
    out = db.query(checked.sql)
    out["executed_sql"] = checked.sql
    out["truncated"] = out["row_count"] >= MAX_ROWS
    return out


@server.tool(description="First n rows of a table (n <= 20) to see what the data looks like.")
def sample_rows(table: str, n: int = 5) -> dict:
    describe_table(table)
    return run_query(f'SELECT * FROM "{table}" LIMIT {max(1, min(n, 20))}' if db.dialect == "sqlite"
                     else f"SELECT TOP {max(1, min(n, 20))} * FROM [{table}]")


def main():
    server.run(os.environ.get("RO_SQL_TRANSPORT", "stdio"))


if __name__ == "__main__":
    main()
