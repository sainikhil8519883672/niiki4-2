import cv2
import numpy as np

def test_cascade_edge_cases():
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    if face_cascade.empty():
        print("Failed to load cascade.")
        return
        
    print("Loaded cascade successfully.")
    
    # In app.py:
    # if gray.shape[0] < 30 or gray.shape[1] < 30: return None
    # faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(30, 30))
    
    # Create dummy images of sizes that barely pass the check but might cause issues
    sizes = [(30, 30), (31, 31), (32, 32), (33, 33), (40, 40), (45, 45)]
    
    for size in sizes:
        print(f"Testing size {size}...")
        try:
            img = np.zeros((size[0], size[1]), dtype=np.uint8)
            faces = face_cascade.detectMultiScale(
                img, 
                scaleFactor=1.1, 
                minNeighbors=4,
                minSize=(30, 30)
            )
            print(f"- Success: Found {len(faces)} faces.")
        except Exception as e:
            print(f"- Error: {e}")

if __name__ == '__main__':
    test_cascade_edge_cases()
