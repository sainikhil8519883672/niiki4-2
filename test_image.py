import cv2
import sys

def test_image(image_path):
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    if face_cascade.empty():
        print("Failed to load cascade.")
        return
        
    print(f"Loaded cascade successfully.")
    
    img = cv2.imread(image_path)
    if img is None:
        print(f"Failed to load image: {image_path}")
        return
    
    print(f"Image shape: {img.shape}")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Same params as app.py
    try:
        faces = face_cascade.detectMultiScale(
            gray, 
            scaleFactor=1.2, 
            minNeighbors=5,
            minSize=(50, 50)
        )
        print(f"First attempt faces detected: {len(faces)}")
    except Exception as e:
        print(f"First attempt error: {e}")
        
    try:
        faces2 = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=4,
            minSize=(30, 30)
        )
        print(f"Fallback attempt faces detected: {len(faces2)}")
        if len(faces2) > 0:
            for (x, y, w, h) in faces2:
                print(f"Face bounding box: x={x}, y={y}, w={w}, h={h}")
    except Exception as e:
        print(f"Fallback attempt error: {e}")

if __name__ == '__main__':
    if len(sys.argv) > 1:
        test_image(sys.argv[1])
    else:
        test_image('static/uploads/debug_batch_0_img_0.jpg')
