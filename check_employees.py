import sqlite3
import os

db_path = os.path.abspath('faces.db')
conn = sqlite3.connect(db_path)
c = conn.cursor()

# Check full employees table structure
c.execute('PRAGMA table_info(employees)')
print('Employees table columns:')
for row in c.fetchall():
    print(row)

# Check what's in the employees table
print('\nEmployees data:')
c.execute('SELECT * FROM employees')
for row in c.fetchall():
    print(row)

# Check which columns are missing
print('\nChecking required columns:')
required = ['id', 'name', 'model', 'email', 'phone', 'department', 'created_at', 'status']
c.execute('PRAGMA table_info(employees)')
columns = [row[1] for row in c.fetchall()]
for col in required:
    if col in columns:
        print(f"  {col}: OK")
    else:
        print(f"  {col}: MISSING")

conn.close()

