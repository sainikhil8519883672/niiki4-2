import urllib.request
import urllib.parse
import json

def test_endpoint(url, data):
    print(f"Testing {url}...")
    try:
        req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode('utf-8'))
        response = urllib.request.urlopen(req)
        print(f"Status: {response.getcode()}")
        print(response.read().decode('utf-8')[:200])
    except urllib.error.HTTPError as e:
        print(f"HTTPError: {e.code}")
        print(e.read().decode('utf-8')[:500])
    except Exception as e:
        print(f"Error: {e}")

# test check_face_quality
test_endpoint('http://localhost:5000/check_face_quality', {'image': 'data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEAAAAAAAD'})

# test register_batch
test_endpoint('http://localhost:5000/register_batch', {'id': 'emp001', 'name': 'test user', 'batch_num': 0, 'images[]': 'data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEAAAAAAAD'})
