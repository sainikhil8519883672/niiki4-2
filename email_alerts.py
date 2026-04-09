import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import os

# Configure these with your email credentials
# Alternatively, load these from environment variables
SMTP_SERVER = os.environ.get('SMTP_SERVER', 'smtp.gmail.com')
SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'your_email@gmail.com') # Replace with your email
SENDER_PASSWORD = os.environ.get('SENDER_PASSWORD', 'your_app_password') # Replace with your App Password
ADMIN_EMAILS = [os.environ.get('ADMIN_EMAIL', 'admin@example.com')] # Add admin emails here

def send_security_alert(alert_type, description, image_path=None):
    """
    Sends an email alert to all configured administrators.
    
    Args:
        alert_type (str): The category of the alert (e.g., 'UNAUTHORIZED_ACCESS', 'BLACKLIST_DETECTED')
        description (str): Detailed description of the event.
        image_path (str, optional): Path to a captured frame of the event.
    """
    if SENDER_EMAIL == 'your_email@gmail.com':
        print("[WARNING] Email credentials not configured. Skipping email alert.")
        print(f"[{alert_type}] {description}")
        return False
        
    subject = f"🚨 SECURITY ALERT: {alert_type} detected at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    
    msg = MIMEMultipart()
    msg['From'] = SENDER_EMAIL
    msg['To'] = ", ".join(ADMIN_EMAILS)
    msg['Subject'] = subject

    body = f"""
    SECURITY ALERT NOTIFICATION
    ---------------------------
    Type: {alert_type}
    Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    
    Description:
    {description}
    
    Please check the Admin Dashboard for more details.
    """
    
    msg.attach(MIMEText(body, 'plain'))
    
    # Optional: Attach image of the event
    if image_path and os.path.exists(image_path):
        try:
            from email.mime.image import MIMEImage
            with open(image_path, 'rb') as f:
                img_data = f.read()
            image = MIMEImage(img_data, name=os.path.basename(image_path))
            msg.attach(image)
        except Exception as e:
            print(f"Failed to attach image: {e}")

    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.send_message(msg)
        server.quit()
        print(f"Successfully sent {alert_type} alert to admins.")
        return True
    except Exception as e:
        print(f"Failed to send email alert: {e}")
        return False

if __name__ == '__main__':
    # Test execution
    print("Testing Email Alert Module...")
    send_security_alert("TEST_ALERT", "This is a test notification from the Face Security System.")
