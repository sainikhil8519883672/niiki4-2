import sys
sys.path.insert(0, '.')

from app import app
from datetime import datetime

print("Testing index route...")

with app.test_client() as client:
    try:
        response = client.get('/')
        print('Status:', response.status_code)
        if response.status_code == 500:
            # Get the exception info from Flask
            print("Getting error details...")
        print('Response length:', len(response.data))
    except Exception as e:
        print(f"Error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
