import sqlite3

conn = sqlite3.connect('faces.db')
c = conn.cursor()

# Get all unique statuses
c.execute("SELECT status, COUNT(*) FROM student_homework GROUP BY status")
statuses = c.fetchall()
print("All statuses in DB:", statuses)

# Total with 'Completed' or '✓'
c.execute("SELECT COUNT(*) FROM student_homework WHERE LOWER(status) LIKE '%completed%' OR status LIKE '%✓%'")
completed_count = c.fetchone()[0]
print("Completed count (Python string match):", completed_count)

# Total overall
c.execute("SELECT COUNT(*) FROM student_homework")
total_count = c.fetchone()[0]
print("Total count:", total_count)

# Percentage check
if total_count > 0:
    print(f"Percentage: {(completed_count / total_count) * 100}%")

conn.close()
