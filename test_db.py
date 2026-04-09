import sqlite3

try:
    conn = sqlite3.connect('faces.db')
    c = conn.cursor()
    c.execute('SELECT timestamp FROM access_logs LIMIT 5')
    rows = c.fetchall()
    print("Timestamps in DB:", rows)
    
    # Check if date(timestamp) works
    c.execute("SELECT timestamp, date(timestamp) FROM access_logs LIMIT 5")
    print("Date conversion:", c.fetchall())
    
    # Check today filter
    import datetime
    today = datetime.datetime.now().strftime('%Y-%m-%d')
    c.execute("SELECT COUNT(*) FROM access_logs WHERE date(timestamp) = ?", (today,))
    print(f"Count for today ({today}):", c.fetchone()[0])
    
    # Check today and success
    c.execute("SELECT COUNT(*) FROM access_logs WHERE date(timestamp) = ? AND success=1", (today,))
    print(f"Count for today successful ({today}):", c.fetchone()[0])
except Exception as e:
    print("Error:", e)
