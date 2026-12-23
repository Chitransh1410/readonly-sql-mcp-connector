"""Creates a small synthetic ERP database (customers, sales orders, invoices, stock)."""
import random, sqlite3, datetime as dt
from pathlib import Path
p = Path(__file__).with_name("demo_erp.sqlite"); p.unlink(missing_ok=True)
r = random.Random(42); con = sqlite3.connect(p)
con.executescript("""
CREATE TABLE customer(customer_id TEXT PRIMARY KEY, name TEXT, segment TEXT, credit_limit REAL);
CREATE TABLE part(part_id TEXT PRIMARY KEY, description TEXT, product_line TEXT, unit_price REAL);
CREATE TABLE customer_order(order_id TEXT PRIMARY KEY, customer_id TEXT, order_date TEXT, desired_ship_date TEXT, status TEXT);
CREATE TABLE order_line(order_id TEXT, line_no INT, part_id TEXT, qty REAL, unit_price REAL);
CREATE TABLE invoice(invoice_id TEXT PRIMARY KEY, customer_id TEXT, invoice_date TEXT, amount REAL, paid REAL);
CREATE TABLE stock(part_id TEXT, warehouse TEXT, on_hand REAL);
""")
segs = ["OEM","Distribution","Projects","Retail"]
custs = [(f"C{1000+i}", f"Demo Customer {i:03d}", r.choice(segs), r.choice([50e3,100e3,250e3,500e3])) for i in range(60)]
parts = [(f"P{2000+i}", f"Demo part {i:03d}", r.choice(["Housings","Brackets","Panels","Kits"]), round(r.uniform(0.05,80),2)) for i in range(120)]
con.executemany("INSERT INTO customer VALUES (?,?,?,?)", custs); con.executemany("INSERT INTO part VALUES (?,?,?,?)", parts)
d0 = dt.date(2026,6,1)
for i in range(800):
    c = r.choice(custs)[0]; od = d0 + dt.timedelta(r.randint(0,200)); oid=f"SO{50000+i}"
    con.execute("INSERT INTO customer_order VALUES (?,?,?,?,?)",(oid,c,od.isoformat(),(od+dt.timedelta(r.randint(5,40))).isoformat(),r.choice(["Released","Closed","Closed","On hold"])))
    tot=0
    for ln in range(1,r.randint(2,5)):
        p_=r.choice(parts); q=r.randint(10,2000); con.execute("INSERT INTO order_line VALUES (?,?,?,?,?)",(oid,ln,p_[0],q,p_[3])); tot+=q*p_[3]
    if r.random()<0.7: con.execute("INSERT INTO invoice VALUES (?,?,?,?,?)",(f"IN{70000+i}",c,(od+dt.timedelta(10)).isoformat(),round(tot,2),round(tot*r.choice([0,0.5,1,1]),2)))
for p_ in parts: con.execute("INSERT INTO stock VALUES (?,?,?)",(p_[0],"MAIN",r.randint(0,5000)))
con.commit(); print("demo db:", p)
