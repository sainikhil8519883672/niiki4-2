import sqlite3
import os

db_path = os.path.abspath('faces.db')
conn = sqlite3.connect(db_path)
c = conn.cursor()

# Check current columns
c.execute('PRAGMA table_info(employees)')
columns = [row[1] for row in c.fetchall()]
print(f"Current columns: {columns}")

# Add missing columns
missing_columns = {
    'email': 'TEXT DEFAULT ""',
    'phone': 'TEXT DEFAULT ""',
    'department': 'TEXT DEFAULT ""',
    'created_at': 'TEXT DEFAULT ""'
}

for col_name, col_type in missing_columns.items():
    if col_name not in columns:
        print(f"Adding column: {col_name}")
        c.execute(f"ALTER TABLE employees ADD COLUMN {col_name} {col_type}")
    else:
        print(f"Column {col_name} already exists")

conn.commit()

# Verify
c.execute('PRAGMA table_info(employees)')
print('\nUpdated columns:')
for row in c.fetchall():
    print(f"  {row[1]} - {row[2]}")

conn.close()
print("\nDatabase fix complete!")

