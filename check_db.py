import sqlite3
import os

db_path = os.path.abspath('faces.db')
conn = sqlite3.connect(db_path)
c = conn.cursor()
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = c.fetchall()
print('Tables:', tables)

# Check if tables have data
for table_name in [t[0] for t in tables]:
    c.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = c.fetchone()[0]
    print(f"{table_name}: {count} rows")

conn.close()