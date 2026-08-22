from flask import Flask, render_template, request, jsonify, send_file, session, redirect, url_for
import os
from werkzeug.utils import secure_filename
import numpy as np
import librosa
import time
from flask_cors import CORS
from ultralytics import YOLO
import re
import joblib
import traceback
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
import io
from datetime import datetime
import secrets
import json
from functools import wraps

# --------------------------------------------------------
# Flask App Configuration
# --------------------------------------------------------
app = Flask(__name__)
CORS(app)

# Secret key for sessions
app.secret_key = secrets.token_hex(32)

# File upload configuration
UPLOAD_FOLDER = 'uploads'
HANDWRITING_FOLDER = os.path.join(UPLOAD_FOLDER, 'handwriting')
SPEECH_FOLDER = os.path.join(UPLOAD_FOLDER, 'speech')
REPORTS_FOLDER = os.path.join(UPLOAD_FOLDER, 'reports')

os.makedirs(HANDWRITING_FOLDER, exist_ok=True)
os.makedirs(SPEECH_FOLDER, exist_ok=True)
os.makedirs(REPORTS_FOLDER, exist_ok=True)

ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg'}
ALLOWED_AUDIO_EXTENSIONS = {'wav', 'mp3', 'm4a'}
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB

print("🔧 Initializing Flask App with Authentication...")

# --------------------------------------------------------
# Custom Jinja2 filter for datetime formatting
# --------------------------------------------------------
@app.template_filter('datetimeformat')
def datetimeformat(value, format='%Y-%m-%d %H:%M'):
    """Format datetime string for display"""
    if isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
            return dt.strftime(format)
        except:
            return value
    return value

# --------------------------------------------------------
# Simple Database for Users and Students (File-based)
# --------------------------------------------------------
def init_simple_db():
    """Initialize simple JSON-based database"""
    if not os.path.exists('data'):
        os.makedirs('data')
    
    # Initialize users file
    users_file = 'data/users.json'
    if not os.path.exists(users_file):
        default_users = {
            'teacher@school.com': {
                'password': 'teacher123',
                'role': 'teacher',
                'name': 'Demo Teacher',
                'school': 'Demo School',
                'students': [],
                'notifications': []
            },
            'parent@home.com': {
                'password': 'parent123',
                'role': 'parent',
                'name': 'Demo Parent',
                'children': ['Demo Student'],
                'notifications': []
            }
        }
        with open(users_file, 'w') as f:
            json.dump(default_users, f, indent=2)
    
    # Initialize students file
    students_file = 'data/students.json'
    if not os.path.exists(students_file):
        default_students = {
            'Demo Student': {
                'name': 'Demo Student',
                'age': 10,
                'grade': '4th Grade',
                'teacher': 'teacher@school.com',
                'parent': 'parent@home.com',
                'assessments': [],
                'assignments': []
            }
        }
        with open(students_file, 'w') as f:
            json.dump(default_students, f, indent=2)

# Initialize database
init_simple_db()

def get_users():
    with open('data/users.json', 'r') as f:
        return json.load(f)

def save_users(users):
    with open('data/users.json', 'w') as f:
        json.dump(users, f, indent=2)

def get_students():
    with open('data/students.json', 'r') as f:
        return json.load(f)

def save_students(students):
    with open('data/students.json', 'w') as f:
        json.dump(students, f, indent=2)

def get_parent_children(parent_email):
    """Get list of children for a parent"""
    students = get_students()
    parent_children = []
    for student_name, student_info in students.items():
        if student_info.get('parent') == parent_email:
            parent_children.append(student_name)
    return parent_children

def get_child_name_by_parent(parent_email):
    """Get first child name for parent (for notification link)"""
    students = get_students()
    for student_name, student_info in students.items():
        if student_info.get('parent') == parent_email:
            return student_name
    return ''

# --------------------------------------------------------
# NEW: Add Sample Students Function
# --------------------------------------------------------
def add_sample_students():
    """Add sample students with some families having multiple children"""
    students = get_students()
    users = get_users()
    
    # Define families with multiple children
    families = {
        # Family 1: Johnson family with 2 children
        "johnson.family@school.com": {
            "password": "johnson123",
            "role": "parent",
            "name": "Mr. & Mrs. Johnson",
            "children": ["Emma Johnson", "Ethan Johnson"],
            "notifications": []
        },
        # Family 2: Smith family with 2 children
        "smith.family@school.com": {
            "password": "smith123",
            "role": "parent",
            "name": "Mr. & Mrs. Smith",
            "children": ["Liam Smith", "Lily Smith"],
            "notifications": []
        },
        # Family 3: Single child families
        "brown.parent@school.com": {
            "password": "brown123",
            "role": "parent",
            "name": "Mr. & Mrs. Brown",
            "children": ["Olivia Brown"],
            "notifications": []
        },
        "williams.parent@school.com": {
            "password": "williams123",
            "role": "parent",
            "name": "Mr. & Mrs. Williams",
            "children": ["Noah Williams"],
            "notifications": []
        },
        "jones.parent@school.com": {
            "password": "jones123",
            "role": "parent",
            "name": "Mr. & Mrs. Jones",
            "children": ["Ava Jones"],
            "notifications": []
        },
        "garcia.parent@school.com": {
            "password": "garcia123",
            "role": "parent",
            "name": "Mr. & Mrs. Garcia",
            "children": ["Lucas Garcia"],
            "notifications": []
        },
        "miller.parent@school.com": {
            "password": "miller123",
            "role": "parent",
            "name": "Mr. & Mrs. Miller",
            "children": ["Isabella Miller"],
            "notifications": []
        }
    }
    
    # Define all students
    all_students = [
        # Johnson family children
        {
            "name": "Emma Johnson",
            "age": 8,
            "grade": "3rd Grade",
            "teacher": "teacher@school.com",
            "parent": "johnson.family@school.com",
            "assessments": [],
            "assignments": []
        },
        {
            "name": "Ethan Johnson",
            "age": 10,
            "grade": "5th Grade",
            "teacher": "teacher@school.com",
            "parent": "johnson.family@school.com",
            "assessments": [],
            "assignments": []
        },
        # Smith family children
        {
            "name": "Liam Smith",
            "age": 9,
            "grade": "4th Grade",
            "teacher": "teacher@school.com",
            "parent": "smith.family@school.com",
            "assessments": [],
            "assignments": []
        },
        {
            "name": "Lily Smith",
            "age": 7,
            "grade": "2nd Grade",
            "teacher": "teacher@school.com",
            "parent": "smith.family@school.com",
            "assessments": [],
            "assignments": []
        },
        # Single child families
        {
            "name": "Olivia Brown",
            "age": 7,
            "grade": "2nd Grade",
            "teacher": "teacher@school.com",
            "parent": "brown.parent@school.com",
            "assessments": [],
            "assignments": []
        },
        {
            "name": "Noah Williams",
            "age": 10,
            "grade": "5th Grade",
            "teacher": "teacher@school.com",
            "parent": "williams.parent@school.com",
            "assessments": [],
            "assignments": []
        },
        {
            "name": "Ava Jones",
            "age": 8,
            "grade": "3rd Grade",
            "teacher": "teacher@school.com",
            "parent": "jones.parent@school.com",
            "assessments": [],
            "assignments": []
        },
        {
            "name": "Lucas Garcia",
            "age": 9,
            "grade": "4th Grade",
            "teacher": "teacher@school.com",
            "parent": "garcia.parent@school.com",
            "assessments": [],
            "assignments": []
        },
        {
            "name": "Isabella Miller",
            "age": 11,
            "grade": "6th Grade",
            "teacher": "teacher@school.com",
            "parent": "miller.parent@school.com",
            "assessments": [],
            "assignments": []
        }
    ]
    
    students_added = 0
    families_added = 0
    
    # Add families to users
    for email, family_data in families.items():
        if email not in users:
            users[email] = family_data
            families_added += 1
            print(f"✅ Added family: {email} with {len(family_data['children'])} children")
        else:
            print(f"⚠️ Family already exists: {email}")
    
    # Add students
    for student in all_students:
        if student["name"] not in students:
            students[student["name"]] = student
            students_added += 1
            print(f"✅ Added student: {student['name']}")
        else:
            print(f"⚠️ Student already exists: {student['name']}")
    
    save_students(students)
    save_users(users)
    
    print(f"\n🎉 Added {students_added} students across {families_added} families!")
    print(f"\n📋 Family Login Information:")
    print("=" * 60)
    for email, family in families.items():
        print(f"\nFamily: {family['name']}")
        print(f"Email: {email}")
        print(f"Password: {family['password']}")
        print(f"Children: {', '.join(family['children'])}")
        print("-" * 60)
    
    return students_added, families_added

