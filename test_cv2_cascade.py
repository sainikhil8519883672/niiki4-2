import cv2
import numpy as np

def test_cascade():
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    if face_cascade.empty():
        print("Failed to load cascade.")
        return
        
    print("Loaded cascade successfully.")
    
    # Create dummy images of different sizes
    sizes = [(10, 10), (25, 25), (30, 30), (50, 50), (100, 100)]
    
    for size in sizes:
        print(f"Testing size {size}...")
        try:
            # Create a gray dummy image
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
    test_cascade()
