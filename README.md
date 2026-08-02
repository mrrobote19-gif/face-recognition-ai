<div align="center">

# 🤖 Face Recognition AI Agent

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0-green.svg)](https://flask.palletsprojects.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Maintenance](https://img.shields.io/badge/Maintained-Yes-brightgreen.svg)](https://github.com/nashvan/face-recognition-ai)
[![PRs Welcome](https://img.shields.io/badge/PRs-Welcome-brightgreen.svg)](CONTRIBUTING.md)

**Real-time Face Recognition System with Voice Announcements & Web Interface**

[Features](#-features) • [Installation](#-installation) • [Usage](#-usage) • [Screenshots](#-screenshots) • [Documentation](#-documentation)

</div>

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Demo](#-demo)
- [Tech Stack](#-tech-stack)
- [Installation](#-installation)
- [Usage](#-usage)
- [Configuration](#-configuration)
- [API Reference](#-api-reference)
- [Security](#-security)
- [Screenshots](#-screenshots)
- [Contributing](#-contributing)
- [License](#-license)
- [Contact](#-contact)

---

## 🎯 Overview

Face Recognition AI Agent is a sophisticated web-based application that performs real-time face detection and recognition using your webcam. It features a 7-second scanning animation, voice announcements of recognized individuals, and a secure admin panel for managing the face database.

### Key Highlights

- 🚀 **Real-time Processing** - Instant face detection and recognition
- 🎨 **Beautiful UI** - Modern dark theme with neon accents
- 🔊 **Voice Feedback** - Text-to-speech announcements
- 🔐 **Secure Admin Panel** - Hidden URL with authentication
- 📱 **Responsive Design** - Works on desktop and tablet
- ⚡ **Lightweight** - Minimal dependencies, fast performance

---

## ✨ Features

### 🔍 Face Recognition
- Real-time webcam face detection
- Multi-face detection support
- Confidence score display
- 7-second animated scanning process
- Green/Red bounding boxes for known/unknown faces

### 🎤 Voice Announcements
- Text-to-Speech (gTTS)
- Greets recognized persons by name
- Single announcement per scan
- Background audio processing

### 🔐 Admin Panel
- Hidden secret URL
- Username/Password authentication
- Session-based login system
- Upload faces via web interface
- Delete faces from database
- View database statistics

### 🎨 User Interface
- Dark theme with neon green accents
- Animated scanning overlay
- Progress bar with percentage
- Time remaining countdown
- Responsive design

### 💾 Database Management
- Pickle-based face encoding storage
- Add faces from images
- Support for JPG, PNG, JPEG
- Auto face detection in uploaded images
- Database persistence across restarts

---

## 📸 How to Add Photos to Database

### Method 1: Via Folder (Easiest)

1. **Open `known_faces` folder**
2. **Copy your photos** into this folder
3. **Rename files** to person's name:

known_faces/
├── john_doe.jpg
├── jane_smith.jpg
└── bob_wilson.jpg

4. **Restart the app:**
```bash
python app.py
⚠️ Important: File name = Person name (e.g., john.jpg → "John")



Method 2: Via Admin Panel (Web Interface)
1.Open browser: http://localhost:5000/admin_xyz

2.Login with your credentials:

     Username: "username here"

     Password: "password here"

3.Click "Upload New Face"

4.Enter person's name

5.Select photo (JPG/PNG)

6.Click "Add to Database"

7.✅ Done! Face added successfully!

https://docs/screenshots/admin_upload.png

## 🎮 Demo

```bash
# Quick Start
git clone https://github.com/nashvan/face-recognition-ai.git
cd face-recognition-ai
pip install -r requirements.txt
python app.py
# Open http://localhost:5000
