import re

with open('app.py', 'r', encoding='utf-8') as f:
    text = f.read()

# employees
text = re.sub(
    r"SELECT rowid, id, name, registered_date FROM employees ORDER BY registered_date DESC",
    r"SELECT rowid, id, name, registered_date FROM employees ORDER BY registered_date DESC LIMIT 500",
    text, flags=re.IGNORECASE)

# access logs
text = re.sub(
    r"SELECT employee_id, name, timestamp, success, confidence_score\s+FROM access_logs\s+ORDER BY timestamp DESC",
    r"SELECT employee_id, name, timestamp, success, confidence_score FROM access_logs ORDER BY timestamp DESC LIMIT 500",
    text, flags=re.IGNORECASE)

# students
text = re.sub(
    r"SELECT rowid, student_id, full_name, grade_level, emergency_contact\s+FROM students\s+ORDER BY student_id DESC",
    r"SELECT rowid, student_id, full_name, grade_level, emergency_contact FROM students ORDER BY student_id DESC LIMIT 500",
    text, flags=re.IGNORECASE)

# attendance
text = re.sub(
    r"SELECT a\.rowid, s\.full_name, a\.subject, a\.attendance_date, a\.attendance_status\s+FROM student_attendance a\s+LEFT JOIN students s ON a\.student_id = s\.student_id\s+ORDER BY a\.attendance_date DESC",
    r"SELECT a.rowid, s.full_name, a.subject, a.attendance_date, a.attendance_status FROM student_attendance a LEFT JOIN students s ON a.student_id = s.student_id ORDER BY a.attendance_date DESC LIMIT 500",
    text, flags=re.IGNORECASE)

# homework
text = re.sub(
    r"SELECT h\.rowid, s\.full_name, h\.subject, h\.assigned_date, h\.due_date, h\.status\s+FROM student_homework h\s+LEFT JOIN students s ON h\.student_id = s\.student_id\s+ORDER BY h\.due_date DESC",
    r"SELECT h.rowid, s.full_name, h.subject, h.assigned_date, h.due_date, h.status FROM student_homework h LEFT JOIN students s ON h.student_id = s.student_id ORDER BY h.due_date DESC LIMIT 500",
    text, flags=re.IGNORECASE)

# communication
text = re.sub(
    r"SELECT log_id, sender_name, subject, message, sent_date, status\s+FROM communication_logs\s+ORDER BY sent_date DESC",
    r"SELECT log_id, sender_name, subject, message, sent_date, status FROM communication_logs ORDER BY sent_date DESC LIMIT 500",
    text, flags=re.IGNORECASE)

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(text)

print('Queries modified and saved.')
