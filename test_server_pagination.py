import threading
import time
import requests
from app import app
from bs4 import BeautifulSoup

def run_app():
    # Use a different port if 5005 is busy from last run
    app.run(port=5006, use_reloader=False)

server = threading.Thread(target=run_app)
server.daemon = True
server.start()

time.sleep(2) # wait for server to start

try:
    print("Testing /admin/logs?date=today&success=1")
    response = requests.get('http://127.0.0.1:5006/admin/logs?date=today&success=1')
    print('Status Code:', response.status_code)
    
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, 'html.parser')
        pagination = soup.find('div', class_='pagination')
        if pagination:
            links = pagination.find_all('a')
            print("Pagination links found:")
            for link in links:
                print(f"Text: '{link.text}', Href: '{link['href']}'")
        else:
            print("No pagination found - expected if only 1 page exist and total=0.")
            print("Total logs found in text:", "No access logs found" in response.text)
except Exception as e:
    print('Exception:', e)
