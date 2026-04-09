import sqlite3
import os

ids_to_del = ['81066', '88852']
db_path = os.path.abspath('faces.db')
conn = sqlite3.connect(db_path)
c = conn.cursor()

for emp_id in ids_to_del:
    print(f'Attempting to delete {emp_id}...')
    # Delete from employees table
    c.execute('DELETE FROM employees WHERE id=?', (emp_id,))
    
    # Also delete any access logs or attendance
    c.execute('DELETE FROM access_logs WHERE employee_id=?', (emp_id,))
    c.execute('DELETE FROM attendance WHERE employee_id=?', (emp_id,))
    
    # Delete face model files
    model_path = os.path.join('static', 'uploads', f'{emp_id}_model.yml')
    if os.path.exists(model_path):
        os.remove(model_path)
        print(f'Deleted model file for {emp_id}')

conn.commit()
print(f'Completed. Total database changes: {conn.total_changes}')
conn.close()
