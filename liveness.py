import cv2
import numpy as np

def detect_liveness(frame, threshold=30.0):
    """
    Performs basic liveness detection using texture analysis (Laplacian variance analysis).
    Real faces typically have higher texture details and variances compared to 
    printed photos or screens (spoofing attacks), which often look blurry or 
    have Moire patterns when captured by a camera.
    
    Args:
        frame (numpy.ndarray): The cropped face image or frame.
        threshold (float): Minimum variance required to be considered 'live'.
    
    Returns:
        bool: True if live, False if spoof attack.
        float: The computed variance score.
    """
    if frame is None or frame.size == 0:
        return False, 0.0
        
    # Convert image to grayscale if it isn't already
    if len(frame.shape) == 3:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    else:
        gray = frame
        
    # Apply Laplacian filter to calculate the variance of the image
    # The higher the variance, the more in-focus and detailed the image is
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    
    # If the variance is higher than our threshold, it's likely a real person's face
    is_live = laplacian_var > threshold
    return is_live, laplacian_var

def check_blink_liveness(eye_aspect_ratio_history, threshold=0.25):
    """
    Checks for liveness by analyzing blink patterns over time if an EAR 
    (Eye Aspect Ratio) history is provided. Real humans blink.
    
    Args:
        eye_aspect_ratio_history (list): List of past EAR values.
        threshold (float): EAR value below which constitutes a blink.
        
    Returns:
        bool: True if a blink was detected in the history.
    """
    if not eye_aspect_ratio_history or len(eye_aspect_ratio_history) < 5:
        return False
        
    # Check if the EAR dipped below the threshold (eye closed) 
    # and then returned above (eye opened)
    blink_detected = False
    for i in range(1, len(eye_aspect_ratio_history)):
        if eye_aspect_ratio_history[i] < threshold and eye_aspect_ratio_history[i-1] > threshold:
            blink_detected = True
            break
            
    return blink_detected
