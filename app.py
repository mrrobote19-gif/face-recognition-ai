#!/usr/bin/env python3
"""
Face Recognition AI Agent - Flask Backend
Real-time webcam face recognition with admin panel
"""

import os
import sys
import cv2
import json
import pickle
import threading
import functools
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

import face_recognition
import numpy as np
from flask import Flask, render_template, request, jsonify, send_file, session, redirect, Response
from flask_socketio import SocketIO, emit
from gtts import gTTS
from io import BytesIO
import pygame

# Import FaceAgent 
from face_agent import FaceAgent

# ============================================================================
# CONFIG
# ============================================================================

ADMIN_USERNAME = "nashvan"
ADMIN_PASSWORD = "nashvan@2007"  # CHANGE THIS
SECRET_ADMIN_PATH = "admin_xyz"  # CHANGE THIS
SCAN_DURATION = 7
ANNOUNCEMENT_INTERVAL = 5
DATABASE_FILE = "face_database.pkl"
PORT = 5000
CONFIDENCE_THRESHOLD = 0.5

# ============================================================================
# FLASK APP SETUP
# ============================================================================

app = Flask(__name__, template_folder="templates")
app.secret_key = "your-secret-key-change-this"
socketio = SocketIO(app, cors_allowed_origins="*")

# ============================================================================
# GLOBALS
# ============================================================================

camera = None
camera_lock = threading.Lock()
face_agent = None
scan_active = False
scan_start_time = None
last_announcement_time = {}
last_result = {"name": "UNKNOWN", "confidence": 0.0}
announced_this_scan = False  # Track if announcement made in current scan

# Initialize pygame mixer for TTS
pygame.mixer.init()

# ============================================================================
# CAMERA UTILITIES
# ============================================================================

def init_camera():
    """Initialize camera with fallback for different indices."""
    global camera
    for idx in range(3):
        try:
            cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                cap.set(cv2.CAP_PROP_FPS, 30)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                print(f"Camera initialized at index {idx}")
                camera = cap
                return True
        except Exception as e:
            print(f"Failed to initialize camera at index {idx}: {e}")
    return False

def release_camera():
    """Safely release camera."""
    global camera
    if camera:
        camera.release()
        camera = None

def get_frame():
    """Get current camera frame with error handling."""
    global camera
    if not camera or not camera.isOpened():
        # Return error frame
        error_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(error_frame, "CAMERA ERROR", (150, 200), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 2)
        cv2.putText(error_frame, "Check permissions", (120, 250), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 1)
        return error_frame
    
    ret, frame = camera.read()
    if not ret:
        return None
    
    # Flip for mirror effect
    frame = cv2.flip(frame, 1)
    return frame

# ============================================================================
# TEXT-TO-SPEECH
# ============================================================================

def announce(text):
    """Play TTS announcement in background thread."""
    def _speak():
        try:
            tts = gTTS(text, lang='en', slow=False)
            mp3_fp = BytesIO()
            tts.write_to_fp(mp3_fp)
            mp3_fp.seek(0)
            
            sound = pygame.mixer.Sound(mp3_fp)
            sound.play()
        except Exception as e:
            print(f"TTS Error: {e}")
    
    threading.Thread(target=_speak, daemon=True).start()

# ============================================================================
# FACE RECOGNITION SCANNING
# ============================================================================

@app.route('/start_scan', methods=['POST'])
def start_scan():
    """Start the 7-second scanning process."""
    global scan_active, scan_start_time, announced_this_scan
    
    if scan_active:
        return jsonify({"error": "Scan already in progress"}), 400
    
    scan_active = True
    scan_start_time = datetime.now()
    announced_this_scan = False  # Reset for new scan
    
    return jsonify({"status": "started"})

@app.route('/get_status')
def get_status():
    """Get current scan progress."""
    global scan_active, scan_start_time, last_result
    
    if not scan_active:
        return jsonify({
            "scanning": False,
            "progress": 0,
            "result": last_result
        })
    
    elapsed = (datetime.now() - scan_start_time).total_seconds()
    progress = min(100, int((elapsed / SCAN_DURATION) * 100))
    
    if elapsed >= SCAN_DURATION:
        scan_active = False
    
    return jsonify({
        "scanning": scan_active,
        "progress": progress,
        "elapsed": elapsed,
        "result": last_result
    })

@app.route('/reset_result', methods=['POST'])
def reset_result():
    """Clear the last result."""
    global last_result
    last_result = {"name": "UNKNOWN", "confidence": 0.0}
    return jsonify({"status": "reset"})

