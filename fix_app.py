with open('app.py', 'r') as f:
    content = f.read()

import_replacement = """import threading
import random
from liveness import detect_liveness
"""
content = content.replace("import threading\nimport random\n", import_replacement)

verify_replacement = """        if img is None:
            logger.error("Failed to decode verification image")
            return jsonify({'error': 'Invalid image data'}), 400
            
        # Perform Liveness Detection
        is_live, liveness_score = detect_liveness(img)
        logger.debug(f"Liveness Score: {liveness_score}")
        if not is_live:
            from app import log_access
            log_access(emp_id, False, 'verify', True, 0)
            logger.warning(f"Spoofing attempt detected! Liveness Score: {liveness_score} | ID: {emp_id}")
            return jsonify({'error': 'Liveness check failed. Please remove masks, photos, or screens and ensure real presence.'}), 403
            
        # Validate image quality"""
content = content.replace("""        if img is None:
            logger.error("Failed to decode verification image")
            return jsonify({'error': 'Invalid image data'}), 400
        
        # Validate image quality""", verify_replacement)

with open('app.py', 'w') as f:
    f.write(content)
print("Updated app.py successfully")
