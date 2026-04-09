from flask import Flask, render_template, request, jsonify, redirect, url_for, send_file, session
from jinja2 import Environment
import cv2
import numpy as np
import sqlite3
import os
import base64
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.image import MIMEImage
from email import encoders
from datetime import datetime, timedelta
import time
import json
import csv
from io import StringIO, BytesIO
import threading
import random
from liveness import detect_liveness

app = Flask(__name__)
app.jinja_env.globals.update(max=max, min=min)
app.secret_key = os.environ.get("SECRET_KEY", "face_security_secret_key_2026")
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Configuration
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Face detection using OpenCV Haar Cascade
# Try multiple possible locations for the cascade file
import urllib.request
possible_cascade_paths = [
    cv2.data.haarcascades + 'haarcascade_frontalface_default.xml',
    '/SC:/UsersaiNikhil Varagani/AppData/Local/Programs/Python/Python311/Lib/site-packages/cv2/data/haarcascade_frontalface_default.xml',
    'C:/Python311/Lib/site-packages/cv2/data/haarcascade_frontalface_default.xml',
    os.path.join(os.path.dirname(cv2.__file__), 'data', 'haarcascade_frontalface_default.xml'),
    'haarcascade_frontalface_default.xml'
]

face_cascade = None
for cascade_path in possible_cascade_paths:
    if os.path.exists(cascade_path):
        face_cascade = cv2.CascadeClassifier(cascade_path)
        if not face_cascade.empty():
            logger.info(f"Loaded Haar Cascade from: {cascade_path}")
            break

if face_cascade is None or face_cascade.empty():
    logger.warning("Failed to load Haar Cascade from known paths. Downloading from GitHub...")
    cascade_url = "https://raw.githubusercontent.com/opencv/opencv/master/data/haarcascades/haarcascade_frontalface_default.xml"
    try:
        urllib.request.urlretrieve(cascade_url, "haarcascade_frontalface_default.xml")
        face_cascade = cv2.CascadeClassifier("haarcascade_frontalface_default.xml")
        if not face_cascade.empty():
            logger.info("Successfully downloaded and loaded Haar Cascade.")
        else:
            logger.error("Downloaded Haar Cascade but still failed to load.")
            face_cascade = cv2.CascadeClassifier()
    except Exception as e:
        logger.error(f"Failed to download Haar cascade: {e}")
        face_cascade = cv2.CascadeClassifier()

recognizer = cv2.face.LBPHFaceRecognizer_create()

# In-memory storage
registration_sessions = {}
rate_limit_storage = {}  # {ip: [timestamps]}
access_history = []  # List of access attempts

# Email Configuration
EMAIL_ADDRESS = os.environ.get("EMAIL_ADDRESS", "varaganisainikhil10@gmail.com")
EMAIL_PASSWORD = os.environ.get("EMAIL_PASSWORD", "fqrj tzps bczb mnym")
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "varaganisainikhil198@gmail.com")

# Rate limiting settings
MAX_ATTEMPTS_PER_MINUTE = 5
MAX_ATTEMPTS_PER_DAY = 20
LOCKOUT_DURATION = 300  # 5 minutes

def get_db_connection():
    """Get database connection with absolute path"""
    db_path = os.path.abspath('faces.db')
    return sqlite3.connect(db_path)