# ============================================================================
# VIDEO STREAMING
# ============================================================================

def generate_frames():
    """Generate video frames with face detection overlay."""
    global camera, scan_active, last_result, last_announcement_time, face_agent, announced_this_scan
    
    frame_count = 0
    
    while True:
        with camera_lock:
            frame = get_frame()
        
        if frame is None:
            continue
        
        frame_count += 1
        h, w = frame.shape[:2]
        
        # Process every 3rd frame for performance
        if frame_count % 3 == 0 and scan_active:
            # Resize for processing
            small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
            rgb_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
            
            # Detect faces
            face_locations = face_recognition.face_locations(rgb_frame, model="hog")
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
            
            # Scale back up
            face_locations = [(top*4, right*4, bottom*4, left*4) 
                             for (top, right, bottom, left) in face_locations]
            
            # Recognize each face using FaceAgent.recognize_face()
            for (top, right, bottom, left), encoding in zip(face_locations, face_encodings):
                name, confidence = face_agent.recognize_face(encoding)
                
                # Draw bounding box
                color = (0, 255, 0) if name != "UNKNOWN" else (0, 0, 255)
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                
                # Draw label
                label = f"{name} ({confidence:.0%})" if name != "UNKNOWN" else "Unknown"
                cv2.rectangle(frame, (left, bottom - 35), (right, bottom), color, cv2.FILLED)
                cv2.putText(frame, label, (left + 6, bottom - 6), 
                           cv2.FONT_HERSHEY_DUPLEX, 0.6, (255, 255, 255), 1)
                
                # Update result
                last_result = {"name": name, "confidence": float(confidence)}
                
                # Announce ONLY ONCE per scan
                if not announced_this_scan:
                    announced_this_scan = True  # Set flag first
                    if name != "UNKNOWN":
                        announce(f"Hello {name}! Nice to see you.")
                    else:
                        announce("I don't recognize this person.")
        
        # Add scanning overlay
        if scan_active:
            overlay = frame.copy()
            cv2.rectangle(overlay, (0, 0), (w, h), (0, 0, 0), -1)
            frame = cv2.addWeighted(overlay, 0.3, frame, 0.7, 0)
            
            # Scanning line
            elapsed = (datetime.now() - scan_start_time).total_seconds()
            scan_pos = int((elapsed / SCAN_DURATION) * h)
            cv2.line(frame, (0, scan_pos), (w, scan_pos), (0, 255, 136), 3)
            
            # Progress text
            progress = min(100, int((elapsed / SCAN_DURATION) * 100))
            dots = "." * (int(elapsed * 3) % 4)
            cv2.putText(frame, f"SCANNING{dots}", (w//2 - 80, h//2),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 136), 2)
            cv2.putText(frame, f"{progress}%", (w//2 - 20, h//2 + 40),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 136), 2)
            
            # Progress bar
            bar_w = 200
            bar_h = 10
            bar_x = (w - bar_w) // 2
            bar_y = h - 50
            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h), (0, 255, 136), 2)
            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + int(bar_w * progress / 100), bar_y + bar_h), (0, 255, 136), -1)
        
        # Encode frame
        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        frame_bytes = buffer.tobytes()
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n'
               b'Content-Length: ' + str(len(frame_bytes)).encode() + b'\r\n\r\n'
               + frame_bytes + b'\r\n')

@app.route('/video_feed')
def video_feed():
    """Stream video feed."""
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

# ============================================================================
# PUBLIC ROUTES
# ============================================================================

@app.route('/')
def index():
    """Main page."""
    return render_template('index.html')

@app.route('/list_faces')
def list_faces():
    """Get face count using FaceAgent.get_unique_people()."""
    count = len(face_agent.get_unique_people()) if face_agent else 0
    names = face_agent.get_unique_people() if face_agent else []
    return jsonify({"count": count, "names": names})

@app.route('/test')
def test():
    """System test page."""
    return """
    <html>
    <head><title>System Test</title></head>
    <body>
        <h1>System Test</h1>
        <p>Camera: <span id="camera">Testing...</span></p>
        <p>Face Agent: <span id="agent">Testing...</span></p>
        <script>
            fetch('/list_faces').then(r => r.json()).then(d => {
                document.getElementById('agent').textContent = 'OK (' + d.count + ' faces)';
            }).catch(e => document.getElementById('agent').textContent = 'ERROR');
        </script>
    </body>
    </html>
    """

