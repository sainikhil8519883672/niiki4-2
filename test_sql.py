import sqlite3
import datetime

conn = sqlite3.connect('faces.db')
c = conn.cursor()

today = datetime.datetime.now().strftime('%Y-%m-%d')
success_filter = '1'

query_conditions = []
query_params = []

query_conditions.append("date(a.timestamp) = ?")
query_params.append(today)
query_conditions.append("a.success = ?")
query_params.append(int(success_filter))

where_clause = "WHERE " + " AND ".join(query_conditions)

count_query = f"SELECT COUNT(*) FROM access_logs a {where_clause}"
print("Count query:", count_query, query_params)
c.execute(count_query, query_params)
print("Count result:", c.fetchone()[0])

logs_query = f"""SELECT a.employee_id, e.name, a.timestamp, a.success, a.confidence, a.method
            FROM access_logs a 
            LEFT JOIN employees e ON a.employee_id = e.id 
            {where_clause}
            ORDER BY a.timestamp DESC LIMIT ? OFFSET ?"""

limit = 50
offset = 0
query_params_copy = query_params.copy()
query_params_copy.extend([limit, offset])

print("Logs query:", logs_query, query_params_copy)
c.execute(logs_query, query_params_copy)
print("Logs result:", c.fetchall())

conn.close()
