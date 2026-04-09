import threading
import time
import requests
from app import app

def run_app():
    app.run(port=5005, use_reloader=False)

server = threading.Thread(target=run_app)
server.daemon = True
server.start()

time.sleep(2) # wait for server to start

try:
    response = requests.get('http://127.0.0.1:5005/admin/logs?date=today&success=1')
    print('Status Code:', response.status_code)
    if response.status_code != 200:
        print('Error:', response.text)
    else:
        print('Success! Excerpt:', response.text[:200])
except Exception as e:
    print('Exception:', e)
