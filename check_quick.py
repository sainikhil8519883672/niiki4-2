import sqlite3
import sys
import time

def check():
    print("Starting check...", flush=True)
    try:
        conn = sqlite3.connect('faces.db', timeout=5)
        print("Connected to faces.db", flush=True)
        c = conn.cursor()
        
        c.execute('SELECT COUNT(*) FROM student_homework')
        print(f"Total homework records: {c.fetchone()[0]}", flush=True)
        
        c.execute('SELECT student_id, subject, assignment_name FROM student_homework LIMIT 5')
        print("Records:", flush=True)
        for row in c.fetchall():
            print(row, flush=True)
            
        conn.close()
        print("Done.", flush=True)
    except Exception as e:
        print(f"Error: {e}", flush=True)

if __name__ == '__main__':
    check()
