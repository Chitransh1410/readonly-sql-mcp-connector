import os, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["RO_SQL_URL"] = f"sqlite:///{ROOT/'examples'/'demo_erp.sqlite'}"
os.environ["RO_SQL_AUDIT"] = str(ROOT / "logs" / "test_audit.jsonl")
from readonly_sql_mcp import server as s

def test_tools_end_to_end():
    assert "customer" in s.list_tables()
    assert any(c["name"] == "credit_limit" for c in s.describe_table("customer"))
    out = s.run_query("SELECT segment, COUNT(*) n FROM customer GROUP BY segment")
    assert out["row_count"] >= 1 and "LIMIT" in out["executed_sql"]
    assert s.run_query("DELETE FROM customer")["rejected"]
