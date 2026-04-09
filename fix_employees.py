import sqlite3
import os

db_path = os.path.abspath('faces.db')
conn = sqlite3.connect(db_path)
c = conn.cursor()

# Check employees table structure
c.execute('PRAGMA table_info(employees)')
print('Employees table columns:')
for row in c.fetchall():
    print(row)

# Check if status column exists
c.execute("PRAGMA table_info(employees)")
columns = [row[1] for row in c.fetchall()]
print(f"\nCurrent columns: {columns}")

if 'status' not in columns:
    print("\nAdding 'status' column to employees table...")
    c.execute("ALTER TABLE employees ADD COLUMN status TEXT DEFAULT 'active'")
    conn.commit()
    print("Column added successfully!")
else:
    print("\nStatus column already exists.")

# Verify
c.execute('PRAGMA table_info(employees)')
print('\nUpdated employees table columns:')
for row in c.fetchall():
    print(row)

conn.close()

