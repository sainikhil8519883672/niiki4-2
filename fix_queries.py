import re

with open('app.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Fix admin_employees
text = re.sub(
    r"c\.execute\('SELECT rowid, id, name, registered_date FROM employees\s*ORDER BY registered_date DESC'\)",
    r"c.execute('SELECT rowid, id, name, registered_date FROM employees ORDER BY registered_date DESC LIMIT 500')",
    text
)

# Fix admin_logs
text = re.sub(
    r"c\.execute\('''SELECT employee_id, name, timestamp, success, confidence_score\s*FROM access_logs\s*ORDER BY timestamp DESC'''\)",
    r"c.execute('''SELECT employee_id, name, timestamp, success, confidence_score FROM access_logs ORDER BY timestamp DESC LIMIT 500''')",
    text
)

# Fix admin_students
text = re.sub(
    r"c\.execute\('SELECT rowid, student_id, full_name, grade_level, emergency_contact FROM students ORDER BY student_id DESC'\)",
    r"c.execute('SELECT rowid, student_id, full_name, grade_level, emergency_contact FROM students ORDER BY student_id DESC LIMIT 500')",
    text
)

# Fix view_attendance
text = re.sub(
    r"c\.execute\('''SELECT a\.rowid, s\.full_name, a\.subject, a\.attendance_date, a\.attendance_status\s*FROM student_attendance a\s*LEFT JOIN students s ON a\.student_id = s\.student_id\s*ORDER BY a\.attendance_date DESC'''\)",
    r"c.execute('''SELECT a.rowid, s.full_name, a.subject, a.attendance_date, a.attendance_status FROM student_attendance a LEFT JOIN students s ON a.student_id = s.student_id ORDER BY a.attendance_date DESC LIMIT 500''')",
    text
)

# Fix view_homework
text = re.sub(
    r"c\.execute\('''SELECT h\.rowid, s\.full_name, h\.subject, h\.assigned_date, h\.due_date, h\.status\s*FROM student_homework h\s*LEFT JOIN students s ON h\.student_id = s\.student_id\s*ORDER BY h\.due_date DESC'''\)",
    r"c.execute('''SELECT h.rowid, s.full_name, h.subject, h.assigned_date, h.due_date, h.status FROM student_homework h LEFT JOIN students s ON h.student_id = s.student_id ORDER BY h.due_date DESC LIMIT 500''')",
    text
)

# Fix admin_communication
text = re.sub(
    r"c\.execute\('SELECT log_id, sender_name, subject, message, sent_date, status FROM communication_logs ORDER BY sent_date DESC'\)",
    r"c.execute('SELECT log_id, sender_name, subject, message, sent_date, status FROM communication_logs ORDER BY sent_date DESC LIMIT 500')",
    text
)

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("Replacement script executed.")
