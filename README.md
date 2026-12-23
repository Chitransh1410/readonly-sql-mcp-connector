# Read-only SQL MCP connector — let Claude query the ERP database, safely

> An MCP server that gives Claude read-only, allow-listed, row-capped and audited access to a company's ERP SQL database, so people can ask business questions in plain English.

![Real tool calls against the demo database: reads work, writes and batches are rejected with a reason](docs/images/tool-calls.png)

## The business problem

The ERP (on SQL Server, on the company's own server) held the answers to most business questions. Getting them meant a report request to IT or an export to Excel. We wanted Claude to answer questions directly from the database, but giving an AI a database connection is only acceptable if it *provably cannot change anything* and every query is logged.

## Who uses it

- **Business users** asking questions in Claude
- **IT / server admin**: deploys it, owns the read-only login and the allow-list

## Use case: how it works day to day

1. IT creates a SQL login with SELECT on specific tables only (`examples/create_readonly_login.sql`) and registers the server in Claude.
2. A user asks: *"Which customer segments carry the most overdue invoices?"*
3. Claude calls `list_tables` and `describe_table`, writes SQL, and calls `run_query`.
4. The guard parses the SQL. It must be a single SELECT, with no DML/DDL/EXEC, no blocked functions, and allow-listed tables only. A row cap is applied, and the query runs on a read-only handle with a timeout.
5. The result goes back to Claude with the SQL that was actually executed, and the query is appended to the audit log.

## What I built

Five layers of defence:
1. **Database login** with SELECT on allow-listed objects only (DENY on everything else)
2. **SQL parsing** (sqlglot): exactly one statement and only SELECT/CTE/UNION. INSERT/UPDATE/DELETE/MERGE/DDL/EXEC/INTO/GRANT and dangerous functions (`xp_cmdshell`, `OPENROWSET`, ...) are blocked
3. **Table allow-list** enforced at parse time
4. **Row cap and timeout**: TOP/LIMIT is forced on the outer query
5. **JSONL audit log** of who ran what, how many rows came back, and how long it took

Tools: `list_tables`, `describe_table`, `run_query`, `sample_rows`. Rejections come back as plain-English reasons, so the model can correct itself.

## Architecture

![Architecture](docs/images/architecture.png)

## How I delivered it (FDE approach)

- Wrote the security model up front so IT could approve it. The guard is defence in depth, *not* a substitute for the read-only login.
- Shipped as a small, reviewable codebase (~200 lines) with tests that try to break it
- Deployment and network access stay with the company's server admin, and the connector runs on the in-house server

## Outcome

- A path to plain-English questions over live ERP data without opening write access or exporting data

## Tech stack

Python · MCP SDK (2.x) · sqlglot · SQLite (demo) / SQL Server via pyodbc · pytest

## Run it

```bash
pip install -e ".[dev]"
python examples/make_demo_db.py
pytest -q
RO_SQL_URL=sqlite:///examples/demo_erp.sqlite python -m readonly_sql_mcp.server   # stdio MCP server
```
Claude Desktop config: see `examples/claude_desktop_config.json`.

## About the data

Built for a mid-size manufacturer in the GCC. The sample workbooks and demo database in this repo are synthetic. No company data is included.

## Author

**Chitransh Meena** — Data Analyst working as a forward-deployed builder inside a manufacturing business: sitting with the people who run sales, the plant, procurement and finance, then shipping the tool that fixes their problem.

[GitHub](https://github.com/Chitransh1410) · [LinkedIn](https://www.linkedin.com/in/chitransh141) · [Portfolio](https://chitransh1410.github.io)
