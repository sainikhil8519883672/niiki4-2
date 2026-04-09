import threading
import time
import requests
from app import app

def run_app():
    app.run(port=5009, use_reloader=False)

server = threading.Thread(target=run_app)
server.daemon = True
server.start()

time.sleep(2)

try:
    print("Testing /admin/logs?date=today&success=")
    response = requests.get('http://127.0.0.1:5009/admin/logs?date=today&success=')
    print('Status Code:', response.status_code)
    if response.status_code == 200:
        print("Success! Route handled empty success parameter without crashing.")
except Exception as e:
    print('Exception:', e)
