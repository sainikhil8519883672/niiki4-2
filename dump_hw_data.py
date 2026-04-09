import sqlite3

def check():
    with open('hw_debug.txt', 'w', encoding='utf-8') as f:
        try:
            conn = sqlite3.connect('faces.db')
            c = conn.cursor()
            
            c.execute("SELECT name FROM sqlite_master WHERE type='table'")
            f.write("Tables:\n")
            f.write(str(c.fetchall()) + "\n\n")

            c.execute('SELECT COUNT(*) FROM student_homework')
            f.write('Total Homework Records: ' + str(c.fetchone()[0]) + '\n')
            
            c.execute('SELECT * FROM student_homework LIMIT 5')
            f.write('Sample Homework Records:\n')
            for row in c.fetchall():
                f.write(str(row) + '\n')
                
            c.execute('PRAGMA table_info(student_homework)')
            f.write('\nschema:\n')    
            for row in c.fetchall():
                f.write(str(row) + '\n')

            f.write('\nStudents:\n')
            c.execute('SELECT student_id FROM students LIMIT 5')
            f.write(str(c.fetchall()) + '\n')
            
            conn.close()
            f.write("Done checking.\n")
        except Exception as e:
            f.write(str(e))

if __name__ == '__main__':
    check()
