import sqlite3

def check():
    conn = sqlite3.connect('faces.db')
    c = conn.cursor()

    c.execute('SELECT COUNT(DISTINCT student_id) FROM students')
    print('Total Students:', c.fetchone()[0])
    
    c.execute('SELECT COUNT(DISTINCT student_id) FROM student_attendance')
    print('Students with Attendance:', c.fetchone()[0])
    
    c.execute('SELECT COUNT(DISTINCT student_id) FROM student_homework')
    print('Students with Homework:', c.fetchone()[0])
    
    # Let's see some students WITH homework
    c.execute('SELECT student_id FROM student_homework LIMIT 5')
    print('Sample Homework Student IDs:', c.fetchall())

    # Let's see some student IDs from students table
    c.execute('SELECT student_id FROM students LIMIT 5')
    print('Sample Student IDs in students table:', c.fetchall())

    conn.close()

if __name__ == '__main__':
    check()
