import sqlite3
import random
from datetime import datetime, timedelta

def force_inject():
    conn = sqlite3.connect('faces.db')
    c = conn.cursor()
    student_id = "S87305"
    
    # 1. give date of birth
    c.execute("UPDATE students SET date_of_birth='2008-05-15' WHERE student_id=?", (student_id,))

    # 2. clear old attendance and homework just for S87305
    c.execute("DELETE FROM student_attendance WHERE student_id=?", (student_id,))
    c.execute("DELETE FROM student_homework WHERE student_id=?", (student_id,))

    # 3. add new attendance
    subjects = ['Mathematics', 'English', 'Science']
    statuses = ['Present', 'Absent', 'Present']
    for i in range(15):
        date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
        for subject in subjects:
            status = random.choice(statuses)
            c.execute('''INSERT INTO student_attendance
                         (student_id, attendance_date, subject, attendance_status)
                         VALUES (?, ?, ?, ?)''', 
                      (student_id, date, subject, status))
                      
    # 4. add new homework
    hw_statuses = ['Completed', 'Pending']
    grades = ['A', 'B']
    for i in range(5):
        due_date = (datetime.now() - timedelta(days=i*2)).strftime('%Y-%m-%d')
        subject = random.choice(subjects)
        status = random.choice(hw_statuses)
        grade = random.choice(grades) if status == 'Completed' else None
        c.execute('''INSERT INTO student_homework
                     (student_id, subject, assignment_name, due_date, status, grade_feedback)
                     VALUES (?, ?, ?, ?, ?, ?)''', 
                  (student_id, subject, f"{subject} Assignment {i+1}", due_date, status, grade))

    conn.commit()
    conn.close()
    print("Data brutally injected for S87305")

if __name__ == '__main__':
    force_inject()
