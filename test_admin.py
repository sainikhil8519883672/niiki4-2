import sys
sys.path.insert(0, '.')

from app import app, get_db_connection

with app.test_client() as client:
    response = client.get('/admin')
    print(f'Status: {response.status_code}')
    if response.status_code == 500:
        print(f'Data: {response.data[:500]}')

