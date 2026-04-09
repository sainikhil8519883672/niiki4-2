import sqlite3

def clean_homework():
    conn = sqlite3.connect('faces.db')
    c = conn.cursor()
    
    # Simple hard replace to make sure there are NO hidden spaces
    c.execute("UPDATE student_homework SET status='Completed' WHERE status LIKE '%Completed%' OR status LIKE '%completed%'")
    conn.commit()
    
    print("Cleaned!")
    
    c.execute("SELECT COUNT(*) FROM student_homework WHERE status='Completed'")
    count = c.fetchone()[0]
    print(f"Total definitely completed: {count}")
    
    conn.close()

if __name__ == '__main__':
    clean_homework()
