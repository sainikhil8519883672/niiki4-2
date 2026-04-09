import requests
import base64
import cv2
import numpy as np

# Create a dummy image with a face (or use an existing image if available)
# Since we might not have a face image handy, we'll just test if the endpoint parses the request correctly.
# Let's see if we can trigger the "No face detected" response, which means the image was processed successfully but no face was found.

# Create a blank image
img = np.zeros((480, 640, 3), dtype=np.uint8)
# Add some random noise or just leave it blank

# Encode to base64
_, buffer = cv2.imencode('.jpg', img)
img_base64 = base64.b64encode(buffer).decode('utf-8')
data_uri = f"data:image/jpeg;base64,{img_base64}"

try:
    print("Testing /check_face_quality...")
    res = requests.post('http://127.0.0.1:5000/check_face_quality', data={'image': data_uri})
    print(res.json())
except Exception as e:
    print(f"Error testing /check_face_quality: {e}")

try:
    print("\nTesting /register_batch...")
    res = requests.post('http://127.0.0.1:5000/register_batch', data={
        'id': 'test001',
        'name': 'Test User',
        'email': 'test@test.com',
        'phone': '1234567890',
        'department': 'Testing',
        'batch_num': 0,
        'images[]': [data_uri, data_uri] # Send a couple of images
    })
    print(res.json())
except Exception as e:
    print(f"Error testing /register_batch: {e}")
