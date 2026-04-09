import sqlite3
import os

db_path = os.path.abspath('faces.db')
conn = sqlite3.connect(db_path)
c = conn.cursor()

# Get all employee data
c.execute("SELECT id, name, created_at, status FROM employees")
print("Employees data:")
for row in c.fetchall():
    print(f"  id={row[0]}, name={row[1]}, created_at={row[2]}, status={row[3]}")

# Test the specific query that's failing
print("\nTesting: SELECT id, name, created_at FROM employees WHERE status='active' ORDER BY created_at DESC LIMIT 10")
try:
    c.execute("SELECT id, name, created_at FROM employees WHERE status='active' ORDER BY created_at DESC LIMIT 10")
    print(f"  Result: {c.fetchall()}")
except Exception as e:
    print(f"  Error: {e}")

# Check if there's any data with created_at
print("\nChecking for NULL created_at:")
c.execute("SELECT COUNT(*) FROM employees WHERE created_at IS NULL OR created_at = ''")
print(f"  NULL or empty created_at count: {c.fetchone()[0]}")

conn.close()

