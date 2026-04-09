import sqlite3
import random
from datetime import datetime, timedelta

def main():
    conn = sqlite3.connect('faces.db')
    c = conn.cursor()

    c.execute('SELECT student_id, full_name, date_of_birth, grade_level, emergency_contact FROM students')
    students = c.fetchall()
    
    # 1. Update DOB if missing or '-'
    for student in students:
        sid, fn, dob, gl, ec = student
        if not dob or dob == '-' or dob == 'None':
            year = random.randint(2005, 2012)
            month = random.randint(1, 12)
            day = random.randint(1, 28)
            new_dob = f"{year}-{month:02d}-{day:02d}"
            c.execute('UPDATE students SET date_of_birth=? WHERE student_id=?', (new_dob, sid))
    
    # 2. Add sample attendance
    # Let's delete existing attendance to avoid duplicates or just checking if enough exists
    c.execute('SELECT COUNT(*) FROM student_attendance')
    att_count = c.fetchone()[0]
    if att_count < len(students) * 5:
        subjects = ['Mathematics', 'English', 'Science', 'Social Studies', 'Hindi']
        statuses = ['Present', 'Present', 'Present', 'Present', 'Absent']
        
        for i in range(15):  # Last 15 days
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            for student in students:
                sid = student[0]
                for subject in subjects:
                    status = random.choice(statuses)
                    try:
                        c.execute('''INSERT INTO student_attendance
                                    (student_id, attendance_date, subject, attendance_status)
                                    VALUES (?, ?, ?, ?)''', 
                                 (sid, date, subject, status))
                    except sqlite3.IntegrityError:
                        pass
        print(f"Added sample attendance for {len(students)} students.")

    # 3. Add sample homework
    c.execute('SELECT COUNT(*) FROM student_homework')
    hw_count = c.fetchone()[0]
    if hw_count < len(students) * 3:
        subjects = ['Mathematics', 'English', 'Science', 'Social Studies', 'Hindi']
        statuses = ['Completed', 'Completed', 'Completed', 'Pending', 'Not Submitted']
        grades = ['A', 'A-', 'B+', 'B', 'B-', 'C+', 'C']
        
        for i in range(15):  # Last 15 days
            due_date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            
            # For each assignment day, pick a subject
            subject = subjects[i % len(subjects)]
            
            for student in students:
                # only some probability to have homework
                if random.random() < 0.5:
                    sid = student[0]
                    status = random.choice(statuses)
                    grade = random.choice(grades) if status == 'Completed' else None
                    feedback = f"Good work on {subject} assignment" if grade else None
                    
                    try:
                        c.execute('''INSERT INTO student_homework
                                    (student_id, subject, assignment_name, due_date, status, grade_feedback)
                                    VALUES (?, ?, ?, ?, ?, ?)''', 
                                 (sid, subject, f"{subject} Assignment {i+1}", 
                                  due_date, status, feedback))
                    except sqlite3.IntegrityError:
                        pass
        print(f"Added sample homework for students.")

    # Commit changes
    conn.commit()
    conn.close()
    print("Successfully populated student details.")

if __name__ == '__main__':
    main()
