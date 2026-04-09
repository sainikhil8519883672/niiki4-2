import sys
sys.path.insert(0, '.')

from app import app

# Test using Flask test client
with app.test_client() as client:
    print("Testing /admin route with Flask test client:\n")
    response = client.get('/admin')
    print(f"Status: {response.status_code}")
    if response.status_code != 200:
        print(f"Data: {response.data[:500]}")
    else:
        print("Success!")