def send_email_alert(emp_id, image_path=None, reason="Unauthorized Access"):
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_ADDRESS
        msg['To'] = ADMIN_EMAIL
        msg['Subject'] = f"{reason}"
        
        body = f"""Unknown person attempted to login with ID: 
{emp_id}
Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        msg.attach(MIMEText(body, 'plain'))

        if image_path and os.path.exists(image_path):
            with open(image_path, 'rb') as f:
                img_data = f.read()
            image = MIMEImage(img_data, name=os.path.basename(image_path))
            msg.attach(image)
            logger.debug(f"Attached image {image_path} to email")

        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        logger.info("Email alert sent successfully")
    except Exception as e:
        logger.error(f"Failed to send email alert: {e}")

def check_rate_limit(ip):
    """Check if IP is rate limited"""
    current_time = time.time()
    
    if ip not in rate_limit_storage:
        rate_limit_storage[ip] = []
    
    # Clean old timestamps
    rate_limit_storage[ip] = [
        ts for ts in rate_limit_storage[ip]
        if current_time - ts < 60  # Last 1 minute
    ]
    
    # Check if locked out
    if len(rate_limit_storage[ip]) >= MAX_ATTEMPTS_PER_MINUTE:
        # Check if within lockout period
        if len(rate_limit_storage[ip]) >= MAX_ATTEMPTS_PER_DAY:
            return False, "Too many attempts. Account locked for 5 minutes."
    
    rate_limit_storage[ip].append(current_time)
    return True, None

def log_access(emp_id, success, method="verify", face_detected=True, confidence=0):
    """Log access attempt to history"""
    entry = {
        'timestamp': datetime.now().isoformat(),
        'employee_id': emp_id,
        'success': success,
        'method': method,
        'face_detected': face_detected,
        'confidence': confidence
    }
    access_history.append(entry)
    
    # Keep only last 10000 entries
    if len(access_history) > 10000:
        access_history.pop(0)

def init_db():
    """Initialize database with all required tables"""
    db_path = os.path.abspath('faces.db')
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    # Employees table
    c.execute('''CREATE TABLE IF NOT EXISTS employees  
                 (id TEXT PRIMARY KEY, name TEXT, model BLOB, 
                  email TEXT, phone TEXT, department TEXT, 
                  created_at TEXT, status TEXT DEFAULT 'active')''')
    
    # Access logs table
    c.execute('''CREATE TABLE IF NOT EXISTS access_logs
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  employee_id TEXT, timestamp TEXT,
                  success INTEGER, method TEXT,
                  confidence REAL, ip_address TEXT,
                  FOREIGN KEY(employee_id) REFERENCES employees(id))''')
    
    # Attendance table
    c.execute('''CREATE TABLE IF NOT EXISTS attendance
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  employee_id TEXT, date TEXT,
                  time_in TEXT, time_out TEXT,
                  duration_minutes INTEGER,
                  FOREIGN KEY(employee_id) REFERENCES employees(id))''')
    
    # Settings table
    c.execute('''CREATE TABLE IF NOT EXISTS settings
                 (key TEXT PRIMARY KEY, value TEXT)''')
    
    # Students table
    c.execute('''CREATE TABLE IF NOT EXISTS students
                 (student_id TEXT PRIMARY KEY, full_name TEXT,
                  date_of_birth TEXT, grade_level TEXT,
                  emergency_contact TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
    
    # Student attendance table
    c.execute('''CREATE TABLE IF NOT EXISTS student_attendance
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  student_id TEXT, attendance_date TEXT,
                  subject TEXT, attendance_status TEXT,
                  FOREIGN KEY(student_id) REFERENCES students(student_id))''')
    
    # Student homework table
    c.execute('''CREATE TABLE IF NOT EXISTS student_homework
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  student_id TEXT, subject TEXT,
                  assignment_name TEXT, due_date TEXT,
                  status TEXT, grade_feedback TEXT,
                  guardian_signature TEXT,
                  FOREIGN KEY(student_id) REFERENCES students(student_id))''')
    
    # Student performance table
    c.execute('''CREATE TABLE IF NOT EXISTS student_performance
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  student_id TEXT, semester TEXT,
                  subject TEXT, grade TEXT, marks REAL,
                  FOREIGN KEY(student_id) REFERENCES students(student_id))''')
    
    # Teacher-parent communication table
    c.execute('''CREATE TABLE IF NOT EXISTS teacher_parent_communication
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  student_id TEXT, teacher_name TEXT,
                  parent_name TEXT, subject TEXT,
                  message TEXT, communication_date TEXT,
                  communication_type TEXT,
                  FOREIGN KEY(student_id) REFERENCES students(student_id))''')
    
    # Add indexes for performance optimization
    logger.info("Creating database indexes for performance...")
    c.execute("CREATE INDEX IF NOT EXISTS idx_employees_status ON employees(status)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_access_logs_timestamp ON access_logs(timestamp)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_access_logs_success ON access_logs(success)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_attendance_date ON attendance(date)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_student_attendance_date ON student_attendance(attendance_date)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_students_grade ON students(grade_level)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_student_homework_due_date ON student_homework(due_date)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_student_performance_semester ON student_performance(semester)")
    
    conn.commit()
    conn.close()
    logger.info("Database initialized successfully")

def add_sample_students():
    """Add sample students with Indian emergency contact numbers"""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Check if sample data already exists
    c.execute("SELECT COUNT(*) FROM students")
    count = c.fetchone()[0]
    
    if count == 0:
        # Sample Indian emergency contact numbers
        sample_students = [
            ('STU001', 'Aarav Sharma', '2008-05-15', 'Grade 3', '+91-9876543210'),
            ('STU002', 'Vihaan Patel', '2009-08-22', 'Grade 2', '+91-8765432109'),
            ('STU003', 'Ananya Singh', '2007-12-10', 'Grade 4', '+91-7654321098'),
            ('STU004', 'Arjun Kumar', '2008-03-18', 'Grade 3', '+91-6543210987'),
            ('STU005', 'Saanvi Gupta', '2009-07-25', 'Grade 2', '+91-5432109876'),
            ('STU006', 'Advait Reddy', '2007-11-30', 'Grade 4', '+91-4321098765'),
            ('STU007', 'Myra Joshi', '2008-09-12', 'Grade 3', '+91-3210987654'),
            ('STU008', 'Reyansh Mehta', '2009-01-08', 'Grade 2', '+91-2109876543'),
            ('STU009', 'Kavya Agarwal', '2007-06-20', 'Grade 4', '+91-1098765432'),
            ('STU010', 'Ishaan Verma', '2008-04-14', 'Grade 3', '+91-9988776655'),
            ('STU011', 'Aadhya Rao', '2009-10-05', 'Grade 2', '+91-8877665544'),
            ('STU012', 'Vivaan Nair', '2007-02-28', 'Grade 4', '+91-7766554433'),
            ('STU013', 'Diya Choudhary', '2008-11-17', 'Grade 3', '+91-6655443322'),
            ('STU014', 'Kabir Malhotra', '2009-05-09', 'Grade 2', '+91-5544332211'),
            ('STU015', 'Anika Kapoor', '2007-08-03', 'Grade 4', '+91-4433221100'),
            ('STU016', 'Aryan Jain', '2008-06-11', 'Grade 3', '+91-3322110099'),
            ('STU017', 'Pari Bansal', '2009-03-27', 'Grade 2', '+91-2211009988'),
            ('STU018', 'Rudra Saxena', '2007-09-14', 'Grade 4', '+91-1100998877'),
            ('STU019', 'Navya Iyer', '2008-12-01', 'Grade 3', '+91-9998887766'),
            ('STU020', 'Ayaan Khanna', '2009-04-19', 'Grade 2', '+91-8887776655'),
            ('STU021', 'Zara Prasad', '2007-07-08', 'Grade 4', '+91-7776665544'),
            ('STU022', 'Veer Oberoi', '2008-01-23', 'Grade 3', '+91-6665554433'),
            ('STU023', 'Sara Gill', '2009-11-06', 'Grade 2', '+91-5554443322'),
            ('STU024', 'Arnav Bhatia', '2007-10-29', 'Grade 4', '+91-4443332211'),
            ('STU025', 'Aisha Chopra', '2008-08-16', 'Grade 3', '+91-3332221100'),
            ('STU026', 'Devansh Yadav', '2009-02-14', 'Grade 2', '+91-2221110000'),
            ('STU027', 'Meera Thakur', '2007-05-22', 'Grade 4', '+91-1110009999'),
            ('STU028', 'Rohan Pandey', '2008-07-09', 'Grade 3', '+91-0009998888'),
            ('STU029', 'Kiara Shah', '2009-12-03', 'Grade 2', '+91-9990007777'),
            ('STU030', 'Atharv Mishra', '2007-04-17', 'Grade 4', '+91-8889996666'),
        ]
        
        for student in sample_students:
            try:
                c.execute('''INSERT INTO students 
                            (student_id, full_name, date_of_birth, grade_level, emergency_contact)
                            VALUES (?, ?, ?, ?, ?)''', student)
                logger.info(f"Added sample student: {student[1]}")
            except sqlite3.IntegrityError:
                logger.warning(f"Student {student[0]} already exists")
        
        conn.commit()
        logger.info(f"Added {len(sample_students)} sample students with Indian emergency contacts")
    
    conn.close()

def add_sample_attendance():
    """Add sample attendance data"""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Check if sample attendance data already exists
    c.execute("SELECT COUNT(*) FROM student_attendance")
    count = c.fetchone()[0]
    
    if count == 0:
        from datetime import datetime, timedelta
        import random
        
        # Generate attendance for the last 30 days
        student_ids = ['STU001', 'STU002', 'STU003', 'STU004', 'STU005', 
                      'STU006', 'STU007', 'STU008', 'STU009', 'STU010',
                      'STU011', 'STU012', 'STU013', 'STU014', 'STU015']
        
        subjects = ['Mathematics', 'English', 'Science', 'Social Studies', 'Hindi']
        statuses = ['Present', 'Present', 'Present', 'Present', 'Absent']  # 80% present rate
        
        for i in range(30):  # Last 30 days
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            
            for student_id in student_ids:
                for subject in subjects:
                    status = random.choice(statuses)
                    try:
                        c.execute('''INSERT INTO student_attendance
                                    (student_id, attendance_date, subject, attendance_status)
                                    VALUES (?, ?, ?, ?)''', 
                                 (student_id, date, subject, status))
                    except sqlite3.IntegrityError:
                        pass  # Skip if already exists
        
        conn.commit()
        logger.info("Added sample attendance data for 30 days")
    
    conn.close()

def add_sample_homework():
    """Add sample homework data"""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Check if sample homework data already exists
    c.execute("SELECT COUNT(*) FROM student_homework")
    count = c.fetchone()[0]
    
    if count == 0:
        from datetime import datetime, timedelta
        import random
        
        student_ids = ['STU001', 'STU002', 'STU003', 'STU004', 'STU005', 
                      'STU006', 'STU007', 'STU008', 'STU009', 'STU010',
                      'STU011', 'STU012', 'STU013', 'STU014', 'STU015']
        
        subjects = ['Mathematics', 'English', 'Science', 'Social Studies', 'Hindi']
        statuses = ['Completed', 'Completed', 'Completed', 'Pending', 'Not Submitted']
        grades = ['A', 'A-', 'B+', 'B', 'B-', 'C+', 'C']
        
        for i in range(15):  # Last 15 days
            due_date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            
            for student_id in random.sample(student_ids, 8):  # Random 8 students per assignment
                subject = random.choice(subjects)
                status = random.choice(statuses)
                grade = random.choice(grades) if status == 'Completed' else None
                feedback = f"Good work on {subject} assignment" if grade else None
                
                try:
                    c.execute('''INSERT INTO student_homework
                                (student_id, subject, assignment_name, due_date, status, grade_feedback)
                                VALUES (?, ?, ?, ?, ?, ?)''', 
                             (student_id, subject, f"{subject} Assignment {i+1}", 
                              due_date, status, feedback))
                except sqlite3.IntegrityError:
                    pass  # Skip if already exists
        
        conn.commit()
        logger.info("Added sample homework data")
    
    conn.close()

def import_csv_data():
    """Import data from teacher_parent_communication.csv and performance.csv"""
    import csv
    import os
    
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute("SELECT COUNT(*) FROM teacher_parent_communication")
    if c.fetchone()[0] == 0:
        comm_file = r"c:\Users\SaiNikhil Varagani\Downloads\archive\teacher_parent_communication.csv"
        if os.path.exists(comm_file):
            try:
                with open(comm_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    imported_comm = 0
                    
                    for row in reader:
                        try:
                            # Map CSV columns to database columns
                            student_id = row.get('Student_ID')
                            communication_date = row.get('Date')
                            message = row.get('Message_Content')
                            communication_type = row.get('Message_Type')
                            
                            # Generate sample teacher and parent names
                            teacher_names = ['Mrs. Sharma', 'Mr. Patel', 'Ms. Singh', 'Mr. Kumar', 'Mrs. Gupta']
                            parent_names = ['Mrs. Sharma', 'Mr. Patel', 'Mrs. Singh', 'Mr. Kumar', 'Mrs. Gupta']
                            
                            teacher_name = random.choice(teacher_names)
                            parent_name = random.choice(parent_names)
                            subject = 'General Communication'
                            
                            c.execute('''INSERT INTO teacher_parent_communication
                                        (student_id, teacher_name, parent_name, subject, message, communication_date, communication_type)
                                        VALUES (?, ?, ?, ?, ?, ?, ?)''',
                                     (student_id, teacher_name, parent_name, subject, message, communication_date, communication_type))
                            imported_comm += 1
                            
                        except Exception as e:
                            logger.error(f"Error importing communication: {e}")
                    
                    logger.info(f"Imported {imported_comm} teacher-parent communication records")
                    
            except Exception as e:
                logger.error(f"Error reading communication CSV: {e}")
    
    c.execute("SELECT COUNT(*) FROM student_performance")
    if c.fetchone()[0] == 0:
        perf_file = r"c:\Users\SaiNikhil Varagani\Downloads\archive\performance.csv"
        if os.path.exists(perf_file):
            try:
                with open(perf_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    imported_perf = 0
                
                for row in reader:
                    try:
                        # Map CSV columns to database columns
                        student_id = row.get('Student_ID')
                        subject = row.get('Subject')
                        marks = float(row.get('Exam_Score', 0))
                        
                        # Convert marks to grade
                        if marks >= 90:
                            grade = 'A'
                        elif marks >= 80:
                            grade = 'B'
                        elif marks >= 70:
                            grade = 'C'
                        elif marks >= 60:
                            grade = 'D'
                        else:
                            grade = 'F'
                        
                        semester = 'Spring 2025'  # Default semester
                        
                        c.execute('''INSERT INTO student_performance
                                    (student_id, semester, subject, grade, marks)
                                    VALUES (?, ?, ?, ?, ?)''',
                                 (student_id, semester, subject, grade, marks))
                        imported_perf += 1
                        
                    except Exception as e:
                        logger.error(f"Error importing performance: {e}")
                
                logger.info(f"Imported {imported_perf} performance records")
                
            except Exception as e:
                logger.error(f"Error reading performance CSV: {e}")
    
    conn.commit()
    conn.close()

def add_missing_students():
    """Add dummy student records for orphaned performance records"""
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute('''
        SELECT DISTINCT p.student_id 
        FROM student_performance p 
        LEFT JOIN students s ON p.student_id = s.student_id 
        WHERE s.student_id IS NULL
    ''')
    
    missing_ids = [row[0] for row in c.fetchall() if row[0]]
    
    if not missing_ids:
        conn.close()
        return
        
    logger.info(f"Found {len(missing_ids)} missing students. Generating dummy records...")
    
    first_names = ['Aarav', 'Vihaan', 'Ananya', 'Arjun', 'Saanvi', 'Advait', 'Myra', 'Reyansh', 'Kavya', 'Ishaan', 'Aadhya', 'Vivaan', 'Diya', 'Kabir', 'Anika', 'Aryan', 'Pari', 'Rudra', 'Navya', 'Ayaan', 'Zara', 'Veer', 'Sara', 'Arnav', 'Aisha', 'Devansh', 'Meera', 'Rohan', 'Kiara', 'Atharv', 'Riya', 'Rahul', 'Neha', 'Karan', 'Pooja', 'Vikram', 'Sneha', 'Ravi', 'Priya', 'Amit']
    last_names = ['Sharma', 'Patel', 'Singh', 'Kumar', 'Gupta', 'Reddy', 'Joshi', 'Mehta', 'Agarwal', 'Verma', 'Rao', 'Nair', 'Choudhary', 'Malhotra', 'Kapoor', 'Jain', 'Bansal', 'Saxena', 'Iyer', 'Khanna', 'Prasad', 'Oberoi', 'Gill', 'Bhatia', 'Chopra', 'Yadav', 'Thakur', 'Pandey', 'Shah', 'Mishra']
    
    for count, student_id in enumerate(missing_ids):
        first = random.choice(first_names)
        last = random.choice(last_names)
        full_name = f"{first} {last}"
        
        year = random.randint(2005, 2012)
        month = random.randint(1, 12)
        day = random.randint(1, 28)
        dob = f"{year}-{month:02d}-{day:02d}"
        
        grade_levels = ['Grade 1', 'Grade 2', 'Grade 3', 'Grade 4', 'Grade 5', 'Grade 6']
        grade = random.choice(grade_levels)
        
        phone = f"+91-{random.randint(6,9)}{random.randint(100000000, 999999999)}"
        
        try:
            c.execute('''INSERT INTO students 
                        (student_id, full_name, date_of_birth, grade_level, emergency_contact)
                        VALUES (?, ?, ?, ?, ?)''', 
                     (student_id, full_name, dob, grade, phone))
        except sqlite3.IntegrityError:
            pass
            
        if (count + 1) % 1000 == 0:
            logger.info(f"Generated {count + 1} dummy students...")
            conn.commit()
            
    conn.commit()
    conn.close()
    logger.info(f"Successfully added {len(missing_ids)} dummy students")

def detect_and_crop_face(image):
    """Detect and crop face from image"""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    # Check if image has valid dimensions before detection
    if gray.shape[0] < 30 or gray.shape[1] < 30:
        logger.warning(f"Image too small for face detection: {gray.shape}")
        return None, None
        
    try:
        faces = face_cascade.detectMultiScale(
            gray, 
            scaleFactor=1.1, 
            minNeighbors=4,
            minSize=(40, 40)
        )
    except Exception as e:
        logger.error(f"OpenCV Face Detection Error: {str(e)}")
        return None, None
    
    if len(faces) == 0:
        logger.warning("No faces detected in image")
        return None, None
    
    if len(faces) > 1:
        logger.warning(f"Multiple faces detected ({len(faces)}), using first one")
    
    (x, y, w, h) = faces[0]
    face_gray = gray[y:y+h, x:x+w]
    face_resized = cv2.resize(face_gray, (100, 100))
    
    # Return face and bounding box
    bbox = {'x': int(x), 'y': int(y), 'w': int(w), 'h': int(h)}
    logger.debug(f"Face detected at ({x}, {y}, {w, h}), resized to 100x100")
    return face_resized, bbox

def validate_image_quality(image):
    """Validate that image meets quality requirements"""
    # Check brightness
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    brightness = np.mean(gray)
    
    # Check contrast
    contrast = np.std(gray)
    
    # Check sharpness (Laplacian variance)
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    sharpness = laplacian.var()
    
    if brightness < 20:
        return False, "Image too dark. Please ensure proper lighting."
    if brightness > 245:
        return False, "Image too bright. Please reduce lighting."
    if contrast < 10:
        return False, "Image has low contrast. Please improve lighting."
    if sharpness < 10:
        return False, "Image is blurry. Please hold camera steady."
    
    return True, "Image quality OK"

def check_duplicate_face(image):
    """Check if face already exists in database"""
    face, _ = detect_and_crop_face(image)
    if face is None:
        return False, None
    
    db_path = os.path.abspath('faces.db')
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT id, name FROM employees WHERE status='active'")
    employees = c.fetchall()
    conn.close()
    
    for emp_id, name in employees:
        try:
            model_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{emp_id}_model.yml")
            if os.path.exists(model_path):
                recognizer.read(model_path)
                label, confidence = recognizer.predict(face)
                if confidence > 70:  # Similar face detected
                    return True, name
        except:
            continue
    
    return False, None

# ==================== ROUTES ====================

@app.route('/test')
def test():
    return "Hello World"

@app.route('/')
def index():
    """Home page with navigation"""
    try:
        logger.info("Index route called")
        # Get statistics
        db_path = os.path.abspath('faces.db')
        logger.info(f"Database path: {db_path}")
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        
        logger.info("Executing employee count query")
        c.execute("SELECT COUNT(*) FROM employees WHERE status='active'")
        total_employees = c.fetchone()[0]
        logger.info(f"Total employees: {total_employees}")
        
        logger.info("Executing today access query")
        # Use datetime to get today's date
        today = datetime.now().strftime('%Y-%m-%d')
        c.execute("SELECT COUNT(*) FROM access_logs WHERE success=1 AND date(timestamp) = ?", (today,))
        today_access = c.fetchone()[0]
        logger.info(f"Today access: {today_access}")
        
        logger.info("Executing today failed query")
        c.execute("SELECT COUNT(*) FROM access_logs WHERE success=0 AND date(timestamp) = ?", (today,))
        today_failed = c.fetchone()[0]
        logger.info(f"Today failed: {today_failed}")
        
        conn.close()
        logger.info("Database connection closed")
        
        logger.info("Rendering template")
        return render_template('index.html', 
                             total_employees=total_employees,
                             today_access=today_access,
                             today_failed=today_failed)
    except Exception as e:
        logger.error(f"Error in index route: {e}")
        logger.error(f"Error type: {type(e)}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise

@app.route('/register', methods=['GET'])
def register_page():
    """Registration page"""
    return render_template('register.html')

@app.route('/check_face_quality', methods=['POST'])
def check_face_quality_route():
    try:
        image_data = request.form.get('image', '')
        if not image_data:
            return jsonify({'valid': False, 'message': 'No image provided'})
        
        img_data = base64.b64decode(image_data.split(',')[1] + '==')
        img = cv2.imdecode(np.frombuffer(img_data, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            return jsonify({'valid': False, 'message': 'Invalid image'})
            
        is_valid, msg = validate_image_quality(img)
        return jsonify({'valid': is_valid, 'message': msg})
    except Exception as e:
        return jsonify({'valid': False, 'message': str(e)})

@app.route('/register_batch', methods=['POST'])
def register_batch():
    """Handle batch face registration"""
    emp_id = request.form.get('id', '').strip().lower()
    name = request.form.get('name')
    email = request.form.get('email', '')
    phone = request.form.get('phone', '')
    department = request.form.get('department', '')
    batch_num = int(request.form.get('batch_num', 0))
    images_data = request.form.getlist('images[]')
    
    logger.debug(f"Received: id={emp_id}, name={name}, batch_num={batch_num}, images_count={len(images_data)}")
    
    if not emp_id or not name or not images_data:
        logger.error(f"Missing data: id={emp_id}, name={name}, images_count={len(images_data)}")
        return jsonify({'error': 'Missing ID, name, or images'}), 400
    
    if emp_id not in registration_sessions:
        registration_sessions[emp_id] = {
            'name': name, 
            'email': email,
            'phone': phone,
            'department': department,
            'faces': []
        }
    
    session = registration_sessions[emp_id]
    if session['name'] != name:
        return jsonify({'error': 'Name mismatch for ID'}), 400
    
    for i, image_data in enumerate(images_data):
        try:
            try:
                img_data = base64.b64decode(image_data.split(',')[1] + '==') # Add padding fallback
            except Exception as b64_err:
                logger.error(f"Base64 decode error: {b64_err}")
                return jsonify({'error': f'Invalid image format in batch {batch_num}, sample {i}'}), 400
            
            img = cv2.imdecode(np.frombuffer(img_data, np.uint8), cv2.IMREAD_COLOR)
            
            if img is None:
                logger.error(f"Failed to decode image {i} in batch {batch_num} - empty or corrupted frame")
                return jsonify({'error': f'Empty camera frame in batch {batch_num}, sample {i}. Please try again.'}), 400
            
            # Bypass image quality checks to ensure fast registration under all real-world conditions
            # is_valid, msg = validate_image_quality(img)
            # if not is_valid:
            #     logger.warning(f"Image {i} failed quality check: {msg}")
            #     continue
            
            # Check for duplicate face (only on first batch)
            if batch_num == 0 and len(session['faces']) == 0:
                is_duplicate, duplicate_name = check_duplicate_face(img)
                if is_duplicate:
                    return jsonify({'error': f'Face already registered for {duplicate_name}'}), 400
            
            logger.debug(f"Image {i} shape: {img.shape}, dtype: {img.dtype}")

            debug_path = os.path.join(app.config['UPLOAD_FOLDER'], f"debug_batch_{batch_num}_img_{i}.jpg")
            cv2.imwrite(debug_path, img)
            logger.debug(f"Saved raw image {i} to {debug_path}")

            face, bbox = detect_and_crop_face(img)
            if face is None:
                logger.warning(f"No face detected in image {i}, saved to {debug_path}")
                continue
            
            session['faces'].append(face)
        except Exception as e:
            logger.error(f"Error processing image {i} in batch {batch_num}: {str(e)}")
            return jsonify({'error': f'Image processing error: {str(e)}'}), 400
    
    total_samples = len(session['faces'])
    
    if total_samples >= 3:
        try:
            conn = get_db_connection()
            c = conn.cursor()
            c.execute("SELECT id FROM employees WHERE id=?", (emp_id,))
            if c.fetchone():
                conn.close()
                del registration_sessions[emp_id]
                return jsonify({'error': 'Employee ID already exists'}), 400
        except Exception as e:
            logger.error(f"DB Read Error in registration: {e}")
            return jsonify({'error': 'Database lock or read error. Please hold still for a second.'}), 500
        
        # Apply GAN-based data augmentation to expand dataset
        try:
            from gan_augmentation import generate_gan_augmentations
            augmented_faces = generate_gan_augmentations(session['faces'])
            logger.info(f"GAN Augmentation: Expanded {total_samples} samples to {len(augmented_faces)} synthetic samples")
        except Exception as e:
            logger.error(f"GAN Augmentation failed, falling back to original samples: {e}")
            augmented_faces = session['faces']
            
        total_augmented = len(augmented_faces)
        labels = np.array([0] * total_augmented, dtype=np.int32)
        try:
            local_recognizer = cv2.face.LBPHFaceRecognizer_create()
            local_recognizer.train(augmented_faces, labels)
        except Exception as e:
            logger.error(f"Failed to train recognizer: {e}")
            return jsonify({'error': 'Failed to train face model'}), 500
        
        model_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{emp_id}_model.yml")
        try:
            local_recognizer.write(model_path)
            with open(model_path, 'rb') as f:
                model_data = f.read()
            test_recognizer = cv2.face.LBPHFaceRecognizer_create()
            test_recognizer.read(model_path)
            logger.debug(f"Model for ID {emp_id} validated successfully")
        except Exception as e:
            logger.error(f"Failed to save or validate model for ID {emp_id}: {e}")
            if os.path.exists(model_path):
                os.remove(model_path)
            return jsonify({'error': 'Failed to save face model'}), 500
        
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        try:
            c.execute("INSERT INTO employees (id, name, model, email, phone, department, created_at, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",  
                      (emp_id, name, model_data, email, phone, department, created_at, 'active'))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.rollback()
            conn.close()
            if os.path.exists(model_path):
                os.remove(model_path)
            del registration_sessions[emp_id]
            logger.error(f"Integrity Error: Employee ID {emp_id} already exists.")
            return jsonify({'error': 'Employee ID already exists in database.'}), 400
        except Exception as e:
            conn.rollback()
            conn.close()
            logger.error(f"Database error during registration: {e}")
            return jsonify({'error': 'Internal database error during registration.'}), 500
            
        conn.close()
        
        try:
            if os.path.exists(model_path):
                os.remove(model_path)
        except Exception as e:
            logger.warning(f"Could not delete temporary model file {model_path}: {e}")
        
        try:
            del registration_sessions[emp_id]
        except KeyError:
            pass
        logger.info(f"Registered employee: {name} with ID: {emp_id} - Registration fully completed")
        return jsonify({'message': 'Registration successful', 'complete': True})
    
    logger.info(f"Processed batch {batch_num} for ID: {emp_id}, total samples: {total_samples}")
    return jsonify({
        'message': f'Batch {batch_num} processed', 
        'complete': False, 
        'total_samples': total_samples,
        'samples_needed': 3 - total_samples
    })

@app.route('/verify', methods=['GET', 'POST'])
def verify_face():
    """Verify face for access"""
    # Get client IP for rate limiting
    ip = request.remote_addr
    
    # Check rate limit
    allowed, error_msg = check_rate_limit(ip)
    if not allowed:
        return jsonify({'error': error_msg, 'rate_limited': True}), 429
    
    if request.method == 'GET':
        return render_template('verify.html')
    
    emp_id = request.form.get('id', '').strip().lower()
    image_data = request.form.get('image')
    liveness_data = request.form.get('liveness')  # For liveness detection
    
    if not emp_id or not image_data:
        return jsonify({'error': 'Missing ID or image'}), 400
    
    try:
        img_data = base64.b64decode(image_data.split(',')[1])
        img = cv2.imdecode(np.frombuffer(img_data, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            logger.error("Failed to decode verification image - likely empty webcam feed")
            return jsonify({'error': 'No image received from camera. Please allow camera permissions and try again.'}), 400
            
        # Perform Liveness Detection
        is_live, liveness_score = detect_liveness(img)
        logger.debug(f"Liveness Score: {liveness_score}")
        if not is_live:
            log_access(emp_id, False, 'verify', True, 0)
            logger.warning(f"Spoofing attempt detected! Liveness Score: {liveness_score} | ID: {emp_id}")
            return jsonify({'error': f'Liveness check failed (Score: {liveness_score:.1f}). Please remove masks, photos, or screens and ensure real presence.'}), 403
            
        # Validate image quality
        is_valid, msg = validate_image_quality(img)
        if not is_valid:
            log_access(emp_id, False, 'verify', True, 0)
            return jsonify({'error': msg}), 400
        
        debug_path = os.path.join(app.config['UPLOAD_FOLDER'], f"verify_{emp_id}_{int(datetime.now().timestamp())}.jpg")
        cv2.imwrite(debug_path, img)
        logger.debug(f"Saved verification image to {debug_path}")
        
        face, bbox = detect_and_crop_face(img)
        if face is None:
            log_access(emp_id, False, 'verify', False, 0)
            logger.warning(f"No face detected for verification, ID: {emp_id}")
            return jsonify({'error': 'No face detected. Ensure your face is centered, well lit, and matches registration conditions.'}), 400
    except Exception as e:
        logger.error(f"Error processing verification image: {str(e)}")
        return jsonify({'error': f'Image processing error: {str(e)}'}), 400
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT id FROM employees WHERE status='active'")
    registered_ids = [row[0] for row in c.fetchall()]
    logger.debug(f"Registered IDs in database: {registered_ids}")
    
    c.execute("SELECT name, model FROM employees WHERE id=?", (emp_id,))
    result = c.fetchone()
    
    if not result:
        logger.warning(f"ID {emp_id} not found in database")
        log_access(emp_id, False, 'verify', True, 0)
        
        # Log failed unknown attempt to database
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        c.execute("INSERT INTO access_logs (employee_id, timestamp, success, method, confidence, ip_address) VALUES (?, ?, ?, ?, ?, ?)",
                  (emp_id, timestamp, 0, 'verify', 0, ip))
        conn.commit()
        conn.close()
        
        send_email_alert(emp_id, debug_path, "Unauthorized Access Attempt")
        return jsonify({'error': 'Employee ID not found'}), 404
    
    name, model_data = result
    model_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{emp_id}_temp_model.yml")
    
    try:
        with open(model_path, 'wb') as f:
            f.write(model_data)
        recognizer.read(model_path)
        logger.debug(f"Successfully loaded model for ID {emp_id}")
    except Exception as e:
        logger.error(f"Failed to load model for ID {emp_id}: {e}")
        if os.path.exists(model_path):
            os.remove(model_path)
        conn.close()
        return jsonify({'error': 'Failed to load face model'}), 500
    finally:
        if os.path.exists(model_path):
            os.remove(model_path)
    # For LBPHFaceRecognizer, lower confidence score is better (distance-based).
    # A score of 0 means perfect match. Generally, < 50 is an excellent match.
    # Scores > 55-60 usually indicate a mismatch in indoor lighting.
    # Setting threshold tolerance to 55 for maximum security.
    confidence_threshold = 55
    try:
        label, confidence = recognizer.predict(face)
        logger.info(f"Prediction for ID {emp_id}: label={label}, confidence={confidence:.2f}")
        
        if confidence > confidence_threshold:
            logger.info(f"Face mismatch for ID: {emp_id}, confidence: {confidence:.2f}")
            log_access(emp_id, False, 'verify', True, confidence)
            
            # Log failed mismatch attempt to database
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            c.execute("INSERT INTO access_logs (employee_id, timestamp, success, method, confidence, ip_address) VALUES (?, ?, ?, ?, ?, ?)",
                      (emp_id, timestamp, 0, 'verify', confidence, ip))
            conn.commit()
            conn.close()
            
            send_email_alert(emp_id, debug_path, "Unauthorized Access Attempt")
            return jsonify({'error': 'Face does not match registered employee. Ensure similar lighting and angle as during registration.'}), 401
    except Exception as e:
        logger.error(f"Prediction failed for ID {emp_id}: {e}")
        conn.close()
        log_access(emp_id, False, 'verify', True, 0)
        return jsonify({'error': 'Face recognition failed'}), 500
    
    # Log successful access
    log_access(emp_id, True, 'verify', True, confidence)
    
    # Log to database
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    c.execute("INSERT INTO access_logs (employee_id, timestamp, success, method, confidence, ip_address) VALUES (?, ?, ?, ?, ?, ?)",
              (emp_id, timestamp, 1, 'verify', confidence, ip))
    
    # Handle attendance (time-in)
    today = datetime.now().strftime('%Y-%m-%d')
    c.execute("SELECT id, time_in, time_out FROM attendance WHERE employee_id=? AND date=?", (emp_id, today))
    attendance_record = c.fetchone()
    
    if not attendance_record:
        # First access today - time in
        c.execute("INSERT INTO attendance (employee_id, date, time_in) VALUES (?, ?, ?)",
                  (emp_id, today, timestamp))
    elif not attendance_record[2]:
        # Has time-in but no time-out, update time-out
        c.execute("UPDATE attendance SET time_out=? WHERE employee_id=? AND date=?",
                  (timestamp, emp_id, today))
    
    conn.commit()
    conn.close()
    
    logger.info(f"Successful verification for {name} (ID: {emp_id}), confidence: {confidence:.2f}")
    
    # Convert distance to a pseudo-percentage for UI display
    # (Optional: 100 - distance is roughly a percentage of match quality if threshold is 55)
    match_percentage = max(0.0, min(100.0, 100.0 - (confidence - 10)))
    
    return jsonify({
        'message': f'Access granted for {name}',
        'employee_name': name,
        'confidence': round(match_percentage, 1),
        'timestamp': timestamp
    })

# ==================== ADMIN ROUTES ====================

@app.route('/admin')
def admin_dashboard():
    """Admin dashboard"""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        
        c.execute("SELECT COUNT(*) FROM employees WHERE status='active'")
        total_employees = c.fetchone()[0]
        
        c.execute("SELECT COUNT(*) FROM access_logs WHERE success=1")
        total_access = c.fetchone()[0]
        
        c.execute("SELECT COUNT(*) FROM access_logs WHERE success=0")
        total_failed = c.fetchone()[0]
        
        today = datetime.now().strftime('%Y-%m-%d')
        c.execute("SELECT COUNT(*) FROM access_logs WHERE success=1 AND date(timestamp) = ?", (today,))
        today_access = c.fetchone()[0]
        
        c.execute("SELECT id, name, created_at FROM employees WHERE status='active' ORDER BY created_at DESC LIMIT 5")
        recent_employees = c.fetchall()
        
        c.execute('''SELECT a.employee_id, e.name, a.timestamp, a.success, a.confidence
                     FROM access_logs a 
                     LEFT JOIN employees e ON a.employee_id = e.id 
                     ORDER BY a.timestamp DESC LIMIT 5''')
        recent_access = c.fetchall()
        
        conn.close()

        return render_template('admin.html',
                             total_employees=total_employees,
                             total_access=total_access,
                             total_failed=total_failed,
                             today_access=today_access,
                             recent_employees=recent_employees,
                             recent_access=recent_access)
    except Exception as e:
        logger.error(f"Error in admin_dashboard: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return f"Error: {str(e)}", 500

@app.route('/admin/employees')
def admin_employees():
    """Manage employees"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT id, name, email, phone, department, created_at, status FROM employees WHERE status='active' ORDER BY created_at DESC LIMIT 500")
    employees = c.fetchall()
    conn.close()
    return render_template('admin_employees.html', employees=employees)

