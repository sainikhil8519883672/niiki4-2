import sqlite3
import os
from datetime import datetime

# Simulate the admin_dashboard function logic
db_path = os.path.abspath('faces.db')
conn = sqlite3.connect(db_path)
c = conn.cursor()

print("Running admin dashboard queries manually:\n")

try:
    # Get statistics
    c.execute("SELECT COUNT(*) FROM employees WHERE status='active'")
    total_employees = c.fetchone()[0]
    print(f"Total employees: {total_employees}")
    
    c.execute("SELECT COUNT(*) FROM access_logs WHERE success=1")
    total_access = c.fetchone()[0]
    print(f"Total access: {total_access}")
    
    c.execute("SELECT COUNT(*) FROM access_logs WHERE success=0")
    total_failed = c.fetchone()[0]
    print(f"Total failed: {total_failed}")
    
    c.execute("SELECT COUNT(*) FROM access_logs WHERE timestamp >= date('now')")
    today_access = c.fetchone()[0]
    print(f"Today access: {today_access}")
    
    c.execute("SELECT id, name, created_at FROM employees WHERE status='active' ORDER BY created_at DESC LIMIT 10")
    recent_employees = c.fetchall()
    print(f"Recent employees: {recent_employees}")
    
    c.execute("""SELECT a.employee_id, e.name, a.timestamp, a.success, a.confidence 
                FROM access_logs a 
                LEFT JOIN employees e ON a.employee_id = e.id 
                ORDER BY a.timestamp DESC LIMIT 20""")
    recent_access = c.fetchall()
    print(f"Recent access: {recent_access}")
    
    print("\nAll queries succeeded!")
    
except Exception as e:
    print(f"\nERROR: {e}")
    import traceback
    traceback.print_exc()

conn.close()

