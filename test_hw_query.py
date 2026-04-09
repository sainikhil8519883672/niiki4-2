import sqlite3

def check_student(student_id):
    conn = sqlite3.connect('faces.db')
    c = conn.cursor()
    
    # Check if student exists in students
    c.execute("SELECT * FROM students WHERE student_id = ?", (student_id,))
    student = c.fetchone()
    print(f"Student {student_id} exists:", bool(student))
    
    # Check homework
    c.execute('''SELECT subject, assignment_name, due_date, status, grade_feedback
                 FROM student_homework
                 WHERE student_id = ?
                 ORDER BY due_date DESC
                 LIMIT 10''', (student_id,))
    hw = c.fetchall()
    print(f"Homework for {student_id}:", hw)
    print("HW Count:", len(hw))
    
    # Just grab any student from students table and check their homework
    c.execute("SELECT student_id FROM students LIMIT 5")
    samples = c.fetchall()
    for (sid,) in samples:
        c.execute("SELECT COUNT(*) FROM student_homework WHERE student_id = ?", (sid,))
        hc = c.fetchone()[0]
        print(f"Student {sid} has {hc} homeworks")

    conn.close()

if __name__ == '__main__':
    check_student('S12002')