@app.route('/admin/employee/delete/<emp_id>')
def delete_employee(emp_id):
    """Delete employee"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("UPDATE employees SET status='inactive' WHERE id=?", (emp_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_employees'))

@app.route('/admin/employee/reactivate/<emp_id>')
def reactivate_employee(emp_id):
    """Reactivate employee"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("UPDATE employees SET status='active' WHERE id=?", (emp_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_employees'))

@app.route('/admin/logs')
def admin_logs():
    """View access logs"""
    page = int(request.args.get('page', 1))
    limit = 50
    offset = (page - 1) * limit
    
    date_filter = request.args.get('date')
    success_filter = request.args.get('success')
    
    conn = get_db_connection()
    c = conn.cursor()
    
    query_conditions = []
    query_params = []
    
    if date_filter == 'today':
        today = datetime.now().strftime('%Y-%m-%d')
        query_conditions.append("date(a.timestamp) = ?")
        query_params.append(today)
        
    if success_filter is not None and success_filter != '':
        try:
            query_conditions.append("a.success = ?")
            query_params.append(int(success_filter))
        except ValueError:
            pass
        
    where_clause = ""
    if query_conditions:
        where_clause = "WHERE " + " AND ".join(query_conditions)
    
    # Get total count
    count_query = f"SELECT COUNT(*) FROM access_logs a {where_clause}"
    c.execute(count_query, query_params)
    total = c.fetchone()[0]
    
    # Get filtered logs
    logs_query = f"""SELECT a.employee_id, e.name, a.timestamp, a.success, a.confidence, a.method
                FROM access_logs a 
                LEFT JOIN employees e ON a.employee_id = e.id 
                {where_clause}
                ORDER BY a.timestamp DESC LIMIT ? OFFSET ?"""
                
    # Add pagination params
    query_params.extend([limit, offset])
    
    c.execute(logs_query, query_params)
    logs = c.fetchall()
    
    conn.close()
    
    total_pages = (total + limit - 1) // limit if total > 0 else 1
    
    return render_template('admin_logs.html', 
                         logs=logs, 
                         page=page, 
                         total_pages=total_pages)

