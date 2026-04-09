import sqlite3
import os

def run():
    print(f"Current Dir: {os.getcwd()}")
    try:
        conn = sqlite3.connect('faces.db')
        c = conn.cursor()
        
        c.execute('SELECT student_id, full_name FROM students LIMIT 2')
        print('Students ID format:', c.fetchall())
        
        c.execute('SELECT student_id, subject FROM student_attendance LIMIT 2')
        print('Attendance ID format:', c.fetchall())
        
        c.execute('SELECT student_id, subject FROM student_homework LIMIT 2')
        print('Homework ID format:', c.fetchall())
        
        # Test exact match
        c.execute('SELECT s.student_id, a.student_id FROM students s JOIN student_attendance a ON s.student_id = a.student_id LIMIT 2')
        print('Match test:', c.fetchall())
        
    except Exception as e:
        print("Error:", e)
    finally:
        conn.close()

if __name__ == '__main__':
    run()
