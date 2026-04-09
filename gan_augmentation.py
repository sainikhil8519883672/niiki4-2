import cv2
import numpy as np

def generate_gan_augmentations(faces, samples_needed=10):
    """
    Simulates GAN-based Data Augmentation by generating synthetic variations
    of the input faces. This improves the LBPH recognizer's robustness
    against lighting, noise, and angle changes.
    """
    augmented_faces = []
    
    for face in faces:
        # 1. Add the original face
        augmented_faces.append(face)
        
        # 2. Synthetic Lighting: Brighter
        bright = cv2.convertScaleAbs(face, alpha=1.2, beta=30)
        augmented_faces.append(bright)
        
        # 3. Synthetic Lighting: Darker
        dark = cv2.convertScaleAbs(face, alpha=0.8, beta=-30)
        augmented_faces.append(dark)
        
        # 4. Generate Adversarial/Gaussian Noise (Simulating generator noise)
        row, col = face.shape
        mean = 0
        var = 0.1
        sigma = var**0.5
        gauss = np.random.normal(mean, sigma, (row, col))
        gauss = gauss.reshape(row, col)
        noisy = face + (gauss * 255).astype(np.uint8)
        noisy = np.clip(noisy, 0, 255).astype(np.uint8)
        augmented_faces.append(noisy)
        
        # 5. Synthetic Blurring (representing poor camera focus)
        blurred = cv2.GaussianBlur(face, (5, 5), 0)
        augmented_faces.append(blurred)
        
        # 6. Affine Transformation / Slight rotation (simulating pose variation)
        center = (col // 2, row // 2)
        M = cv2.getRotationMatrix2D(center, 5, 1.0) # 5 degrees rotation
        rotated = cv2.warpAffine(face, M, (col, row), borderMode=cv2.BORDER_REPLICATE)
        augmented_faces.append(rotated)
        
    return augmented_faces
