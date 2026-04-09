import sqlite3

def check_db():
    conn = sqlite3.connect('faces.db')
    c = conn.cursor()
    print("--- student_homework ---")
    c.execute("SELECT * FROM student_homework LIMIT 5")
    print(c.fetchall())
    print("\n--- all table schema ---")
    c.execute("PRAGMA table_info(student_homework)")
    print(c.fetchall())
    
    # check if joining has issues
    print("\n--- sample student ID vs homework student ID ---")
    c.execute("SELECT student_id FROM students LIMIT 5")
    print("Students:", c.fetchall())
    
    c.execute("SELECT student_id FROM student_homework LIMIT 5")
    print("Homework:", c.fetchall())

if __name__ == '__main__':
    check_db()
