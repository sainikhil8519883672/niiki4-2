import sqlite3
import os
from datetime import datetime

db_path = os.path.abspath('faces.db')
conn = sqlite3.connect(db_path)
c = conn.cursor()

# Update employees with empty created_at
c.execute("UPDATE employees SET created_at = ? WHERE created_at IS NULL OR created_at = ''", 
          (datetime.now().strftime('%Y-%m-%d %H:%M:%S'),))
conn.commit()

# Verify
c.execute("SELECT id, name, created_at FROM employees")
print("Updated employees:")
for row in c.fetchall():
    print(f"  id={row[0]}, name={row[1]}, created_at={row[2]}")

conn.close()

