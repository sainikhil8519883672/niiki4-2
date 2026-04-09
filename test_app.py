from app import app

client = app.test_client()
try:
    response = client.get('/admin/logs?date=today&success=1')
    print(f'Status: {response.status_code}')
    if response.status_code != 200:
        print('Error data:', response.data.decode('utf-8'))
    else:
        print('Route is OK. Length of response:', len(response.data))
        text = response.data.decode('utf-8')
        if 'All Access Attempts' in text:
            print("Found header!")
        else:
            print("Header missing?")
except Exception as e:
    import traceback
    traceback.print_exc()