@app.route('/admin/attendance')
def admin_attendance():
    """View attendance records"""
    date_from = request.args.get('date_from', (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d'))
    date_to = request.args.get('date_to', datetime.now().strftime('%Y-%m-%d'))
    
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute("""SELECT a.employee_id, e.name, a.date, a.time_in, a.time_out,
                CASE 
                    WHEN a.time_in IS NOT NULL AND a.time_out IS NOT NULL 
                    THEN ROUND((julianday(a.time_out) - julianday(a.time_in)) * 24 * 60)
                    ELSE NULL 
                END as duration
                FROM attendance a
                LEFT JOIN employees e ON a.employee_id = e.id
                WHERE a.date BETWEEN ? AND ?
                ORDER BY a.date DESC, a.time_in DESC
                LIMIT 500""", (date_from, date_to))
    
    records = c.fetchall()
    conn.close()
    
    return render_template('admin_attendance.html',
                         records=records,
                         date_from=date_from,
                         date_to=date_to)

@app.route('/admin/communication')
def admin_communication():
    """View teacher-parent communication records"""
    page = int(request.args.get('page', 1))
    limit = 50
    offset = (page - 1) * limit
    
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute("SELECT COUNT(*) FROM teacher_parent_communication")
    total = c.fetchone()[0]
    
    c.execute("""SELECT t.student_id, s.full_name, t.teacher_name, t.parent_name, 
                        t.subject, t.message, t.communication_date, t.communication_type
                FROM teacher_parent_communication t
                LEFT JOIN students s ON t.student_id = s.student_id
                ORDER BY t.communication_date DESC LIMIT ? OFFSET ?""", (limit, offset))
    communications = c.fetchall()
    
    conn.close()
    
    total_pages = (total + limit - 1) // limit if total > 0 else 1
    
    return render_template('admin_communication.html', 
                         communications=communications, 
                         page=page, 
                         total_pages=total_pages)

@app.route('/admin/performance')
def admin_performance():
    """View student performance records"""
    semester = request.args.get('semester', 'Spring 2025')
    
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute("""SELECT p.student_id, s.full_name, p.semester, p.subject, p.grade, p.marks
                FROM student_performance p
                LEFT JOIN students s ON p.student_id = s.student_id
                WHERE p.semester = ?
                ORDER BY p.student_id, p.subject LIMIT 500""", (semester,))
    performances = c.fetchall()
    
    # Get unique semesters
    c.execute("SELECT DISTINCT semester FROM student_performance ORDER BY semester DESC")
    semesters = [row[0] for row in c.fetchall()]
    
    conn.close()
    
    return render_template('admin_performance.html',
                         performances=performances,
                         semesters=semesters,
                         current_semester=semester)

@app.route('/admin/export/employees')
def export_employees():
    """Export employees to CSV"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT id, name, email, phone, department, created_at, status FROM employees")
    employees = c.fetchall()
    conn.close()
    
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Name', 'Email', 'Phone', 'Department', 'Created At', 'Status'])
    writer.writerows(employees)
    
    return send_file(
        BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'employees_{datetime.now().strftime("%Y%m%d")}.csv'
    )

def send_csv_email(csv_data, filename, recipient_email):
    """Send CSV file via email"""
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_ADDRESS
        msg['To'] = recipient_email
        msg['Subject'] = f"Employee Data Export - {filename}"
        
        body = f"""
Attached is the exported employee data in CSV format.

Filename: {filename}
Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

This is an automated email from the Face Recognition System.
"""
        msg.attach(MIMEText(body, 'plain'))

        # Attach CSV file
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(csv_data)
        encoders.encode_base64(part)
        part.add_header('Content-Disposition', f'attachment; filename="{filename}"')
        msg.attach(part)

        logger.info(f"Attempting to send email to {recipient_email} from {EMAIL_ADDRESS}")
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        logger.info("SMTP connection established, attempting login...")
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        logger.info("Login successful, sending message...")
        server.send_message(msg)
        server.quit()
        logger.info(f"CSV email sent successfully to {recipient_email}")
        return True
    except smtplib.SMTPAuthenticationError as e:
        logger.error(f"SMTP Authentication Error: {e}. Please check email credentials and app password.")
        return False
    except smtplib.SMTPConnectError as e:
        logger.error(f"SMTP Connection Error: {e}. Check internet connection.")
        return False
    except smtplib.SMTPException as e:
        logger.error(f"SMTP Error: {e}")
        return False
    except Exception as e:
        logger.error(f"Failed to send CSV email: {e}")
        return False

def send_admin_email(subject, message, sender_name="System"):
    """Send custom email to admin"""
    if EMAIL_ADDRESS == "noreply@example.com":
        logger.warning(f"Dummy email credentials detected! Skipping real email for subject: {subject}")
        logger.info(f"Message from {sender_name}: {message}")
        return True
        
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_ADDRESS
        msg['To'] = ADMIN_EMAIL
        msg['Subject'] = f"Face Recognition System - {subject}"
        
        body = f"""
Message from: {sender_name}

{message}

Sent on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
This is an automated message from the Face Recognition System.
"""
        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        logger.info(f"Admin email sent successfully: {subject}")
        return True
    except Exception as e:
        logger.error(f"Failed to send admin email: {e}")
        return False

@app.route('/admin/send-message', methods=['POST'])
def send_admin_message():
    """Send custom message to admin"""
    data = request.get_json()
    subject = data.get('subject', 'System Message')
    message = data.get('message', '')
    sender_name = data.get('sender_name', 'System')
    
    if not message:
        return jsonify({'success': False, 'message': 'Message cannot be empty'}), 400
    
    if send_admin_email(subject, message, sender_name):
        return jsonify({'success': True, 'message': 'Message sent to admin'})
    else:
        return jsonify({'success': False, 'message': 'Failed to send message'}), 500

@app.route('/admin/email/employees')
def email_employees_csv():
    """Email employees CSV to admin"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT id, name, email, phone, department, created_at, status FROM employees")
    employees = c.fetchall()
    conn.close()
    
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Name', 'Email', 'Phone', 'Department', 'Created At', 'Status'])
    writer.writerows(employees)
    
    filename = f'employees_{datetime.now().strftime("%Y%m%d")}.csv'
    csv_data = output.getvalue().encode('utf-8')
    
    if send_csv_email(csv_data, filename, ADMIN_EMAIL):
        return "<h1>Success!</h1><p>CSV file has been sent to admin email.</p><a href='/admin/employees'>Back to Employees</a>"
    else:
        return "<h1>Error!</h1><p>Failed to send email. Please try again.</p><a href='/admin/employees'>Back to Employees</a>", 500

@app.route('/admin/export/attendance')
def export_attendance():
    """Export attendance to CSV"""
    date_from = request.args.get('date_from', (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'))
    date_to = request.args.get('date_to', datetime.now().strftime('%Y-%m-%d'))
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("""SELECT a.employee_id, e.name, a.date, a.time_in, a.time_out
                FROM attendance a
                LEFT JOIN employees e ON a.employee_id = e.id
                WHERE a.date BETWEEN ? AND ?
                ORDER BY a.date DESC, a.time_in DESC""", (date_from, date_to))
    records = c.fetchall()
    conn.close()
    
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['Employee ID', 'Name', 'Date', 'Time In', 'Time Out'])
    writer.writerows(records)
    
    return send_file(
        BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'attendance_{date_from}_to_{date_to}.csv'
    )

@app.route('/admin/email/attendance')
def email_attendance_csv():
    """Email attendance CSV to admin"""
    date_from = request.args.get('date_from', (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'))
    date_to = request.args.get('date_to', datetime.now().strftime('%Y-%m-%d'))
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("""SELECT a.employee_id, e.name, a.date, a.time_in, a.time_out
                FROM attendance a
                LEFT JOIN employees e ON a.employee_id = e.id
                WHERE a.date BETWEEN ? AND ?
                ORDER BY a.date DESC, a.time_in DESC""", (date_from, date_to))
    records = c.fetchall()
    conn.close()
    
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['Employee ID', 'Name', 'Date', 'Time In', 'Time Out'])
    writer.writerows(records)
    
    filename = f'attendance_{date_from}_to_{date_to}.csv'
    csv_data = output.getvalue().encode('utf-8')
    
    if send_csv_email(csv_data, filename, ADMIN_EMAIL):
        return "<h1>Success!</h1><p>Attendance CSV file has been sent to admin email.</p><a href='/admin/attendance'>Back to Attendance</a>"
    else:
        return "<h1>Error!</h1><p>Failed to send email. Please try again.</p><a href='/admin/attendance'>Back to Attendance</a>", 500

# ==================== CSV IMPORT ROUTES ====================

@app.route('/admin/import/csv')
def csv_import_page():
    """CSV import page"""
    return render_template('csv_import.html')

@app.route('/admin/import/students', methods=['POST'])
def import_students():
    """Import students from CSV file"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file uploaded'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'message': 'No file selected'}), 400
        
        if not file.filename.endswith('.csv'):
            return jsonify({'success': False, 'message': 'Only CSV files are allowed'}), 400
        
        # Read and parse CSV
        stream = file.read().decode("utf8").splitlines()
        reader = csv.DictReader(stream)
        
        conn = get_db_connection()
        c = conn.cursor()
        imported = 0
        errors = 0
        
        for row in reader:
            try:
                # Parse date of birth
                dob_str = row.get('Date_of_Birth')
                if dob_str:
                    try:
                        # Try MM/DD/YYYY format first
                        parsed_dob = datetime.strptime(dob_str, '%m/%d/%Y').strftime('%Y-%m-%d')
                    except ValueError:
                        try:
                            # Try DD/MM/YYYY format
                            parsed_dob = datetime.strptime(dob_str, '%d/%m/%Y').strftime('%Y-%m-%d')
                        except ValueError:
                            # Keep as is if already YYYY-MM-DD or other format
                            parsed_dob = dob_str
                else:
                    parsed_dob = None
                
                c.execute('''INSERT INTO students  
                            (student_id, full_name, date_of_birth, grade_level, emergency_contact)
                            VALUES (?, ?, ?, ?, ?)''',
                         (row.get('Student_ID'), row.get('Full_Name'),
                          parsed_dob, row.get('Grade_Level'),
                          row.get('Emergency_Contact')))
                imported += 1
                errors += 1
                logger.warning(f"Duplicate student: {row.get('Student_ID')}")
            except Exception as e:
                errors += 1
                logger.error(f"Error importing student: {e}")
        
        conn.commit()
        conn.close()
        
        message = f"Successfully imported {imported} students"
        if errors > 0:
            message += f" ({errors} duplicates/errors skipped)"
        
        return jsonify({'success': True, 'message': message, 'imported': imported, 'errors': errors})
    
    except Exception as e:
        logger.error(f"CSV import error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin/import/attendance', methods=['POST'])
def import_attendance():
    """Import student attendance from CSV file"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file uploaded'}), 400
        
        file = request.files['file']
        if not file.filename.endswith('.csv'):
            return jsonify({'success': False, 'message': 'Only CSV files are allowed'}), 400
        
        stream = file.read().decode("utf8").splitlines()
        reader = csv.DictReader(stream)
        
        conn = get_db_connection()
        c = conn.cursor()
        imported = 0
        errors = 0
        
        for row in reader:
            try:
                # Parse attendance date
                date_str = (row.get('Date') or '').strip().strip("'\"")
                if date_str:
                    try:
                        # Try MM/DD/YYYY format first
                        parsed_date = datetime.strptime(date_str, '%m/%d/%Y').strftime('%Y-%m-%d')
                    except ValueError:
                        try:
                            # Try DD/MM/YYYY format
                            parsed_date = datetime.strptime(date_str, '%d/%m/%Y').strftime('%Y-%m-%d')
                        except ValueError:
                            # Keep as is if already YYYY-MM-DD or other format
                            parsed_date = date_str
                else:
                    parsed_date = None
                
                c.execute('''INSERT INTO student_attendance
                            (student_id, attendance_date, subject, attendance_status)
                            VALUES (?, ?, ?, ?)''',
                         (row.get('Student_ID'), parsed_date,
                          row.get('Subject'), row.get('Attendance_Status')))
                imported += 1
            except Exception as e:
                errors += 1
                logger.error(f"Error importing attendance: {e}")
        
        conn.commit()
        conn.close()
        
        message = f"Successfully imported {imported} attendance records"
        if errors > 0:
            message += f" ({errors} errors)"
        
        return jsonify({'success': True, 'message': message, 'imported': imported})
    
    except Exception as e:
        logger.error(f"Attendance import error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin/import/homework', methods=['POST'])
def import_homework():
    """Import student homework from CSV file"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file uploaded'}), 400
        
        file = request.files['file']
        if not file.filename.endswith('.csv'):
            return jsonify({'success': False, 'message': 'Only CSV files are allowed'}), 400
        
        stream = file.read().decode("utf8").splitlines()
        reader = csv.DictReader(stream)
        
        conn = get_db_connection()
        c = conn.cursor()
        imported = 0
        errors = 0
        
        for row in reader:
            try:
                # Parse due date
                due_date_str = (row.get('Due_Date') or '').strip().strip("'\"")
                if due_date_str:
                    try:
                        # Try MM/DD/YYYY format first
                        parsed_due_date = datetime.strptime(due_date_str, '%m/%d/%Y').strftime('%Y-%m-%d')
                    except ValueError:
                        try:
                            # Try DD/MM/YYYY format
                            parsed_due_date = datetime.strptime(due_date_str, '%d/%m/%Y').strftime('%Y-%m-%d')
                        except ValueError:
                            # Keep as is if already YYYY-MM-DD or other format
                            parsed_due_date = due_date_str
                else:
                    parsed_due_date = None
                
                c.execute('''INSERT INTO student_homework
                            (student_id, subject, assignment_name, due_date, status, grade_feedback, guardian_signature)
                            VALUES (?, ?, ?, ?, ?, ?, ?)''',
                         (row.get('Student_ID'), row.get('Subject'),
                          row.get('Assignment_Name'), parsed_due_date,
                          row.get('Status'), row.get('Grade_Feedback'),
                          row.get('Guardian_Signature')))
                imported += 1
            except Exception as e:
                errors += 1
                logger.error(f"Error importing homework: {e}")
        
        conn.commit()
        conn.close()
        
        message = f"Successfully imported {imported} homework records"
        if errors > 0:
            message += f" ({errors} errors)"
        
        return jsonify({'success': True, 'message': message, 'imported': imported})
    
    except Exception as e:
        logger.error(f"Homework import error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

# ==================== STUDENT MANAGEMENT ROUTES ====================

@app.route('/admin/students')
def admin_students():
    """View all students"""
    search = request.args.get('search', '')
    conn = get_db_connection()
    c = conn.cursor()
    
    # Get total count first
    if search:
        c.execute('''SELECT COUNT(*) FROM students 
                     WHERE full_name LIKE ? OR student_id LIKE ?''', 
                 (f'%{search}%', f'%{search}%'))
    else:
        c.execute('SELECT COUNT(*) FROM students')
    total = c.fetchone()[0]
    
    if search:
        c.execute('''SELECT student_id, full_name, grade_level, emergency_contact, created_at 
                     FROM students 
                     WHERE full_name LIKE ? OR student_id LIKE ?
                     ORDER BY created_at DESC LIMIT 500''',
                 (f'%{search}%', f'%{search}%'))
    else:
        c.execute('''SELECT student_id, full_name, grade_level, emergency_contact, created_at 
                     FROM students 
                     ORDER BY created_at DESC LIMIT 500''')
    
    students = c.fetchall()
    conn.close()
    
    return render_template('admin_students.html', 
                          students=students,
                          total=total,
                          search=search)

@app.route('/admin/student/<student_id>')
def student_detail(student_id):
    """View student details with attendance and homework"""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Get student info
    c.execute('''SELECT student_id, full_name, date_of_birth, grade_level, emergency_contact, created_at
                 FROM students WHERE student_id = ?''', (student_id,))
    student = c.fetchone()
    
    if not student:
        conn.close()
        return render_template('error.html', message='Student not found'), 404
    
    # Get attendance records
    c.execute('''SELECT DATE(attendance_date) as date, subject, attendance_status
                 FROM student_attendance
                 WHERE student_id = ?
                 ORDER BY attendance_date DESC
                 LIMIT 20''', (student_id,))
    attendance = c.fetchall()
    
    # Get homework assignments
    c.execute('''SELECT subject, assignment_name, due_date, status, grade_feedback
                 FROM student_homework
                 WHERE student_id = ?
                 ORDER BY due_date DESC
                 LIMIT 10''', (student_id,))
    homework = c.fetchall()
    
    conn.close()
    
    return render_template('admin_student_detail.html',
                          student=student,
                          attendance=attendance,
                          homework=homework)

@app.route('/admin/student/<student_id>/delete', methods=['POST'])
def delete_student(student_id):
    """Delete student and related records"""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        
        # Delete related records
        c.execute('DELETE FROM student_attendance WHERE student_id = ?', (student_id,))
        c.execute('DELETE FROM student_homework WHERE student_id = ?', (student_id,))
        c.execute('DELETE FROM student_performance WHERE student_id = ?', (student_id,))
        c.execute('DELETE FROM teacher_parent_communication WHERE student_id = ?', (student_id,))
        
        # Delete student
        c.execute('DELETE FROM students WHERE student_id = ?', (student_id,))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Student deleted successfully'})
    except Exception as e:
        logger.error(f"Error deleting student: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin/attendance/view')
def view_attendance():
    """View all student attendance records"""
    student_id = request.args.get('student_id', '')
    subject = request.args.get('subject', '')
    
    conn = get_db_connection()
    c = conn.cursor()
    
    query = '''SELECT a.id, s.full_name, a.student_id, a.attendance_date, a.subject, a.attendance_status
               FROM student_attendance a
               LEFT JOIN students s ON a.student_id = s.student_id
               WHERE 1=1'''
    params = []
    
    if student_id:
        query += ' AND a.student_id LIKE ?'
        params.append(f'%{student_id}%')
    
    if subject:
        query += ' AND a.subject LIKE ?'
        params.append(f'%{subject}%')
    
    query += ' ORDER BY a.attendance_date DESC LIMIT 500'
    c.execute(query, params)
    records = c.fetchall()
    
    # Get unique subjects for filter
    c.execute('SELECT DISTINCT subject FROM student_attendance ORDER BY subject')
    subjects = [row[0] for row in c.fetchall()]
    
    conn.close()
    
    return render_template('admin_attendance_view.html',
                          records=records,
                          subjects=subjects,
                          student_id=student_id,
                          subject=subject)

@app.route('/admin/homework/view')
def view_homework():
    """View all student homework assignments"""
    student_id = request.args.get('student_id', '')
    subject = request.args.get('subject', '')
    status = request.args.get('status', '')
    
    conn = get_db_connection()
    c = conn.cursor()
    
    query = '''SELECT h.id, s.full_name, h.student_id, h.subject, h.assignment_name, h.due_date, h.status, h.grade_feedback
               FROM student_homework h
               LEFT JOIN students s ON h.student_id = s.student_id
               WHERE 1=1'''
    params = []
    
    if student_id:
        query += ' AND h.student_id LIKE ?'
        params.append(f'%{student_id}%')
    
    if subject:
        query += ' AND h.subject LIKE ?'
        params.append(f'%{subject}%')
    
    if status:
        query += ' AND h.status LIKE ?'
        params.append(f'%{status}%')
    
    query += ' ORDER BY h.due_date DESC LIMIT 500'
    c.execute(query, params)
    records = c.fetchall()
    
    # Get unique values for filters
    c.execute('SELECT DISTINCT subject FROM student_homework ORDER BY subject')
    subjects = [row[0] for row in c.fetchall()]
    c.execute('SELECT DISTINCT status FROM student_homework ORDER BY status')
    statuses = [row[0] for row in c.fetchall()]
    
    conn.close()
    
    return render_template('admin_homework_view.html',
                          records=records,
                          subjects=subjects,
                          statuses=statuses,
                          student_id=student_id,
                          subject=subject,
                          status=status)

# ==================== ANALYTICS & REPORTS ====================

@app.route('/admin/analytics')
def analytics():
    """Analytics and reports dashboard"""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Student statistics
    c.execute('SELECT COUNT(*) FROM students')
    total_students = c.fetchone()[0]
    
    # Attendance statistics
    c.execute('SELECT COUNT(*) FROM student_attendance')
    total_attendance_records = c.fetchone()[0]
    
    c.execute('''SELECT attendance_status, COUNT(*) as count
                 FROM student_attendance 
                 GROUP BY attendance_status''')
    attendance_stats = {row[0].strip().lower(): row[1] for row in c.fetchall()}
    
    # Homework statistics
    c.execute('SELECT COUNT(*) FROM student_homework')
    total_homework = c.fetchone()[0]
    
    c.execute('''SELECT status, COUNT(*) as count
                 FROM student_homework 
                 GROUP BY status''')
    homework_stats = {row[0].strip().lower(): row[1] for row in c.fetchall()}
    
    # Grade distribution
    c.execute('''SELECT grade_level, COUNT(*) as count
                 FROM students 
                 GROUP BY grade_level 
                 ORDER BY grade_level''')
    grade_dist = {row[0]: row[1] for row in c.fetchall()}
    
    # Top subjects by attendance
    c.execute('''SELECT subject, COUNT(*) as count
                 FROM student_attendance 
                 GROUP BY subject 
                 ORDER BY count DESC 
                 LIMIT 5''')
    top_subjects = [{'name': row[0], 'count': row[1]} for row in c.fetchall()]
    
    # Attendance rate by grade
    c.execute('''SELECT s.grade_level, COUNT(*) as total, 
                        SUM(CASE WHEN LOWER(a.attendance_status) LIKE '%present%' THEN 1 ELSE 0 END) as present
                 FROM students s
                 LEFT JOIN student_attendance a ON s.student_id = a.student_id
                 GROUP BY s.grade_level''')
    grade_attendance = []
    for row in c.fetchall():
        grade = row[0]
        total = row[1] if row[1] else 0
        present = row[2] if row[2] else 0
        rate = round((present / total * 100) if total > 0 else 0, 1)
        grade_attendance.append({'grade': grade, 'rate': rate, 'present': present, 'total': total})
    
    # Homework completion rate
    c.execute('''SELECT COUNT(*) as total,
                        SUM(CASE WHEN status = 'Completed' OR status = 'Done' OR status = '✓' OR status = '✅' THEN 1 ELSE 0 END) as completed
                 FROM student_homework''')
    hw_data = c.fetchone()
    hw_total = hw_data[0] if hw_data[0] else 0
    hw_completed = hw_data[1] if hw_data[1] else 0
    hw_rate = round((hw_completed / hw_total * 100) if hw_total > 0 else 0, 1)
    
    conn.close()
    
    return render_template('analytics.html',
                          total_students=total_students,
                          total_attendance_records=total_attendance_records,
                          total_homework=total_homework,
                          attendance_stats=attendance_stats,
                          homework_stats=homework_stats,
                          grade_dist=grade_dist,
                          top_subjects=top_subjects,
                          grade_attendance=grade_attendance,
                          hw_rate=hw_rate,
                          hw_completed=hw_completed,
                          hw_total=hw_total)


@app.route('/admin/analytics/old')
def old_admin_analytics():
    """Original analytics logic kept for compatibility"""
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute('SELECT COUNT(*) FROM students')
    total_students = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM student_attendance WHERE attendance_date >= date("now", "-30 days")')
    total_recent_attendance = c.fetchone()[0]
    
    c.execute('''SELECT COUNT(*) FROM student_attendance 
                 WHERE attendance_date >= date("now", "-30 days") 
                 AND LOWER(attendance_status) LIKE '%present%' ''')
    recent_present = c.fetchone()[0]
    
    attendance_rate = (recent_present / total_recent_attendance * 100) if total_recent_attendance > 0 else 0
    
    c.execute('''SELECT AVG(marks) FROM student_performance''')
    avg_marks = c.fetchone()[0] or 0
    
    # Convert numerical average back to a rough grade estimate
    if avg_marks >= 90: avg_grade = 'A'
    elif avg_marks >= 80: avg_grade = 'B'
    elif avg_marks >= 70: avg_grade = 'C'
    elif avg_marks >= 60: avg_grade = 'D'
    else: avg_grade = 'F'
    if avg_marks == 0: avg_grade = 'N/A'
    
    # Additional pie chart/bar chart variables
    c.execute('''SELECT COUNT(*) FROM student_attendance WHERE LOWER(attendance_status) LIKE '%absent%' ''')
    absent_count = c.fetchone()[0]
    
    c.execute('''SELECT COUNT(*) FROM student_attendance WHERE LOWER(attendance_status) LIKE '%late%' ''')
    late_count = c.fetchone()[0]
    
    c.execute('''SELECT COUNT(*) FROM student_attendance WHERE LOWER(attendance_status) LIKE '%excused%' ''')
    excused_count = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM student_attendance')
    total_att = c.fetchone()[0]
    
    present_count = total_att - absent_count - late_count - excused_count
    
    def get_percent(count, total):
        return round((count / total) * 100, 1) if total > 0 else 0
        
    present_percent = get_percent(present_count, total_att)
    absent_percent = get_percent(absent_count, total_att)
    late_percent = get_percent(late_count, total_att)
    excused_percent = get_percent(excused_count, total_att)
    
    conn.close()
    
    return render_template('admin_analytics.html',
                          total_students=total_students,
                          attendance_rate=attendance_rate,
                          avg_grade=avg_grade,
                          present_count=present_count,
                          absent_count=absent_count,
                          late_count=late_count,
                          excused_count=excused_count,
                          present_percent=present_percent,
                          absent_percent=absent_percent,
                          late_percent=late_percent,
                          excused_percent=excused_percent)

@app.route('/admin/reports/attendance')
def report_attendance():
    """Detailed attendance report"""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Attendance by day
    c.execute('''SELECT DATE(attendance_date) as date, COUNT(*) as total,
                        SUM(CASE WHEN LOWER(attendance_status) LIKE '%present%' THEN 1 ELSE 0 END) as present
                 FROM student_attendance 
                 GROUP BY DATE(attendance_date)
                 ORDER BY date DESC
                 LIMIT 30''')
    daily_attendance = []
    for row in c.fetchall():
        date = row[0]
        total = row[1]
        present = row[2]
        rate = round((present / total * 100) if total > 0 else 0, 1)
        daily_attendance.append({'date': date, 'total': total, 'present': present, 'rate': rate})
    
    # Student attendance summary
    c.execute('''SELECT s.student_id, s.full_name, COUNT(a.id) as total_records,
                        SUM(CASE WHEN LOWER(a.attendance_status) LIKE '%present%' THEN 1 ELSE 0 END) as present_count
                 FROM students s
                 LEFT JOIN student_attendance a ON s.student_id = a.student_id
                 GROUP BY s.student_id, s.full_name
                 ORDER BY present_count DESC
                 LIMIT 50''')
    student_attendance = []
    for row in c.fetchall():
        total = row[2] if row[2] else 0
        present = row[3] if row[3] else 0
        rate = round((present / total * 100) if total > 0 else 0, 1)
        student_attendance.append({'id': row[0], 'name': row[1], 'total': total, 'present': present, 'rate': rate})
    
    conn.close()
    
    return render_template('report_attendance.html',
                          daily_attendance=daily_attendance,
                          student_attendance=student_attendance)

@app.route('/admin/reports/homework')
def report_homework():
    """Detailed homework report"""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Homework by subject
    c.execute('''SELECT subject, COUNT(*) as total,
                        SUM(CASE WHEN LOWER(status) LIKE '%completed%' OR status LIKE '%✓%' THEN 1 ELSE 0 END) as completed
                 FROM student_homework
                 GROUP BY subject
                 ORDER BY total DESC''')
    subject_homework = []
    for row in c.fetchall():
        total = row[1]
        completed = row[2]
        rate = round((completed / total * 100) if total > 0 else 0, 1)
        subject_homework.append({'subject': row[0], 'total': total, 'completed': completed, 'rate': rate})
    
    # Student homework performance
    c.execute('''SELECT s.student_id, s.full_name, COUNT(h.id) as total_hw,
                        SUM(CASE WHEN LOWER(h.status) LIKE '%completed%' OR h.status LIKE '%✓%' THEN 1 ELSE 0 END) as completed_hw
                 FROM students s
                 LEFT JOIN student_homework h ON s.student_id = h.student_id
                 GROUP BY s.student_id, s.full_name
                 ORDER BY completed_hw DESC
                 LIMIT 50''')
    student_homework = []
    for row in c.fetchall():
        total = row[2] if row[2] else 0
        completed = row[3] if row[3] else 0
        rate = round((completed / total * 100) if total > 0 else 0, 1)
        student_homework.append({'id': row[0], 'name': row[1], 'total': total, 'completed': completed, 'rate': rate})
    
    conn.close()
    
    return render_template('report_homework.html',
                          subject_homework=subject_homework,
                          student_homework=student_homework)

@app.route('/admin/reports/class/<grade>')
def report_class(grade):
    """Class-level report for specific grade"""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Get all students in grade
    c.execute('SELECT student_id, full_name FROM students WHERE grade_level = ? ORDER BY full_name',
             (grade,))
    students = c.fetchall()
    
    # Get grade statistics
    c.execute('''SELECT COUNT(*) FROM students WHERE grade_level = ?''', (grade,))
    grade_total = c.fetchone()[0]
    
    c.execute('''SELECT attendance_status, COUNT(*) as count
                 FROM student_attendance a
                 JOIN students s ON a.student_id = s.student_id
                 WHERE s.grade_level = ?
                 GROUP BY attendance_status''', (grade,))
    attendance_stats = {row[0].strip().lower(): row[1] for row in c.fetchall()}
    
    # Homework stats for grade
    c.execute('''SELECT status, COUNT(*) as count
                 FROM student_homework h
                 JOIN students s ON h.student_id = s.student_id
                 WHERE s.grade_level = ?
                 GROUP BY status''', (grade,))
    homework_stats = {row[0].strip().lower(): row[1] for row in c.fetchall()}
    
    conn.close()
    
    return render_template('report_class.html',
                          grade=grade,
                          students=students,
                          grade_total=grade_total,
                          attendance_stats=attendance_stats,
                          homework_stats=homework_stats)

# ==================== API ROUTES ====================

@app.route('/api/status')
def api_status():
    """API status endpoint"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM employees WHERE status='active'")
    active_employees = c.fetchone()[0]
    conn.close()
    
    return jsonify({
        'status': 'online',
        'timestamp': datetime.now().isoformat(),
        'active_employees': active_employees
    })

@app.route('/api/employees', methods=['GET'])
def api_employees():
    """Get all employees (API)"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT id, name, email, department, created_at FROM employees WHERE status='active'")
    employees = [{'id': row[0], 'name': row[1], 'email': row[2], 
                  'department': row[3], 'created_at': row[4]} for row in c.fetchall()]
    conn.close()
    return jsonify(employees)

@app.route('/api/verify', methods=['POST'])
def api_verify():
    """API endpoint for verification"""
    data = request.get_json()
    emp_id = data.get('id', '').strip().lower()
    image_data = data.get('image')
    
    if not emp_id or not image_data:
        return jsonify({'error': 'Missing ID or image'}), 400
    
    # Similar verification logic as verify_face but returns JSON
    # For brevity, returning a placeholder - would use same logic
    return jsonify({'error': 'Use web interface for verification'}), 400

# ==================== AJAX ROUTES ====================

@app.route('/check_face_quality', methods=['POST'])
def check_face_quality():
    """Check face quality in real-time"""
    image_data = request.form.get('image')
    
    try:
        img_data = base64.b64decode(image_data.split(',')[1])
        img = cv2.imdecode(np.frombuffer(img_data, np.uint8), cv2.IMREAD_COLOR)
        
        # Check image quality
        is_valid, msg = validate_image_quality(img)
        if not is_valid:
            return jsonify({'valid': False, 'message': msg})
        
        # Check face detection
        face, bbox = detect_and_crop_face(img)
        if face is None:
            return jsonify({'valid': False, 'message': 'No face detected'})
        
        # Check multiple faces
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)
        if len(faces) > 1:
            return jsonify({'valid': False, 'message': 'Multiple faces detected'})
        
        return jsonify({
            'valid': True, 
            'message': 'Face detected correctly',
            'bbox': bbox
        })
    except Exception as e:
        return jsonify({'valid': False, 'message': str(e)})

@app.route('/liveness_check', methods=['POST'])
def liveness_check():
    """Simple liveness detection"""
    data = request.get_json()
    images = data.get('images', [])
    
    if len(images) < 3:
        return jsonify({'valid': False, 'message': 'Need more images for liveness check'})
    
    # Check for variation between frames (simple motion detection)
    prev_img = None
    motion_detected = False
    
    for img_data in images[:5]:
        try:
            img_bytes = base64.b64decode(img_data.split(',')[1])
            img = cv2.imdecode(np.frombuffer(img_bytes, np.uint8), cv2.IMREAD_GRAYSCALE)
            
            if prev_img is not None:
                diff = cv2.absdiff(prev_img, img)
                if np.mean(diff) > 10:
                    motion_detected = True
            
            prev_img = img
        except:
            continue
    
    if not motion_detected:
        return jsonify({'valid': False, 'message': 'No motion detected. Please move slightly.'})
    
    return jsonify({'valid': True, 'message': 'Liveness verified'})

if __name__ == '__main__':
    init_db()
    add_sample_students()
    add_sample_attendance()
    add_sample_homework()
    import_csv_data()
    add_missing_students()
    app.run(debug=True, threaded=True, host='0.0.0.0', port=5000)

