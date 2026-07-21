#!/usr/bin/env python3
"""
System Test - Verify all dependencies are installed and working
"""

import sys

def test_import(package_name, import_name=None):
    """Test if a package can be imported."""
    if import_name is None:
        import_name = package_name
    
    try:
        __import__(import_name)
        print(f"✅ {package_name:20} OK")
        return True
    except ImportError as e:
        print(f"❌ {package_name:20} FAILED: {e}")
        return False

def test_opencv():
    """Test OpenCV camera initialization."""
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            cap.release()
            print(f"✅ {'OpenCV Camera':20} OK")
            return True
        else:
            print(f"⚠️  {'OpenCV Camera':20} No camera found (might be OK if using SSH)")
            return True
    except Exception as e:
        print(f"❌ {'OpenCV Camera':20} FAILED: {e}")
        return False

def test_pygame():
    """Test pygame mixer initialization."""
    try:
        import pygame
        pygame.mixer.init()
        pygame.mixer.quit()
        print(f"✅ {'Pygame Mixer':20} OK")
        return True
    except Exception as e:
        print(f"❌ {'Pygame Mixer':20} FAILED: {e}")
        return False

def test_face_recognition():
    """Test face_recognition library."""
    try:
        import face_recognition
        import numpy as np
        
        # Create dummy face encoding
        dummy_encoding = np.random.rand(128)
        
        # Test distance calculation
        distances = face_recognition.face_distance([dummy_encoding], dummy_encoding)
        
        print(f"✅ {'Face Recognition':20} OK")
        return True
    except Exception as e:
        print(f"❌ {'Face Recognition':20} FAILED: {e}")
        return False

def test_flask():
    """Test Flask setup."""
    try:
        from flask import Flask
        from flask_socketio import SocketIO
        
        app = Flask(__name__)
        socketio = SocketIO(app)
        
        print(f"✅ {'Flask':20} OK")
        print(f"✅ {'Flask-SocketIO':20} OK")
        return True
    except Exception as e:
        print(f"❌ {'Flask':20} FAILED: {e}")
        return False

def main():
    print("\n" + "="*60)
    print("  FACE RECOGNITION AI AGENT - SYSTEM TEST")
    print("="*60 + "\n")
    
    print("Testing Python dependencies...\n")
    
    all_ok = True
    
    # Test basic imports
    all_ok &= test_import("Flask", "flask")
    all_ok &= test_import("Flask-SocketIO", "flask_socketio")
    all_ok &= test_import("OpenCV", "cv2")
    all_ok &= test_import("Face Recognition", "face_recognition")
    all_ok &= test_import("NumPy", "numpy")
    all_ok &= test_import("gTTS", "gtts")
    all_ok &= test_import("Pygame", "pygame")
    all_ok &= test_import("Werkzeug", "werkzeug")
    
    print()
    
    # Test specific functionality
    all_ok &= test_flask()
    all_ok &= test_pygame()
    all_ok &= test_face_recognition()
    all_ok &= test_opencv()
    
    print()
    print("="*60)
    
    if all_ok:
        print("✅ ALL SYSTEMS GO! Ready to run app.py")
    else:
        print("❌ Some components failed. Run:")
        print("   pip install -r requirements.txt")
    
    print("="*60 + "\n")
    
    return 0 if all_ok else 1

if __name__ == "__main__":
    sys.exit(main())