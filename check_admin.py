import sqlite3
import os

db_path = os.path.abspath('faces.db')
conn = sqlite3.connect(db_path)
c = conn.cursor()

print("Testing admin dashboard queries:\n")

# Query 1: Employee count
c.execute("SELECT COUNT(*) FROM employees WHERE status='active'")
print(f"1. Employee count: {c.fetchone()[0]}")

# Query 2: Access logs success count
c.execute("SELECT COUNT(*) FROM access_logs WHERE success=1")
print(f"2. Success access count: {c.fetchone()[0]}")

# Query 3: Access logs failed count
c.execute("SELECT COUNT(*) FROM access_logs WHERE success=0")
print(f"3. Failed access count: {c.fetchone()[0]}")

# Query 4: Today access
try:
    c.execute("SELECT COUNT(*) FROM access_logs WHERE timestamp >= date('now')")
    print(f"4. Today access: {c.fetchone()[0]}")
except Exception as e:
    print(f"4. Today access ERROR: {e}")

# Query 5: Recent employees
print("5. Recent employees:")
c.execute("SELECT id, name, created_at FROM employees WHERE status='active' ORDER BY created_at DESC LIMIT 10")
print(f"   {c.fetchall()}")

# Query 6: Recent access logs with JOIN
print("6. Recent access logs with JOIN:")
try:
    c.execute("""SELECT a.employee_id, e.name, a.timestamp, a.success, a.confidence 
                FROM access_logs a 
                LEFT JOIN employees e ON a.employee_id = e.id 
                ORDER BY a.timestamp DESC LIMIT 20""")
    print(f"   {c.fetchall()}")
except Exception as e:
    print(f"   ERROR: {e}")

conn.close()

