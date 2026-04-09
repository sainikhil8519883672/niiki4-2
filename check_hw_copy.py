import sqlite3

def check_db():
    conn = sqlite3.connect('faces_copy.db')
    c = conn.cursor()
    print("--- student_homework ---")
    c.execute("SELECT * FROM student_homework LIMIT 5")
    print(c.fetchall())

if __name__ == '__main__':
    check_db()