# ============================================================================
# ADMIN PANEL - AUTHENTICATION
# ============================================================================

def admin_required(f):
    """Decorator to require admin login."""
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_logged_in' not in session:
            return redirect(f'/{SECRET_ADMIN_PATH}')
        return f(*args, **kwargs)
    return decorated_function

@app.route(f'/{SECRET_ADMIN_PATH}')
def admin_login_page():
    """Admin login page."""
    return render_template('admin_login.html', secret_path=SECRET_ADMIN_PATH)

@app.route(f'/{SECRET_ADMIN_PATH}/login', methods=['POST'])
def admin_login():
    """Authenticate admin."""
    data = request.json
    username = data.get('username', '')
    password = data.get('password', '')
    
    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
        session['admin_logged_in'] = True
        return jsonify({"success": True})
    
    return jsonify({"success": False, "error": "Invalid credentials"}), 401

@app.route(f'/{SECRET_ADMIN_PATH}/logout')
def admin_logout():
    """Logout admin."""
    session.pop('admin_logged_in', None)
    return redirect('/')

@app.route(f'/{SECRET_ADMIN_PATH}/panel')
@admin_required
def admin_panel():
    """Admin dashboard."""
    return render_template('admin_panel.html', secret_path=SECRET_ADMIN_PATH)

# ============================================================================
# ADMIN API ENDPOINTS
# ============================================================================

@app.route(f'/{SECRET_ADMIN_PATH}/api/upload_face', methods=['POST'])
@admin_required
def admin_upload_face():
    """Add a face to the database."""
    try:
        name = request.form.get('name', '').strip()
        if not name:
            return jsonify({"error": "Name required"}), 400
        
        if 'image' not in request.files:
            return jsonify({"error": "No image provided"}), 400
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400
        
        # Read and process image
        image_data = file.read()
        nparr = np.frombuffer(image_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            return jsonify({"error": "Invalid image"}), 400
        
        # Detect and encode faces
        rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_img)
        
        if not face_locations:
            return jsonify({"error": "No faces detected"}), 400
        
        face_encodings = face_recognition.face_encodings(rgb_img, face_locations)
        
        # Add to database using FaceAgent.add_face()
        for encoding in face_encodings:
            face_agent.add_face(name, encoding)
        
        face_agent.save_database()
        
        return jsonify({
            "success": True,
            "faces_added": len(face_encodings),
            "total_faces": len(face_agent.known_faces)
        })
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route(f'/{SECRET_ADMIN_PATH}/api/delete_face', methods=['POST'])
@admin_required
def admin_delete_face():
    """Delete a face from the database using FaceAgent.delete_person()."""
    try:
        name = request.json.get('name', '').strip()
        if not name:
            return jsonify({"error": "Name required"}), 400
        
        face_agent.delete_person(name)
        
        return jsonify({
            "success": True,
            "total_faces": len(face_agent.known_faces)
        })
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route(f'/{SECRET_ADMIN_PATH}/api/system_info')
@admin_required
def admin_system_info():
    """Get system statistics using FaceAgent.get_stats()."""
    stats = face_agent.get_stats()
    stats.update({
        "database_file": DATABASE_FILE,
        "scan_duration": SCAN_DURATION,
        "confidence_threshold": CONFIDENCE_THRESHOLD
    })
    return jsonify(stats)

# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    # Parse arguments
    port = PORT
    if '--port' in sys.argv:
        idx = sys.argv.index('--port')
        if idx + 1 < len(sys.argv):
            port = int(sys.argv[idx + 1])
    
    # Initialize
    print("[*] Initializing Face Recognition AI Agent...")
    
    # Use FaceAgent with DATABASE_FILE
    face_agent = FaceAgent(DATABASE_FILE)
    print(f"[+] Face Agent loaded: {len(face_agent.known_faces)} faces")
    
    if not init_camera():
        print("[-] WARNING: Camera failed to initialize!")
    else:
        print("[+] Camera initialized")
    
    # Run
    print(f"[+] Starting server on port {port}")
    print(f"[+] Main page: http://localhost:{port}/")
    print(f"[+] Admin panel: http://localhost:{port}/{SECRET_ADMIN_PATH}")
    print(f"[!] CHANGE ADMIN CREDENTIALS IN app.py")
    
    try:
        socketio.run(app, host='0.0.0.0', port=port, debug=False)
    except KeyboardInterrupt:
        print("\n[*] Shutting down...")
        release_camera()
        pygame.mixer.quit()