import sys, pathlib, pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from readonly_sql_mcp.guard import check, QueryRejected

OK = ["SELECT name FROM customer", "WITH t AS (SELECT * FROM invoice) SELECT customer_id, SUM(amount) FROM t GROUP BY customer_id",
      "SELECT a FROM x UNION SELECT a FROM y"]
BAD = ["DELETE FROM customer", "UPDATE invoice SET paid=amount", "DROP TABLE stock", "SELECT 1; DROP TABLE stock",
       "INSERT INTO customer VALUES (1)", "SELECT * INTO backup FROM customer", "EXEC xp_cmdshell 'dir'",
       "SELECT * FROM OPENROWSET('SQLNCLI','x','select 1')", "TRUNCATE TABLE stock", "GRANT SELECT ON x TO y", ""]

@pytest.mark.parametrize("sql", OK)
def test_allows_reads(sql):
    assert check(sql, dialect="tsql", max_rows=100).sql

@pytest.mark.parametrize("sql", BAD)
def test_blocks_writes(sql):
    with pytest.raises(QueryRejected):
        check(sql, dialect="tsql")

def test_row_cap_applied():
    assert "TOP 50" in check("SELECT * FROM customer", dialect="tsql", max_rows=50).sql
    assert "LIMIT 50" in check("SELECT * FROM customer LIMIT 1000", dialect="sqlite", max_rows=50).sql

def test_allow_list():
    with pytest.raises(QueryRejected):
        check("SELECT * FROM payroll", dialect="tsql", allowed_tables={"customer"})
