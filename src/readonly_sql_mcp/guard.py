"""SQL guard: proves a query is a single read-only SELECT before it reaches the database.

Defence in depth -- this is layer 2. Layer 1 is a database login that only has
SELECT rights on an allow-listed schema; layer 3 is the row cap + timeout in db.py.
"""
from __future__ import annotations

from dataclasses import dataclass

import sqlglot
from sqlglot import exp

BLOCKED_NODES = (
    exp.Insert, exp.Update, exp.Delete, exp.Merge, exp.Create, exp.Drop, exp.Alter,
    exp.Command, exp.Into, exp.Grant, exp.TruncateTable, exp.Set, exp.Use, exp.Transaction,
    exp.Commit, exp.Rollback, exp.Copy, exp.LoadData,
)
BLOCKED_FUNCS = {"xp_cmdshell", "openrowset", "opendatasource", "openquery", "sp_executesql",
                 "pg_read_file", "load_file", "readfile", "writefile", "pg_sleep", "sleep", "waitfor"}


class QueryRejected(ValueError):
    """Raised with a plain-English reason the model can act on."""


@dataclass
class Checked:
    sql: str          # the SQL that will actually run (row cap applied)
    tables: list[str]


def check(sql: str, dialect: str = "tsql", max_rows: int = 500,
          allowed_tables: set[str] | None = None) -> Checked:
    if not sql or not sql.strip():
        raise QueryRejected("Empty query.")
    try:
        stmts = [s for s in sqlglot.parse(sql, read=dialect) if s is not None]
    except sqlglot.errors.ParseError as e:
        raise QueryRejected(f"Could not parse the SQL: {e.errors[0]['description'] if e.errors else e}") from None
    if len(stmts) != 1:
        raise QueryRejected("Send exactly one statement (no ';'-separated batches).")
    tree = stmts[0]
    if not isinstance(tree, (exp.Select, exp.Union, exp.Intersect, exp.Except)) and not (
            isinstance(tree, exp.With) or tree.find(exp.Select) is tree):
        raise QueryRejected(f"Only SELECT queries are allowed (got {tree.key.upper()}).")
    for node in tree.walk():
        if isinstance(node, BLOCKED_NODES):
            raise QueryRejected(f"{node.key.upper()} is not allowed: this connector is read-only.")
        if isinstance(node, (exp.Anonymous, exp.Func)):
            name = (node.name if isinstance(node, exp.Anonymous) else node.sql_name()).lower()
            if name in BLOCKED_FUNCS:
                raise QueryRejected(f"Function {name} is blocked.")
    tables = sorted({t.name.lower() for t in tree.find_all(exp.Table) if t.name})
    if allowed_tables is not None:
        bad = [t for t in tables if t not in allowed_tables]
        if bad:
            raise QueryRejected(f"Table(s) not on the allow-list: {', '.join(bad)}. Call list_tables first.")
    capped = _apply_row_cap(tree, max_rows)
    return Checked(sql=capped.sql(dialect=dialect), tables=tables)


def _apply_row_cap(tree: exp.Expression, max_rows: int) -> exp.Expression:
    """Force a LIMIT/TOP no larger than max_rows on the outermost query."""
    tree = tree.copy()
    if isinstance(tree, exp.Select):
        lim = tree.args.get("limit")
        cur = None
        if lim is not None and isinstance(lim.expression, exp.Literal) and lim.expression.is_int:
            cur = int(lim.expression.this)
        if cur is None or cur > max_rows:
            tree = tree.limit(max_rows)
        return tree
    return exp.select("*").from_(tree.subquery("q")).limit(max_rows)
