"""Thin database layer: SQLite for the demo, SQL Server (ODBC) for production."""
from __future__ import annotations

import json
import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path


class Database:
    def __init__(self, url: str, timeout_s: int = 15, audit_log: str | None = None):
        self.url, self.timeout_s = url, timeout_s
        self.audit_log = Path(audit_log) if audit_log else None
        self.dialect = "sqlite" if url.startswith("sqlite:///") else "tsql"

    @contextmanager
    def connect(self):
        if self.dialect == "sqlite":
            path = self.url.removeprefix("sqlite:///")
            con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=self.timeout_s)  # read-only handle
        else:
            import pyodbc  # optional dependency for production
            con = pyodbc.connect(self.url.removeprefix("mssql+odbc://"), timeout=self.timeout_s, readonly=True)
            con.timeout = self.timeout_s
        try:
            yield con
        finally:
            con.close()

    def query(self, sql: str, who: str = "claude") -> dict:
        t0 = time.time()
        with self.connect() as con:
            cur = con.cursor()
            cur.execute(sql)
            cols = [d[0] for d in cur.description or []]
            rows = [list(r) for r in cur.fetchall()]
        ms = int((time.time() - t0) * 1000)
        self._audit({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "who": who, "sql": sql, "rows": len(rows), "ms": ms})
        return {"columns": cols, "rows": rows, "row_count": len(rows), "elapsed_ms": ms}

    def tables(self) -> list[str]:
        sql = ("SELECT name FROM sqlite_master WHERE type IN ('table','view') ORDER BY name" if self.dialect == "sqlite"
               else "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES ORDER BY TABLE_NAME")
        return [r[0] for r in self.query(sql, who="system")["rows"]]

    def columns(self, table: str) -> list[dict]:
        if self.dialect == "sqlite":
            with self.connect() as con:
                info = con.execute(f"PRAGMA table_info('{table.replace(chr(39), '')}')").fetchall()
            return [{"name": r[1], "type": r[2], "nullable": not r[3]} for r in info]
        res = self.query("SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE FROM INFORMATION_SCHEMA.COLUMNS "
                         f"WHERE TABLE_NAME = '{table.replace(chr(39), '')}' ORDER BY ORDINAL_POSITION", who="system")
        return [{"name": r[0], "type": r[1], "nullable": r[2] == "YES"} for r in res["rows"]]

    def _audit(self, entry: dict):
        if self.audit_log:
            self.audit_log.parent.mkdir(parents=True, exist_ok=True)
            with self.audit_log.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry, default=str) + "\n")


def from_env() -> Database:
    return Database(os.environ.get("RO_SQL_URL", "sqlite:///examples/demo_erp.sqlite"),
                    timeout_s=int(os.environ.get("RO_SQL_TIMEOUT", "15")),
                    audit_log=os.environ.get("RO_SQL_AUDIT", "logs/audit.jsonl"))
