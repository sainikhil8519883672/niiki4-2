import sqlite3
from datetime import datetime

def check():
    conn = sqlite3.connect('faces.db')
    c = conn.cursor()
    
    today = datetime.now().strftime('%Y-%m-%d')
    print("Today:", today)
    
    print("\n--- Failed Attempts Query ---")
    c.execute("SELECT COUNT(*) FROM access_logs WHERE success=0 AND date(timestamp) = ?", (today,))
    print(c.fetchone()[0])

    print("\n--- Success Attempts Query ---")
    c.execute("SELECT COUNT(*) FROM access_logs WHERE success=1 AND date(timestamp) = ?", (today,))
    print(c.fetchone()[0])

    print("\n--- Sample Timestamps ---")
    c.execute("SELECT timestamp, success, date(timestamp) FROM access_logs ORDER BY timestamp DESC LIMIT 5")
    for row in c.fetchall():
        print(row)
        
    conn.close()

if __name__ == '__main__':
    check()