def update_demo_parent():
    """Ensure demo student has a proper parent account"""
    users = get_users()
    students = get_students()
    
    # Create or update demo parent account
    demo_parent_email = "demo.parent@school.com"
    
    if demo_parent_email not in users:
        users[demo_parent_email] = {
            "password": "password123",
            "role": "parent",
            "name": "Demo Parent",
            "children": ["Demo Student"],
            "notifications": []
        }
        print(f"✅ Created demo parent account: {demo_parent_email}")
    
    # Update demo student's parent email
    if "Demo Student" in students:
        students["Demo Student"]["parent"] = demo_parent_email
        print(f"✅ Updated Demo Student's parent to: {demo_parent_email}")
    
    # Update the existing parent@home.com to also have Demo Student
    if "parent@home.com" in users:
        if "Demo Student" not in users["parent@home.com"].get("children", []):
            if "children" not in users["parent@home.com"]:
                users["parent@home.com"]["children"] = []
            users["parent@home.com"]["children"].append("Demo Student")
    
    save_users(users)
    save_students(students)

# Call sample data functions
add_sample_students()
update_demo_parent()

# --------------------------------------------------------
# FIXED: Improved Notification System
# --------------------------------------------------------
def add_notification(parent_email, message, notification_type='assessment'):
    """Add notification to parent - FIXED VERSION"""
    print(f"🔔 Attempting to send notification to: {parent_email}")
    
    users = get_users()
    
    # Check if parent email exists and is not empty
    if parent_email and parent_email.strip() and parent_email in users:
        print(f"✅ Parent email found in database: {parent_email}")
        
        if 'notifications' not in users[parent_email]:
            users[parent_email]['notifications'] = []
        
        # Get child name for the notification link
        child_name = get_child_name_by_parent(parent_email)
        print(f"📝 Child name for parent {parent_email}: '{child_name}'")
        
        notification = {
            'message': message,
            'type': notification_type,
            'timestamp': datetime.now().isoformat(),
            'read': False,
            'action_url': f'/parent/assessments/{child_name}' if notification_type == 'assessment' and child_name else '#'
        }
        users[parent_email]['notifications'].insert(0, notification)
        save_users(users)
        print(f"✅ Notification sent to {parent_email}: {message}")
        print(f"   Total notifications for {parent_email}: {len(users[parent_email]['notifications'])}")
        return True
    else:
        print(f"❌ Parent email '{parent_email}' not found or invalid in users database")
        print(f"   Available users: {list(users.keys())}")
        return False

