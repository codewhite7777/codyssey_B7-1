"""DB에 어떤 테이블과 컬럼이 있는지 출력한다.

실행: python -m scripts.show_tables
"""
from app.db import get_connection

conn = get_connection()
tables = conn.execute(
    "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
).fetchall()
for table in tables:
    name = table["name"]
    count = conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
    print(f"[{name}] rows={count}")
    for col in conn.execute(f"PRAGMA table_info({name})"):
        print(f"  - {col['name']} {col['type']}")
conn.close()
