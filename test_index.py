import os
import sqlite3
from datetime import datetime

# Simulate the index route logic
db_path = os.path.abspath('faces.db')
print(f"Database path: {db_path}")
print(f"Database exists: {os.path.exists(db_path)}")

conn = sqlite3.connect(db_path)
c = conn.cursor()

print("\nExecuting employee count query...")
c.execute("SELECT COUNT(*) FROM employees WHERE status='active'")
total_employees = c.fetchone()[0]
print(f"Total employees: {total_employees}")

print("\nExecuting today access query...")
today = datetime.now().strftime('%Y-%m-%d')
print(f"Today's date: {today}")
c.execute("SELECT COUNT(*) FROM access_logs WHERE success=1 AND date(timestamp) = ?", (today,))
today_access = c.fetchone()[0]
print(f"Today access: {today_access}")

print("\nExecuting today failed query...")
c.execute("SELECT COUNT(*) FROM access_logs WHERE success=0 AND date(timestamp) = ?", (today,))
today_failed = c.fetchone()[0]
print(f"Today failed: {today_failed}")

conn.close()

print("\nAll database queries successful!")

