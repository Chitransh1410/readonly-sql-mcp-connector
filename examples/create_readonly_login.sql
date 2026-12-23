-- Layer 1 of defence: the database login itself can only read the allow-listed objects.
CREATE LOGIN claude_ro WITH PASSWORD = '<strong-password>', CHECK_POLICY = ON;
CREATE USER claude_ro FOR LOGIN claude_ro;
-- grant SELECT on the specific tables/views only (no db_datareader on everything)
GRANT SELECT ON dbo.CUSTOMER        TO claude_ro;
GRANT SELECT ON dbo.SALES_ORDER     TO claude_ro;
GRANT SELECT ON dbo.SALES_ORDER_LINE TO claude_ro;
GRANT SELECT ON dbo.AR_INVOICE       TO claude_ro;
GRANT SELECT ON dbo.ITEM            TO claude_ro;
DENY  EXECUTE TO claude_ro;
DENY  INSERT, UPDATE, DELETE, ALTER TO claude_ro;
