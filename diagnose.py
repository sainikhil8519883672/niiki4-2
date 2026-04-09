import sqlite3

def test():
    conn = sqlite3.connect('faces.db')
    c = conn.cursor()
    c.execute("SELECT student_id, full_name, date_of_birth FROM students WHERE full_name LIKE '%Navya%' OR student_id='S87305'")
    print("Student:", c.fetchall())

    c.execute("SELECT student_id FROM student_attendance LIMIT 5")
    print("Att IDs:", c.fetchall())

    c.execute("SELECT COUNT(*) FROM student_attendance WHERE student_id='S87305'")
    print("Navya Att Count:", c.fetchone()[0])
    
    c.execute("SELECT student_id FROM student_homework LIMIT 5")
    print("HW IDs:", c.fetchall())

    c.execute("SELECT COUNT(*) FROM student_homework WHERE student_id='S87305'")
    print("Navya HW Count:", c.fetchone()[0])
    
    conn.close()

if __name__ == '__main__':
    test()
