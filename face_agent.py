"""
Face Recognition Engine
Handles face encoding, database persistence, and recognition
"""

import os
import pickle
import numpy as np
import face_recognition
import cv2
from pathlib import Path

class FaceAgent:
    """Face recognition and database management."""
    
    def __init__(self, database_file="face_database.pkl"):
        self.database_file = database_file
        self.known_faces = []  # List of (name, encoding) tuples
        self.confidence_threshold = 0.5
        
        self.load_database()
    
    def load_database(self):
        """Load face database from pickle file."""
        if os.path.exists(self.database_file):
            try:
                with open(self.database_file, 'rb') as f:
                    self.known_faces = pickle.load(f)
                print(f"[+] Database loaded: {len(self.known_faces)} faces")
            except Exception as e:
                print(f"[-] Error loading database: {e}")
                self.known_faces = []
        else:
            print(f"[*] No existing database found, starting fresh")
            self.known_faces = []
    
    def save_database(self):
        """Save face database to pickle file."""
        try:
            with open(self.database_file, 'wb') as f:
                pickle.dump(self.known_faces, f)
            print(f"[+] Database saved: {len(self.known_faces)} faces")
            return True
        except Exception as e:
            print(f"[-] Error saving database: {e}")
            return False
    
    def add_face(self, name, encoding):
        """Add a single face encoding to the database."""
        self.known_faces.append((name, encoding))
    
    def add_faces_from_image(self, name, image_path):
        """Load and encode all faces from an image file."""
        try:
            img = face_recognition.load_image_file(image_path)
            face_locations = face_recognition.face_locations(img)
            face_encodings = face_recognition.face_encodings(img, face_locations)
            
            if not face_encodings:
                print(f"[-] No faces found in {image_path}")
                return 0
            
            for encoding in face_encodings:
                self.add_face(name, encoding)
            
            print(f"[+] Added {len(face_encodings)} faces for {name}")
            return len(face_encodings)
        except Exception as e:
            print(f"[-] Error processing {image_path}: {e}")
            return 0
    
    def add_faces_from_directory(self, directory):
        """Load faces from a directory structure."""
        added = 0
        for person_dir in os.listdir(directory):
            person_path = os.path.join(directory, person_dir)
            if not os.path.isdir(person_path):
                continue
            
            for image_file in os.listdir(person_path):
                if not image_file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    continue
                
                image_path = os.path.join(person_path, image_file)
                added += self.add_faces_from_image(person_dir, image_path)
        
        print(f"[+] Loaded {added} faces from directory")
        return added
    
    def recognize_face(self, face_encoding):
        """
        Recognize a face encoding against known faces.
        Returns (name, confidence) tuple.
        """
        if not self.known_faces:
            return "UNKNOWN", 0.0
        
        known_encodings = np.array([enc for _, enc in self.known_faces])
        known_names = [name for name, _ in self.known_faces]
        
        # Calculate distances
        distances = face_recognition.face_distance(known_encodings, face_encoding)
        
        # Find best match
        best_match_idx = np.argmin(distances)
        best_distance = distances[best_match_idx]
        best_confidence = max(0.0, min(1.0, 1.0 - best_distance))
        
        # Check threshold
        if best_confidence >= self.confidence_threshold:
            return known_names[best_match_idx], best_confidence
        
        return "UNKNOWN", best_confidence
    
    def get_unique_people(self):
        """Get list of unique people in database."""
        return list(set([name for name, _ in self.known_faces]))
    
    def delete_person(self, name):
        """Delete all faces for a person."""
        self.known_faces = [
            (n, enc) for n, enc in self.known_faces if n != name
        ]
        self.save_database()
    
    def clear_database(self):
        """Clear all faces."""
        self.known_faces = []
        self.save_database()
    
    def get_stats(self):
        """Get database statistics."""
        return {
            "total_encodings": len(self.known_faces),
            "unique_people": len(self.get_unique_people()),
            "people": self.get_unique_people()
        }