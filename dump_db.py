import sqlite3
import pandas as pd

conn = sqlite3.connect('faces.db')
df = pd.read_sql_query("SELECT * FROM access_logs", conn)
print(f"Total logs: {len(df)}")
print("\nRecent 10 logs:")
print(df.tail(10))

# Check counts
print(f"\nSuccessful logs: {len(df[df['success'] == 1])}")
print(f"Failed logs: {len(df[df['success'] == 0])}")

today_str = pd.Timestamp.today().strftime('%Y-%m-%d')
df['date'] = df['timestamp'].str.slice(0, 10)
today_logs = df[df['date'] == today_str]
print(f"\nLogs for today ({today_str}): {len(today_logs)}")