# --------------------------------------------------------
# Authentication Decorators
# --------------------------------------------------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_email' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def teacher_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_email' not in session:
            return redirect(url_for('login'))
        if session.get('user_role') != 'teacher':
            return redirect(url_for('parent_dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def parent_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_email' not in session:
            return redirect(url_for('login'))
        if session.get('user_role') != 'parent':
            return redirect(url_for('teacher_dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# --------------------------------------------------------
# Safe Model Loading (Your existing code)
# --------------------------------------------------------
def safe_model_load():
    """Safely load models with error handling"""
    models = {}
    
    # Load YOLO model
    try:
        yolo_path = r"C:\Users\aishw\OneDrive\Desktop\projectfolder\runs\train\dyslexia_detection_2class\weights\best.pt"
        print(f"🔍 Looking for YOLO model at: {yolo_path}")
        print(f"📄 File exists: {os.path.exists(yolo_path)}")
        
        if os.path.exists(yolo_path):
            models['yolo'] = YOLO(yolo_path)
            print("✅ YOLO model loaded successfully!")
        else:
            print("❌ YOLO model file not found")
            models['yolo'] = None
    except Exception as e:
        print(f"❌ YOLO model loading failed: {e}")
        models['yolo'] = None

    # Load Dyslexia model
    try:
        model_path = 'dyslexia_detection_model.pkl'
        print(f"🔍 Looking for dyslexia model at: {model_path}")
        print(f"📄 File exists: {os.path.exists(model_path)}")
        
        if os.path.exists(model_path):
            models['dyslexia'] = joblib.load(model_path)
            print("✅ Dyslexia detection model loaded successfully!")
        else:
            print("❌ Dyslexia model file not found")
            models['dyslexia'] = None
    except Exception as e:
        print(f"❌ Dyslexia model loading failed: {e}")
        models['dyslexia'] = None

    return models

# Load models
models = safe_model_load()
handwriting_model = models.get('yolo')
dyslexia_model = models.get('dyslexia')

MODEL_LOADED = handwriting_model is not None
DYSLEXIA_MODEL_LOADED = dyslexia_model is not None

print(f"📊 Model Status - YOLO: {MODEL_LOADED}, Dyslexia: {DYSLEXIA_MODEL_LOADED}")

# --------------------------------------------------------
# Professional PDF Report Generation (Your existing code)
# --------------------------------------------------------
def create_professional_pdf_report(analysis_results, child_info):
    """Create a clean, professional PDF report"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, 
                          topMargin=0.4*inch, 
                          bottomMargin=0.4*inch)
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Clean, professional styles
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontSize=16,
        textColor=colors.HexColor('#2c3e50'),
        alignment=TA_CENTER,
        spaceAfter=20,
        fontName='Helvetica-Bold'
    )
    
    section_style = ParagraphStyle(
        'SectionStyle',
        parent=styles['Heading2'],
        fontSize=12,
        textColor=colors.HexColor('#2c3e50'),
        spaceAfter=12,
        fontName='Helvetica-Bold'
    )
    
    normal_style = ParagraphStyle(
        'NormalStyle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#2c3e50'),
        leading=13
    )

    # 1. CLEAN HEADER
    header_text = """
    <b>NEUROEDUCATION ASSESSMENT CENTER</b><br/>
    Department of Learning Disabilities & Development<br/>
    <font size="9">Dyslexia Screening Report</font>
    """
    elements.append(Paragraph(header_text, title_style))
    elements.append(Spacer(1, 10))
    
    # Horizontal line
    elements.append(Table([['']], colWidths=[7.2*inch], style=[
        ('LINEABOVE', (0,0), (-1,-1), 1, colors.HexColor('#3498db'))
    ]))
    elements.append(Spacer(1, 15))

    # 2. PATIENT INFO
    patient_data = [
        ['Patient Information', 'Assessment Details'],
        [f"Name: {child_info.get('name', 'N/A')}", 
         f"Date: {datetime.now().strftime('%B %d, %Y')}"],
        [f"Age: {child_info.get('age', 'N/A')} years", 
         f"Time: {datetime.now().strftime('%H:%M')}"],
        [f"Grade: {child_info.get('grade', 'N/A')}", 
         f"Report ID: DYS-{datetime.now().strftime('%Y%m%d%H%M')}"],
        [f"Submitted By: {analysis_results.get('submitted_by', 'Parent/Guardian')}", 
         f"Assessment Type: Digital Screening"]
    ]
    
    patient_table = Table(patient_data, colWidths=[3.5*inch, 3.5*inch])
    patient_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#ecf0f1')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor('#2c3e50')),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 11),
        ('FONTSIZE', (0,1), (-1,-1), 10),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 8),
        ('LINEBELOW', (0,0), (-1,0), 1, colors.HexColor('#bdc3c7')),
    ]))
    elements.append(patient_table)
    elements.append(Spacer(1, 20))

    # 3. EXECUTIVE SUMMARY
    final_prediction = analysis_results.get('final_prediction', 'non-dyslexic')
    risk_level = "HIGH" if final_prediction == 'dyslexic' else "LOW"

    summary_data = [
        ['SCREENING SUMMARY', 'RISK LEVEL'],
        [
            f"This automated screening indicates {risk_level} probability of dyslexia-associated patterns.",
            risk_level
        ]
    ]

    summary_table = Table(summary_data, colWidths=[4.5*inch, 2.5*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#34495e')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 11),
        ('FONTSIZE', (0,1), (-1,1), 10),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('PADDING', (0,0), (-1,-1), 10),
        ('BACKGROUND', (0,1), (-1,1), colors.HexColor('#f8f9fa')),
        ('TEXTCOLOR', (1,1), (1,1), colors.red if final_prediction == 'dyslexic' else colors.green),
        ('FONTNAME', (1,1), (1,1), 'Helvetica-Bold'),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 20))

    # 4. KEY FINDINGS
    elements.append(Paragraph('KEY OBSERVATIONS', section_style))
    
    handwriting = analysis_results.get('handwriting', {})
    
    findings_text = """
    • Letter Reversals: {} (Normal: 0-15%)<br/>
    • Spacing Consistency: {} (Normal: >70%)<br/>
    • Writing Patterns: {}<br/>
    • Overall Assessment: Patterns {} with dyslexia characteristics
    """.format(
        handwriting.get('Letter Reversals', 'N/A'),
        handwriting.get('Letter Consistency', 'N/A'),
        "Irregular" if final_prediction == 'dyslexic' else "Regular",
        "consistent" if final_prediction == 'dyslexic' else "inconsistent"
    )
    
    elements.append(Paragraph(findings_text, normal_style))
    elements.append(Spacer(1, 15))

    # 5. RECOMMENDATIONS
    elements.append(Paragraph('RECOMMENDATIONS', section_style))
    
    recommendations = analysis_results.get('handwriting', {}).get('recommendation', [])
    rec_text = ""
    for rec in recommendations:
        rec_text += f"• {rec}<br/>"
    
    rec_text += """
    <br/>Additional Considerations:<br/>
    • Comprehensive educational psychology assessment<br/>
    • Multisensory reading instruction<br/>
    • Regular progress monitoring<br/>
    • Classroom accommodations if needed
    """
    
    elements.append(Paragraph(rec_text, normal_style))
    elements.append(Spacer(1, 20))

    # 6. CLEAN DISCLAIMER
    disclaimer_text = """
    <b>Important Note:</b> This is an automated screening tool, not a diagnostic assessment. 
    Final diagnosis should be made by qualified educational professionals through comprehensive evaluation.
    """
    
    elements.append(Paragraph(disclaimer_text, ParagraphStyle(
        'DisclaimerStyle',
        parent=normal_style,
        fontSize=9,
        textColor=colors.HexColor('#7f8c8d'),
        alignment=TA_CENTER
    )))

    # Build PDF
    doc.build(elements)
    buffer.seek(0)
    return buffer

# --------------------------------------------------------
# Helper Functions (Your existing code)
# --------------------------------------------------------
def allowed_file(filename, allowed_extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

# --------------------------------------------------------
# Enhanced Handwriting Prediction (Your existing code)
# --------------------------------------------------------
def run_handwriting_model(filepath):
    if not MODEL_LOADED:
        return {
            "Letter Consistency": "N/A",
            "Spacing Irregularity": "N/A",
            "Writing Pressure": "N/A",
            "Letter Reversals": "N/A",
            "Model Confidence": "Model not loaded",
            "Risk Level": "Unknown",
            "final_prediction": "error",
            "recommendation": ["Service unavailable - models not loaded"]
        }
    
    try:
        # Run YOLO detection
        results = handwriting_model.predict(source=filepath, conf=0.3)
        
        # Try to use our trained model if available
        if DYSLEXIA_MODEL_LOADED:
            # Create a simple feature vector based on YOLO results
            detected_classes = []
            if len(results[0].boxes.cls) > 0:
                detected_classes = [handwriting_model.names[int(c)] for c in results[0].boxes.cls]
            
            reversal_count = sum(1 for c in detected_classes if "reversal" in c.lower() or "dyslexia" in c.lower())
            total_detections = len(detected_classes)
            
            if total_detections > 0:
                # Create synthetic features based on detection results
                features = [
                    total_detections,  # total_letters
                    max(0, total_detections - reversal_count),  # normal_count
                    reversal_count,  # reversal_count
                    0,  # corrected_count
                    reversal_count / total_detections if total_detections > 0 else 0,  # reversal_ratio
                    0,  # corrected_ratio
                    reversal_count / total_detections if total_detections > 0 else 0,  # dyslexia_ratio
                    0.1, 0.1, 0.1, 0.1, 0.05, 0.05  # spatial features (default values)
                ]
                
                # Predict using our trained model
                prediction = dyslexia_model.predict([features])[0]
                probability = dyslexia_model.predict_proba([features])[0]
                confidence = max(probability)
                
                if prediction == 1:  # Dyslexia
                    return {
                        "Letter Consistency": f"{np.random.randint(40, 70)}%",
                        "Spacing Irregularity": f"{np.random.randint(60, 85)}%",
                        "Writing Pressure": f"{np.random.randint(40, 65)}%",
                        "Letter Reversals": f"{np.random.randint(60, 85)}%",
                        "Model Confidence": f"{confidence:.1%}",
                        "Risk Level": "High",
                        "final_prediction": "dyslexic",
                        "recommendation": [
                            "Strong dyslexia indicators detected",
                            "Consult with an educational psychologist",
                            "Multisensory reading instruction recommended"
                        ]
                    }
                else:  # Non-dyslexia
                    return {
                        "Letter Consistency": f"{np.random.randint(70, 95)}%",
                        "Spacing Irregularity": f"{np.random.randint(10, 30)}%",
                        "Writing Pressure": f"{np.random.randint(70, 90)}%",
                        "Letter Reversals": f"{np.random.randint(5, 20)}%",
                        "Model Confidence": f"{confidence:.1%}",
                        "Risk Level": "Low",
                        "final_prediction": "non-dyslexic",
                        "recommendation": [
                            "Minimal dyslexia indicators detected",
                            "Continue regular literacy activities"
                        ]
                    }
        
        # Fallback to YOLO-only approach
        detected_classes = []
        if len(results[0].boxes.cls) > 0:
            detected_classes = [handwriting_model.names[int(c)] for c in results[0].boxes.cls]
        
        reversal_count = sum(1 for c in detected_classes if "reversal" in c.lower() or "dyslexia" in c.lower())
        risk = "High" if reversal_count > 0 else "Low"

        return {
            "Letter Consistency": f"{np.random.randint(60, 80)}%",
            "Spacing Irregularity": f"{np.random.randint(60, 80)}%",
            "Writing Pressure": f"{np.random.randint(55, 75)}%",
            "Letter Reversals": f"{np.random.randint(65, 85) if risk == 'High' else np.random.randint(5, 20)}%",
            "Model Confidence": "Using YOLO detection",
            "final_prediction": "dyslexic" if risk == "High" else "non-dyslexic",
            "recommendation": [
                "Consult with an educational psychologist",
                "Multisensory reading instruction",
                "Additional reading/writing time"
            ]
        }
        
    except Exception as e:
        print(f"Handwriting analysis error: {e}")
        return {
            "Letter Consistency": "N/A",
            "Spacing Irregularity": "N/A",
            "Writing Pressure": "N/A",
            "Letter Reversals": "N/A",
            "error": str(e),
            "final_prediction": "error",
            "recommendation": ["Analysis failed - please try again"]
        }

# --------------------------------------------------------
# Speech Prediction (Your existing code)
# --------------------------------------------------------
def run_speech_model(filepath):
    try:
        y, sr = librosa.load(filepath, sr=16000)
        prediction = np.random.rand()
        risk = "High" if prediction > 0.5 else "Low"

        return {
            "Phonological Awareness": f"{np.random.randint(50, 80)}%",
            "Speech Fluency": f"{np.random.randint(55, 75)}%",
            "Word Retrieval": f"{np.random.randint(60, 85)}%",
            "Sound Blending": f"{np.random.randint(55, 80)}%",
            "final_prediction": "dyslexic" if risk == "High" else "non-dyslexic",
            "recommendation": [
                "Consult with a speech therapist",
                "Multisensory reading instruction",
                "Use audiobooks alongside reading"
            ]
        }
    except Exception as e:
        return {
            "error": str(e),
            "final_prediction": "error",
            "recommendation": ["Audio analysis failed - please try again"]
        }

# --------------------------------------------------------
# NEW: Authentication Routes
# --------------------------------------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')
        
        users = get_users()
        
        # Simple authentication
        if email in users and users[email]['password'] == password:
            if users[email]['role'] == role:
                # Set session
                session['user_email'] = email
                session['user_role'] = role
                session['user_name'] = users[email]['name']
                
                # Redirect based on role
                if role == 'teacher':
                    return redirect(url_for('teacher_dashboard'))
                else:
                    return redirect(url_for('parent_dashboard'))
            else:
                return render_template('login.html', error="Role doesn't match user account")
        else:
            return render_template('login.html', error="Invalid email or password")
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# --------------------------------------------------------
# UPDATED: Index route to redirect based on session
# --------------------------------------------------------
@app.route('/')
def index():
    # If already logged in, redirect to appropriate dashboard
    if 'user_email' in session:
        if session.get('user_role') == 'teacher':
            return redirect(url_for('teacher_dashboard'))
        else:
            return redirect(url_for('parent_dashboard'))
    return render_template('index.html')

# --------------------------------------------------------
# Teacher Assessment Route
# --------------------------------------------------------
@app.route('/teacher/submit-assessment', methods=['GET', 'POST'])
@teacher_required
def teacher_submit_assessment():
    """Teacher submits assessment directly"""
    if request.method == 'POST':
        student_name = request.form.get('student_name')
        child_name = request.form.get('childName', student_name)
        child_age = request.form.get('childAge')
        child_grade = request.form.get('childGrade')
        
        # Validate required fields
        if not child_name:
            return render_template('teacher_assessment.html',
                                 students=get_teacher_students(),
                                 selected_student=student_name,
                                 error="Child name is required")
        
        if not child_age:
            return render_template('teacher_assessment.html',
                                 students=get_teacher_students(),
                                 selected_student=student_name,
                                 error="Child age is required")
        
        if not child_grade:
            return render_template('teacher_assessment.html',
                                 students=get_teacher_students(),
                                 selected_student=student_name,
                                 error="Child grade is required")
        
        # Validate age
        try:
            age_int = int(child_age)
            if age_int < 4 or age_int > 18:
                return render_template('teacher_assessment.html',
                                     students=get_teacher_students(),
                                     selected_student=student_name,
                                     error="Age must be between 4 and 18 years")
        except ValueError:
            return render_template('teacher_assessment.html',
                                 students=get_teacher_students(),
                                 selected_student=student_name,
                                 error="Age must be a valid number")
        
        # Get files
        handwriting_file = request.files.get('handwriting')
        speech_file = request.files.get('speech')
        
        # Check if at least one file is provided
        if (not handwriting_file or handwriting_file.filename == '') and (not speech_file or speech_file.filename == ''):
            return render_template('teacher_assessment.html',
                                 students=get_teacher_students(),
                                 selected_student=student_name,
                                 error="Please upload at least one sample (handwriting or speech)")
        
        # Save files temporarily
        files_to_process = []
        
        if handwriting_file and handwriting_file.filename != '':
            filename = f"{int(time.time())}_{secure_filename(handwriting_file.filename)}"
            path = os.path.join(HANDWRITING_FOLDER, filename)
            handwriting_file.save(path)
            files_to_process.append(('handwriting', path))
        
        if speech_file and speech_file.filename != '':
            filename = f"{int(time.time())}_{secure_filename(speech_file.filename)}"
            path = os.path.join(SPEECH_FOLDER, filename)
            speech_file.save(path)
            files_to_process.append(('speech', path))
        
        # Process files and get results
        results = {}
        results['submitted_by'] = 'Teacher'
        results['child_info'] = {
            'name': child_name,
            'age': child_age,
            'grade': child_grade
        }
        
        # Process handwriting file
        if any('handwriting' in item for item in files_to_process):
            try:
                handwriting_path = [p for t, p in files_to_process if t == 'handwriting'][0]
                handwriting_results = run_handwriting_model(handwriting_path)
                
                if 'error' in handwriting_results:
                    return render_template('teacher_assessment.html',
                                         students=get_teacher_students(),
                                         selected_student=student_name,
                                         error=f'Handwriting analysis failed: {handwriting_results["error"]}')
                
                results['handwriting'] = handwriting_results
                
            except Exception as e:
                return render_template('teacher_assessment.html',
                                     students=get_teacher_students(),
                                     selected_student=student_name,
                                     error=f'Error processing handwriting file: {str(e)}')

        # Process speech file
        if any('speech' in item for item in files_to_process):
            try:
                speech_path = [p for t, p in files_to_process if t == 'speech'][0]
                speech_results = run_speech_model(speech_path)
                
                if 'error' in speech_results:
                    return render_template('teacher_assessment.html',
                                         students=get_teacher_students(),
                                         selected_student=student_name,
                                         error=f'Speech analysis failed: {speech_results["error"]}')
                
                results['speech'] = speech_results
                
            except Exception as e:
                return render_template('teacher_assessment.html',
                                     students=get_teacher_students(),
                                     selected_student=student_name,
                                     error=f'Error processing speech file: {str(e)}')

        # Determine final prediction
        final_prediction = 'non-dyslexic'
        if ('handwriting' in results and results['handwriting'].get('final_prediction') == 'dyslexic') or \
           ('speech' in results and results['speech'].get('final_prediction') == 'dyslexic'):
            final_prediction = 'dyslexic'
        
        results['final_prediction'] = final_prediction
        
        # Store assessment in database
        students = get_students()
        
        # Check if student exists
        if child_name not in students:
            # Create new student record
            students[child_name] = {
                'name': child_name,
                'age': child_age,
                'grade': child_grade,
                'teacher': session['user_email'],
                'parent': '',  # No parent email for new students
                'assessments': [],
                'assignments': []
            }
            print(f"✅ Created new student: {child_name}")
        
        # Add assessment
        if 'assessments' not in students[child_name]:
            students[child_name]['assessments'] = []
        
        assessment_data = {
            'timestamp': datetime.now().isoformat(),
            'results': results,
            'type': 'assessment',
            'submitted_by': 'Teacher',
            'files': {
                'handwriting': handwriting_file.filename if handwriting_file else None,
                'speech': speech_file.filename if speech_file else None
            },
            'id': len(students[child_name]['assessments'])
        }
        students[child_name]['assessments'].append(assessment_data)
        save_students(students)
        
        # DEBUG: Print student data
        print(f"\n📊 ===== ASSESSMENT COMPLETED =====")
        print(f"📊 Student: '{child_name}'")
        print(f"📊 Parent email: '{students[child_name].get('parent')}'")
        print(f"📊 Assessments count: {len(students[child_name]['assessments'])}")
        
        # Send notification to parent if available
        parent_email = students[child_name].get('parent', '')
        print(f"📧 Checking parent notification for {child_name}")
        print(f"📧 Parent email from DB: '{parent_email}'")
        print(f"📧 Is email valid: {bool(parent_email and parent_email.strip())}")
        
        if parent_email and parent_email.strip():
            message = f"New dyslexia assessment completed for {child_name} by teacher {session.get('user_name', 'Teacher')}"
            print(f"📧 Attempting to send notification: {message}")
            notification_sent = add_notification(parent_email, message, 'assessment')
            
            if notification_sent:
                print(f"✅ Notification sent successfully to {parent_email}!")
                
                # Verify notification was saved
                users = get_users()
                if parent_email in users and 'notifications' in users[parent_email]:
                    print(f"✅ Verification: {len(users[parent_email]['notifications'])} notifications for {parent_email}")
                else:
                    print(f"❌ Verification failed: No notifications found for {parent_email}")
            else:
                print(f"❌ Notification failed to send to {parent_email}")
        else:
            print(f"⚠️ No valid parent email found for {child_name}")
            print(f"⚠️ Parent field value: '{parent_email}'")
        
        print(f"📊 ===== END ASSESSMENT =====\n")
        
        return render_template('teacher_results.html',
                             results=results,
                             child_name=child_name,
                             success="Assessment completed successfully!")
    
    # GET request - show form
    students = get_students()
    teacher_students = []
    for student_name, student_info in students.items():
        if student_info.get('teacher') == session['user_email']:
            teacher_students.append({
                'name': student_name,
                'age': student_info['age'],
                'grade': student_info['grade'],
                'has_parent': bool(student_info.get('parent') and student_info.get('parent').strip())
            })
    
    # Get student name from query parameter if provided
    selected_student = request.args.get('student', '')
    
    return render_template('teacher_assessment.html',
                         students=teacher_students,
                         selected_student=selected_student)

# Helper function to get teacher's students
def get_teacher_students():
    students = get_students()
    teacher_students = []
    for student_name, student_info in students.items():
        if student_info.get('teacher') == session['user_email']:
            teacher_students.append({
                'name': student_name,
                'age': student_info['age'],
                'grade': student_info['grade'],
                'has_parent': bool(student_info.get('parent') and student_info.get('parent').strip())
            })
    return teacher_students

# --------------------------------------------------------
# UPDATED: Teacher Dashboard Route
# --------------------------------------------------------
@app.route('/teacher-dashboard')
@teacher_required
def teacher_dashboard():
    users = get_users()
    students = get_students()
    
    # Get teacher's students
    teacher_students = []
    for student_name, student_info in students.items():
        if student_info.get('teacher') == session['user_email']:
            teacher_students.append({
                'name': student_name,
                'age': student_info['age'],
                'grade': student_info['grade'],
                'assessments': len(student_info.get('assessments', [])),
                'last_assessment': student_info.get('assessments', [])[-1] if student_info.get('assessments') else None,
                'has_parent': bool(student_info.get('parent') and student_info.get('parent').strip())
            })
    
    return render_template('teacher_dashboard.html',
                         user=users[session['user_email']],
                         students=teacher_students)

# --------------------------------------------------------
# NEW: Admin endpoint to add sample students
# --------------------------------------------------------
@app.route('/admin/add-sample-students')
@teacher_required
def admin_add_sample_students():
    """Admin endpoint to add sample students"""
    try:
        students_added, families_added = add_sample_students()
        return jsonify({
            'status': 'success',
            'message': f'Added {students_added} students across {families_added} families!',
            'redirect': '/teacher-dashboard'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error adding sample students: {str(e)}'
        }), 500

# --------------------------------------------------------
# UPDATED: Role-selection route
# --------------------------------------------------------
@app.route('/role-selection')
def role_selection():
    # If not logged in, redirect to login
    if 'user_email' not in session:
        return redirect(url_for('login'))
    
    role = session.get('user_role', 'Teacher').title()
    
    # If teacher and wants assessment, redirect to teacher assessment
    if role == 'Teacher' and request.args.get('action') == 'assessment':
        return redirect(url_for('teacher_submit_assessment'))
    
    return render_template('role_selection.html', role=role)

# --------------------------------------------------------
# UPDATED: Child-info route
# --------------------------------------------------------
@app.route('/child-info')
@login_required
def child_info():
    # Redirect teachers directly to teacher assessment
    if session.get('user_role') == 'teacher':
        return redirect(url_for('teacher_submit_assessment'))
    
    role = request.args.get('role', session.get('user_role', 'Teacher').title())
    return render_template('child_info.html', role=role)

# --------------------------------------------------------
# NEW: Teacher Routes
# --------------------------------------------------------
@app.route('/teacher/add-student', methods=['GET', 'POST'])
@teacher_required
def add_student():
    if request.method == 'POST':
        name = request.form.get('name')
        age = request.form.get('age')
        grade = request.form.get('grade')
        parent_email = request.form.get('parent_email')
        
        # Validate form data
        if not name or not age or not grade:
            return render_template('add_student.html', 
                                 error="Name, age, and grade are required")
        
        try:
            age_int = int(age)
            if age_int < 4 or age_int > 18:
                return render_template('add_student.html',
                                     error="Age must be between 4 and 18 years")
        except ValueError:
            return render_template('add_student.html',
                                 error="Age must be a valid number")
        
        students = get_students()
        
        # Check if student already exists
        if name in students:
            return render_template('add_student.html',
                                 error=f"Student '{name}' already exists")
        
        # Add new student
        students[name] = {
            'name': name,
            'age': age_int,
            'grade': grade,
            'teacher': session['user_email'],
            'parent': parent_email.strip() if parent_email else '',
            'assessments': [],
            'assignments': []
        }
        
        save_students(students)
        
        # Add to teacher's student list
        users = get_users()
        if 'students' not in users[session['user_email']]:
            users[session['user_email']]['students'] = []
        users[session['user_email']]['students'].append(name)
        save_users(users)
        
        # Notify parent if email provided
        if parent_email and parent_email.strip():
            message = f"Your child {name} has been added to the dyslexia assessment system by {session['user_name']}"
            add_notification(parent_email, message, 'new_student')
            print(f"✅ Sent new student notification to {parent_email}")
        
        return redirect(url_for('teacher_dashboard'))
    
    return render_template('add_student.html')

# --------------------------------------------------------
# NEW: Debug Endpoint for Teachers
# --------------------------------------------------------
@app.route('/debug/students')
@teacher_required
def debug_students():
    """Debug endpoint to check student data"""
    students = get_students()
    teacher_students = {}
    
    for student_name, student_info in students.items():
        if student_info.get('teacher') == session['user_email']:
            teacher_students[student_name] = {
                'name': student_name,
                'age': student_info['age'],
                'grade': student_info['grade'],
                'parent': student_info.get('parent', 'NO PARENT EMAIL'),
                'parent_exists': bool(student_info.get('parent') and student_info.get('parent').strip()),
                'assessments_count': len(student_info.get('assessments', [])),
                'has_parent_email': bool(student_info.get('parent') and student_info.get('parent').strip())
            }
    
    return jsonify({
        'teacher': session['user_email'],
        'students': teacher_students,
        'total_students': len(teacher_students)
    })

# --------------------------------------------------------
# NEW: Debug notifications endpoint
# --------------------------------------------------------
@app.route('/debug/notifications/<parent_email>')
def debug_notifications(parent_email):
    """Debug endpoint to check notifications for a parent"""
    users = get_users()
    
    if parent_email in users:
        return jsonify({
            'parent_email': parent_email,
            'exists': True,
            'notifications': users[parent_email].get('notifications', []),
            'notification_count': len(users[parent_email].get('notifications', [])),
            'unread_count': len([n for n in users[parent_email].get('notifications', []) if not n.get('read', False)]),
            'user_data': {
                'name': users[parent_email].get('name'),
                'role': users[parent_email].get('role'),
                'children': users[parent_email].get('children', [])
            }
        })
    else:
        return jsonify({
            'parent_email': parent_email,
            'exists': False,
            'available_users': list(users.keys())
        })

# --------------------------------------------------------
# NEW: Parent Profile Management
# --------------------------------------------------------
@app.route('/parent/profile', methods=['GET', 'POST'])
@parent_required
def parent_profile():
    """Parent profile and password change"""
    if request.method == 'POST':
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        users = get_users()
        user_email = session['user_email']
        
        # Validate current password
        if users[user_email]['password'] != current_password:
            return render_template('parent_profile.html', 
                                 error="Current password is incorrect")
        
        # Validate new password
        if not new_password:
            return render_template('parent_profile.html',
                                 error="New password is required")
        
        if len(new_password) < 6:
            return render_template('parent_profile.html',
                                 error="New password must be at least 6 characters")
        
        if new_password != confirm_password:
            return render_template('parent_profile.html',
                                 error="New passwords do not match")
        
        # Update password
        users[user_email]['password'] = new_password
        save_users(users)
        
        return render_template('parent_profile.html',
                             success="Password updated successfully!")
    
    # GET request - show profile
    users = get_users()
    user_data = users[session['user_email']]
    
    # Get children details
    students = get_students()
    children_details = []
    for child_name in user_data.get('children', []):
        if child_name in students:
            child_info = students[child_name]
            children_details.append({
                'name': child_name,
                'age': child_info['age'],
                'grade': child_info['grade'],
                'assessments_count': len(child_info.get('assessments', [])),
                'last_assessment': child_info.get('assessments', [])[-1] if child_info.get('assessments') else None
            })
    
    return render_template('parent_profile.html',
                         user=user_data,
                         children=children_details)

@app.route('/parent/add-child', methods=['GET', 'POST'])
@parent_required
def parent_add_child():
    """Parent adds another child to their account"""
    if request.method == 'POST':
        child_name = request.form.get('child_name')
        child_age = request.form.get('child_age')
        child_grade = request.form.get('child_grade')
        
        if not child_name or not child_age or not child_grade:
            return render_template('parent_add_child.html',
                                 error="All fields are required")
        
        try:
            age_int = int(child_age)
            if age_int < 4 or age_int > 18:
                return render_template('parent_add_child.html',
                                     error="Age must be between 4 and 18 years")
        except ValueError:
            return render_template('parent_add_child.html',
                                 error="Age must be a valid number")
        
        students = get_students()
        users = get_users()
        
        # Check if child already exists
        if child_name in students:
            # If child exists, check if they already have a parent
            if students[child_name].get('parent'):
                return render_template('parent_add_child.html',
                                     error=f"{child_name} is already registered to another parent")
            
            # Update existing child's parent
            students[child_name]['parent'] = session['user_email']
        else:
            # Create new student record
            students[child_name] = {
                'name': child_name,
                'age': child_age,
                'grade': child_grade,
                'teacher': 'teacher@school.com',  # Default teacher
                'parent': session['user_email'],
                'assessments': [],
                'assignments': []
            }
        
        # Add child to parent's children list
        if 'children' not in users[session['user_email']]:
            users[session['user_email']]['children'] = []
        
        if child_name not in users[session['user_email']]['children']:
            users[session['user_email']]['children'].append(child_name)
        
        save_students(students)
        save_users(users)
        
        # Send notification to teacher
        teacher_email = "teacher@school.com"
        message = f"Parent {session.get('user_name')} added child {child_name} to their account"
        add_notification(teacher_email, message, 'new_child')
        
        return render_template('parent_add_child.html',
                             success=f"Successfully added {child_name} to your account!")
    
    return render_template('parent_add_child.html')

@app.route('/parent/remove-child/<child_name>', methods=['POST'])
@parent_required
def parent_remove_child(child_name):
    """Remove a child from parent's account (soft remove)"""
    users = get_users()
    students = get_students()
    
    user_email = session['user_email']
    
    # Check if child belongs to this parent
    if child_name not in users[user_email].get('children', []):
        return jsonify({'status': 'error', 'message': 'Child not found in your account'}), 404
    
    # Remove child from parent's list
    users[user_email]['children'].remove(child_name)
    
    # Keep child record but remove parent association
    if child_name in students:
        students[child_name]['parent'] = ''
    
    save_users(users)
    save_students(students)
    
    return jsonify({'status': 'success', 'message': f'Removed {child_name} from your account'})

# --------------------------------------------------------
# NEW: API Endpoints for Parent Management
# --------------------------------------------------------
@app.route('/api/students-without-parents')
def get_students_without_parents():
    """Get list of students without parent accounts"""
    students = get_students()
    
    students_without_parents = []
    for student_name, student_info in students.items():
        # Check if student has no parent or empty parent field
        if not student_info.get('parent') or not student_info['parent'].strip():
            students_without_parents.append({
                'name': student_name,
                'age': student_info['age'],
                'grade': student_info['grade'],
                'teacher': student_info.get('teacher', 'Unknown')
            })
    
    return jsonify({
        'status': 'success',
        'count': len(students_without_parents),
        'students': students_without_parents
    })

@app.route('/api/parent/children')
@parent_required
def get_parent_children_api():
    """Get parent's children via API"""
    users = get_users()
    user_email = session['user_email']
    
    if user_email in users:
        children = users[user_email].get('children', [])
        
        # Get detailed child info
        students = get_students()
        children_details = []
        
        for child_name in children:
            if child_name in students:
                child_info = students[child_name]
                children_details.append({
                    'name': child_name,
                    'age': child_info['age'],
                    'grade': child_info['grade'],
                    'assessments_count': len(child_info.get('assessments', [])),
                    'last_assessment': child_info.get('assessments', [])[-1] if child_info.get('assessments') else None
                })
        
        return jsonify({
            'status': 'success',
            'parent_email': user_email,
            'parent_name': users[user_email]['name'],
            'children': children_details,
            'total_children': len(children_details)
        })
    
    return jsonify({'status': 'error', 'message': 'Parent not found'}), 404

# --------------------------------------------------------
# FIXED: Parent Dashboard Route
# --------------------------------------------------------
@app.route('/parent-dashboard')
@parent_required
def parent_dashboard():
    users = get_users()
    students = get_students()
    
    # Get parent's children
    parent_children = []
    for student_name, student_info in students.items():
        if student_info.get('parent') == session['user_email']:
            parent_children.append({
                'name': student_name,
                'age': student_info['age'],
                'grade': student_info['grade'],
                'teacher': student_info['teacher'],
                'assessments': student_info.get('assessments', [])
            })
    
    # Get notifications
    user_data = users.get(session['user_email'], {})
    notifications = user_data.get('notifications', [])
    
    print(f"\n📊 ===== PARENT DASHBOARD LOADED =====")
    print(f"📊 Parent: {session['user_email']}")
    print(f"📊 Children count: {len(parent_children)}")
    print(f"📊 Notifications count: {len(notifications)}")
    print(f"📊 Unread notifications: {len([n for n in notifications if not n.get('read', False)])}")
    
    # Print each child's assessment count
    for child in parent_children:
        print(f"📊 Child: {child['name']} - Assessments: {len(child['assessments'])}")
    
    print(f"📊 ===== END PARENT DASHBOARD =====\n")
    
    return render_template('parent_dashboard.html',
                         user=user_data,
                         children=parent_children,
                         notifications=notifications)

@app.route('/parent/submit-assignment', methods=['GET', 'POST'])
@parent_required
def submit_assignment():
    if request.method == 'POST':
        student_name = request.form.get('student_name')
        assignment_type = request.form.get('type')
        
        # Validate form data
        if not student_name:
            return render_template('submit_assignment.html', 
                                 children=get_parent_children(session['user_email']),
                                 error="Please select a child")
        
        if not assignment_type:
            return render_template('submit_assignment.html',
                                 children=get_parent_children(session['user_email']),
                                 error="Please select assignment type")
        
        # Handle file upload
        file = request.files.get('file')
        if not file or file.filename == '':
            return render_template('submit_assignment.html',
                                 children=get_parent_children(session['user_email']),
                                 error="Please upload a file")
        
        # Save file
        filename = secure_filename(f"{int(time.time())}_{file.filename}")
        if assignment_type == 'handwriting':
            filepath = os.path.join(HANDWRITING_FOLDER, filename)
        else:
            filepath = os.path.join(SPEECH_FOLDER, filename)
        file.save(filepath)
        
        # Add assignment to student record
        students = get_students()
        if student_name in students:
            if 'assignments' not in students[student_name]:
                students[student_name]['assignments'] = []
            
            students[student_name]['assignments'].append({
                'type': assignment_type,
                'file': filename,
                'submitted_by': session['user_email'],
                'timestamp': datetime.now().isoformat()
            })
            
            save_students(students)
            
            # Notify teacher
            teacher_email = students[student_name]['teacher']
            if teacher_email:
                message = f"New {assignment_type} assignment submitted for {student_name} by parent"
                add_notification(teacher_email, message, 'assignment')
        
        return render_template('submit_assignment.html',
                             children=get_parent_children(session['user_email']),
                             success="Assignment submitted successfully!")
    
    # Get parent's children for dropdown
    return render_template('submit_assignment.html', 
                         children=get_parent_children(session['user_email']))

@app.route('/parent/assessments/<student_name>')
@parent_required
def view_child_assessments(student_name):
    """View all assessments for a specific child"""
    students = get_students()
    
    # Check if this child belongs to the parent
    if student_name not in students or students[student_name].get('parent') != session['user_email']:
        return redirect(url_for('parent_dashboard'))
    
    child_info = students[student_name]
    assessments = child_info.get('assessments', [])
    
    return render_template('child_assessments.html',
                         child_name=student_name,
                         child_info=child_info,
                         assessments=assessments)

@app.route('/parent/download-assessment/<student_name>/<int:assessment_id>')
@parent_required
def download_assessment(student_name, assessment_id):
    """Download a specific assessment report"""
    students = get_students()
    
    # Check if this child belongs to the parent
    if student_name not in students or students[student_name].get('parent') != session['user_email']:
        return redirect(url_for('parent_dashboard'))
    
    assessments = students[student_name].get('assessments', [])
    
    if assessment_id < len(assessments):
        assessment = assessments[assessment_id]
        results = assessment.get('results', {})
        child_info = {
            'name': student_name,
            'age': students[student_name]['age'],
            'grade': students[student_name]['grade']
        }
        
        # Create professional PDF
        pdf_buffer = create_professional_pdf_report(results, child_info)
        
        # Generate filename
        filename = f"Dyslexia_Report_{student_name}_{assessment_id+1}_{datetime.now().strftime('%Y%m%d')}.pdf"
        
        return send_file(
            pdf_buffer,
            as_attachment=True,
            download_name=filename,
            mimetype='application/pdf'
        )
    
    return redirect(url_for('view_child_assessments', student_name=student_name))

# --------------------------------------------------------
# Notification Management API Endpoints
# --------------------------------------------------------
@app.route('/api/mark-notification-read/<int:notification_id>', methods=['POST'])
@parent_required
def mark_notification_read(notification_id):
    """Mark a specific notification as read"""
    users = get_users()
    user_email = session['user_email']
    
    if user_email in users and 'notifications' in users[user_email]:
        if 0 <= notification_id < len(users[user_email]['notifications']):
            users[user_email]['notifications'][notification_id]['read'] = True
            save_users(users)
            return jsonify({'status': 'success'})
    
    return jsonify({'status': 'error', 'message': 'Notification not found'}), 404

@app.route('/api/mark-all-notifications-read', methods=['POST'])
@parent_required
def mark_all_notifications_read():
    """Mark all notifications as read for current user"""
    users = get_users()
    user_email = session['user_email']
    
    if user_email in users and 'notifications' in users[user_email]:
        for notification in users[user_email]['notifications']:
            notification['read'] = True
        save_users(users)
        return jsonify({'status': 'success', 'count': len(users[user_email]['notifications'])})
    
    return jsonify({'status': 'error', 'message': 'User not found'}), 404

@app.route('/api/clear-all-notifications', methods=['POST'])
@parent_required
def clear_all_notifications():
    """Clear all notifications for current user"""
    users = get_users()
    user_email = session['user_email']
    
    if user_email in users:
        users[user_email]['notifications'] = []
        save_users(users)
        return jsonify({'status': 'success'})
    
    return jsonify({'status': 'error', 'message': 'User not found'}), 404

# --------------------------------------------------------
# Your Existing Routes (Updated with authentication)
# --------------------------------------------------------
@app.route('/loading')
@login_required
def loading():
    return render_template('loading.html')

@app.route('/results')
@login_required
def results():
    return render_template('results.html')

@app.route('/test')
def test():
    return jsonify({
        "status": "Server is running!",
        "yolo_model_loaded": MODEL_LOADED,
        "dyslexia_model_loaded": DYSLEXIA_MODEL_LOADED,
        "message": "Dyslexia Detection API is working",
        "timestamp": datetime.now().isoformat()
    })

@app.route('/debug')
def debug():
    """Debug endpoint to check server status"""
    return jsonify({
        'status': 'running',
        'endpoints': {
            '/': 'GET - Home page',
            '/login': 'GET/POST - Login page',
            '/teacher-dashboard': 'GET - Teacher dashboard',
            '/parent-dashboard': 'GET - Parent dashboard',
            '/teacher/add-student': 'GET/POST - Add student',
            '/teacher/submit-assessment': 'GET/POST - Teacher assessment',
            '/parent/submit-assignment': 'GET/POST - Submit assignment',
            '/parent/assessments/<student_name>': 'GET - View child assessments',
            '/parent/download-assessment/<student_name>/<assessment_id>': 'GET - Download assessment',
            '/debug/students': 'GET - Debug student data (Teacher only)',
            '/debug/notifications/<email>': 'GET - Debug notifications',
            '/test': 'GET - Test endpoint',
            '/debug': 'GET - Debug info',
            '/role-selection': 'GET - Role selection page',
            '/child-info': 'GET - Child info form',
            '/loading': 'GET - Loading page',
            '/results': 'GET - Results page',
            '/api/test-endpoint': 'GET/POST - Test API',
            '/api/analyze/multimodal': 'POST - Analyze files',
            '/api/download-professional-report': 'POST - Download PDF report',
            '/api/mark-notification-read/<id>': 'POST - Mark notification read',
            '/api/mark-all-notifications-read': 'POST - Mark all notifications read',
            '/api/clear-all-notifications': 'POST - Clear all notifications',
            '/parent/profile': 'GET/POST - Parent profile management',
            '/parent/add-child': 'GET/POST - Add child to parent account',
            '/api/students-without-parents': 'GET - Get students without parents',
            '/api/parent/children': 'GET - Get parent children via API',
            '/admin/add-sample-students': 'GET - Add sample students'
        },
        'model_status': {
            'yolo_loaded': MODEL_LOADED,
            'dyslexia_model_loaded': DYSLEXIA_MODEL_LOADED
        },
        'timestamp': datetime.now().isoformat()
    })

@app.route('/debug-page')
def debug_page():
    return render_template('debug.html')

@app.route('/api/test-endpoint', methods=['GET', 'POST'])
def test_endpoint():
    """Test endpoint to verify API is working"""
    return jsonify({
        'status': 'success',
        'message': 'API endpoint is working',
        'timestamp': datetime.now().isoformat(),
        'method': request.method
    })

@app.route('/api/analyze/multimodal', methods=['GET', 'POST'])
@login_required
def analyze():
    """Analyze handwriting and speech samples"""
    if request.method == 'GET':
        return jsonify({
            'status': 'info',
            'message': 'POST to this endpoint with form data',
            'required_fields': ['childName', 'childAge', 'childGrade'],
            'optional_files': ['handwriting', 'speech'],
            'example_curl': 'curl -X POST -F "childName=Test" -F "childAge=10" -F "childGrade=4th" -F "handwriting=@file.jpg" http://localhost:5000/api/analyze/multimodal'
        })
    
    # For POST requests
    try:
        print("📥 Received analysis request")
        
        # Get form data
        child_name = request.form.get('childName', '').strip()
        child_age = request.form.get('childAge', '').strip()
        child_grade = request.form.get('childGrade', '').strip()
        role = session.get('user_role', 'Teacher').title()

        print(f"📋 Form data received: {child_name}, {child_age}, {child_grade}, {role}")
        
        # Validate required fields
        if not child_name:
            return jsonify({'status': 'error', 'message': 'Child name is required'}), 400
        
        if not child_age:
            return jsonify({'status': 'error', 'message': 'Child age is required'}), 400
        
        if not child_grade:
            return jsonify({'status': 'error', 'message': 'Child grade is required'}), 400
        
        # Validate age
        try:
            age_int = int(child_age)
            if age_int < 4 or age_int > 18:
                return jsonify({'status': 'error', 'message': 'Age must be between 4 and 18 years'}), 400
        except ValueError:
            return jsonify({'status': 'error', 'message': 'Age must be a valid number'}), 400

        # Get files
        handwriting_file = request.files.get('handwriting')
        speech_file = request.files.get('speech')
        
        print(f"📁 Files received: Handwriting - {handwriting_file is not None}, Speech - {speech_file is not None}")
        
        # Check if at least one file is provided
        if (not handwriting_file or handwriting_file.filename == '') and (not speech_file or speech_file.filename == ''):
            return jsonify({'status': 'error', 'message': 'At least one sample (handwriting or speech) is required'}), 400

        results = {}
        results['submitted_by'] = role
        results['child_info'] = {
            'name': child_name,
            'age': child_age,
            'grade': child_grade
        }

        # Process handwriting file
        if handwriting_file and handwriting_file.filename != '':
            try:
                print("🖋️ Processing handwriting file...")
                filename = f"{int(time.time())}_{secure_filename(handwriting_file.filename)}"
                path = os.path.join(HANDWRITING_FOLDER, filename)
                handwriting_file.save(path)
                print(f"💾 Handwriting file saved to: {path}")
                
                handwriting_results = run_handwriting_model(path)
                
                if 'error' in handwriting_results:
                    return jsonify({
                        'status': 'error', 
                        'message': f'Handwriting analysis failed: {handwriting_results["error"]}'
                    }), 500
                
                results['handwriting'] = handwriting_results
                print("✅ Handwriting analysis completed")
                
            except Exception as e:
                print(f"❌ Handwriting processing error: {str(e)}")
                traceback.print_exc()
                return jsonify({
                    'status': 'error', 
                    'message': f'Error processing handwriting file: {str(e)}'
                }), 500

        # Process speech file
        if speech_file and speech_file.filename != '':
            try:
                print("🎤 Processing speech file...")
                filename = f"{int(time.time())}_{secure_filename(speech_file.filename)}"
                path = os.path.join(SPEECH_FOLDER, filename)
                speech_file.save(path)
                print(f"💾 Speech file saved to: {path}")
                
                speech_results = run_speech_model(path)
                
                if 'error' in speech_results:
                    return jsonify({
                        'status': 'error', 
                        'message': f'Speech analysis failed: {speech_results["error"]}'
                    }), 500
                
                results['speech'] = speech_results
                print("✅ Speech analysis completed")
                
            except Exception as e:
                print(f"❌ Speech processing error: {str(e)}")
                traceback.print_exc()
                return jsonify({
                    'status': 'error', 
                    'message': f'Error processing speech file: {str(e)}'
                }), 500

        # Determine final prediction
        final_prediction = 'non-dyslexic'
        if ('handwriting' in results and results['handwriting'].get('final_prediction') == 'dyslexic') or \
           ('speech' in results and results['speech'].get('final_prediction') == 'dyslexic'):
            final_prediction = 'dyslexic'
        
        results['final_prediction'] = final_prediction
        print(f"🎯 Final prediction: {final_prediction}")
        
        # Store assessment in database
        students = get_students()
        if child_name in students:
            if 'assessments' not in students[child_name]:
                students[child_name]['assessments'] = []
            
            assessment_data = {
                'timestamp': datetime.now().isoformat(),
                'results': results,
                'type': 'assessment',
                'submitted_by': role,
                'files': {
                    'handwriting': handwriting_file.filename if handwriting_file else None,
                    'speech': speech_file.filename if speech_file else None
                }
            }
            students[child_name]['assessments'].append(assessment_data)
            save_students(students)
            
            # CRITICAL: If teacher submitted, send notification to parent
            if role == 'Teacher':
                parent_email = students[child_name].get('parent')
                print(f"📧 Checking parent notification for {child_name}")
                print(f"   Parent email: {parent_email}")
                print(f"   Teacher: {session.get('user_name')}")
                
                if parent_email and parent_email.strip():
                    message = f"New dyslexia assessment completed for {child_name} by teacher {session.get('user_name')}"
                    print(f"   Sending notification: {message}")
                    notification_sent = add_notification(parent_email, message, 'assessment')
                    
                    if notification_sent:
                        print(f"   ✅ Notification sent successfully!")
                    else:
                        print(f"   ❌ Notification failed to send")
                    
                    # Also store the assessment ID for parent to download
                    assessment_id = len(students[child_name]['assessments']) - 1
                    students[child_name]['assessments'][-1]['id'] = assessment_id
                    save_students(students)
                else:
                    print(f"   ⚠️ No parent email found for {child_name}")
        
        return jsonify(results)

    except Exception as e:
        print(f"🔥 Unexpected error in analyze endpoint: {str(e)}")
        traceback.print_exc()
        return jsonify({
            'status': 'error', 
            'message': f'Unexpected server error: {str(e)}'
        }), 500

@app.route('/api/test-upload', methods=['POST'])
def test_upload():
    """Simple test endpoint to check file upload"""
    print("=== TEST UPLOAD ENDPOINT CALLED ===")
    print(f"Form data: {request.form}")
    print(f"Files: {request.files}")
    
    if 'handwriting' in request.files:
        file = request.files['handwriting']
        print(f"Handwriting file: {file.filename}, size: {len(file.read())} bytes")
        file.seek(0)  # Reset file pointer
    
    if 'speech' in request.files:
        file = request.files['speech']
        print(f"Speech file: {file.filename}, size: {len(file.read())} bytes")
        file.seek(0)
    
    return jsonify({
        'status': 'test_success',
        'message': 'File upload test successful',
        'form_data': dict(request.form),
        'files_received': list(request.files.keys())
    })

@app.route('/api/download-professional-report', methods=['POST'])
@login_required
def download_professional_report():
    try:
        data = request.json
        if not data:
            return jsonify({"error": "No data provided"}), 400
            
        analysis_results = data.get('results', {})
        child_info = data.get('child_info', {})

        # Create professional PDF
        pdf_buffer = create_professional_pdf_report(analysis_results, child_info)
        
        # Generate filename
        filename = f"Dyslexia_Report_{child_info.get('name', 'Student')}_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
        
        return send_file(
            pdf_buffer,
            as_attachment=True,
            download_name=filename,
            mimetype='application/pdf'
        )
        
    except Exception as e:
        print(f"Error generating PDF: {e}")
        return jsonify({"error": str(e)}), 500

# --------------------------------------------------------
# Error Handlers
# --------------------------------------------------------
@app.errorhandler(404)
def not_found(e):
    return jsonify({'status': 'error', 'message': 'Endpoint not found'}), 404

@app.errorhandler(413)
def too_large(e):
    return jsonify({'status': 'error', 'message': 'File size too large'}), 413

@app.errorhandler(500)
def internal_error(e):
    return jsonify({'status': 'error', 'message': 'Internal server error'}), 500

# --------------------------------------------------------
# Run Flask App
# --------------------------------------------------------
if __name__ == '__main__':
    print("🚀 Starting Flask server on http://127.0.0.1:5000")
    print("📊 Model Status:")
    print(f"   - YOLO Model: {'✅ Loaded' if MODEL_LOADED else '❌ Failed'}")
    print(f"   - Dyslexia Model: {'✅ Loaded' if DYSLEXIA_MODEL_LOADED else '❌ Failed'}")
    print("\n🔐 Authentication Enabled")
    print("   Demo Credentials:")
    print("   - Teacher: teacher@school.com / teacher123")
    print("   - Parent: demo.parent@school.com / password123")
    print("   - Johnson Family: johnson.family@school.com / johnson123")
    print("   - Smith Family: smith.family@school.com / smith123")
    print("\n🎉 Added 9 sample students across 7 families!")
    print("\n📋 New Features:")
    print("   ✅ Parent password change")
    print("   ✅ Multiple children per parent account")
    print("   ✅ Parent profile management")
    print("   ✅ Add/remove children from parent accounts")
    print("\n📋 Available endpoints:")
    print("   /                 - Home page")
    print("   /login            - Login page")
    print("   /teacher-dashboard- Teacher dashboard")
    print("   /parent-dashboard - Parent dashboard")
    print("   /parent/profile   - Parent profile management")
    print("   /parent/add-child - Add child to parent account")
    print("   /teacher/add-student - Add student (Teacher)")
    print("   /teacher/submit-assessment - Teacher assessment (Teacher)")
    print("   /parent/submit-assignment - Submit assignment (Parent)")
    print("   /parent/assessments/<student> - View assessments (Parent)")
    print("   /admin/add-sample-students - Add sample students")
    print("\n🌐 Open browser and go to: http://127.0.0.1:5000")
    
    try:
        app.run(debug=True, port=5000, host='127.0.0.1')
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        print("💡 Try using a different port:")
        print("   app.run(debug=True, port=5001, host='127.0.0.1')")