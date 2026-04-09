import sqlite3
import random
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO)

def populate_all_students():
    conn = sqlite3.connect('faces.db')
    c = conn.cursor()

    c.execute('SELECT student_id, full_name, date_of_birth FROM students')
    students = c.fetchall()
    
    updated_dob = 0
    added_attendance = 0
    added_homework = 0

    subjects = ['Mathematics', 'English', 'Science', 'Social Studies', 'Hindi']
    att_statuses = ['Present', 'Present', 'Present', 'Present', 'Absent']
    hw_statuses = ['Completed', 'Completed', 'Completed', 'Pending', 'Not Submitted']
    grades = ['A', 'A-', 'B+', 'B', 'B-', 'C+', 'C']

    for student_id, full_name, dob in students:
        # 1. Update DOB if missing
        if not dob or str(dob).strip() in ['-', 'None', '']:
            year = random.randint(2005, 2012)
            month = random.randint(1, 12)
            day = random.randint(1, 28)
            new_dob = f"{year}-{month:02d}-{day:02d}"
            c.execute('UPDATE students SET date_of_birth=? WHERE student_id=?', (new_dob, student_id))
            updated_dob += 1

        # 2. Check and add Attendance if missing
        c.execute('SELECT COUNT(*) FROM student_attendance WHERE student_id=?', (student_id,))
        if c.fetchone()[0] == 0:
            for i in range(15):  # Last 15 days
                date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
                for subject in subjects:
                    status = random.choice(att_statuses)
                    try:
                        c.execute('''INSERT INTO student_attendance
                                    (student_id, attendance_date, subject, attendance_status)
                                    VALUES (?, ?, ?, ?)''', 
                                 (student_id, date, subject, status))
                        added_attendance += 1
                    except sqlite3.IntegrityError:
                        pass
        
        # 3. Check and add Homework if missing
        c.execute('SELECT COUNT(*) FROM student_homework WHERE student_id=?', (student_id,))
        if c.fetchone()[0] == 0:
            for i in range(5):  # Add 5 random assignments
                due_date = (datetime.now() - timedelta(days=i*2)).strftime('%Y-%m-%d')
                subject = random.choice(subjects)
                status = random.choice(hw_statuses)
                grade = random.choice(grades) if status == 'Completed' else None
                feedback = f"Good work on {subject} assignment" if grade else None
                
                try:
                    c.execute('''INSERT INTO student_homework
                                (student_id, subject, assignment_name, due_date, status, grade_feedback)
                                VALUES (?, ?, ?, ?, ?, ?)''', 
                             (student_id, subject, f"{subject} Assignment {i+1}", 
                              due_date, status, feedback))
                    added_homework += 1
                except sqlite3.IntegrityError:
                    pass

    conn.commit()
    conn.close()
    
    logging.info(f"Updated DOB for {updated_dob} students.")
    logging.info(f"Added {added_attendance} attendance records.")
    logging.info(f"Added {added_homework} homework assignments.")

if __name__ == '__main__':
    populate_all_students()
