import sqlite3
import os

db_path = os.path.abspath('faces.db')
conn = sqlite3.connect(db_path)
c = conn.cursor()

# Test admin queries
print("Testing admin dashboard queries...")

print("\n1. Count employees with status='active':")
c.execute("SELECT COUNT(*) FROM employees WHERE status='active'")
print(f"   Result: {c.fetchone()[0]}")

print("\n2. Count all access_logs:")
c.execute("SELECT COUNT(*) FROM access_logs")
print(f"   Result: {c.fetchone()[0]}")

print("\n3. Count access_logs with success=1:")
c.execute("SELECT COUNT(*) FROM access_logs WHERE success=1")
print(f"   Result: {c.fetchone()[0]}")

print("\n4. Count access_logs with timestamp >= date('now'):")
c.execute("SELECT COUNT(*) FROM access_logs WHERE timestamp >= date('now')")
print(f"   Result: {c.fetchone()[0]}")

print("\n5. Get recent employees:")
c.execute("SELECT employee_id, name, created_at FROM employees WHERE status='active' ORDER BY created_at DESC LIMIT 10")
print(f"   Result: {c.fetchall()}")

print("\n6. Get recent access with LEFT JOIN:")
c.execute("""SELECT a.employee_id, e.name, a.timestamp, a.success, a.confidence 
            FROM access_logs a 
            LEFT JOIN employees e ON a.employee_id = e.id 
            ORDER BY a.timestamp DESC LIMIT 20""")
print(f"   Result: {c.fetchall()}")

conn.close()

