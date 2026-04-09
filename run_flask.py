#!/usr/bin/env python
# Quick Flask app runner

import subprocess
import os
import sys

project_dir = r"c:\Users\SaiNikhil Varagani\OneDrive\Desktop\HARSHITH DOCUMENTS\nikhil_project\nikhil_project\project"

os.chdir(project_dir)
print(f"Current directory: {os.getcwd()}")
print("Starting Flask app...")
print("=" * 60)
print("Flask server will be available at: http://localhost:5000")
print("=" * 60)

try:
    subprocess.run([sys.executable, "app.py"], check=True)
except KeyboardInterrupt:
    print("\nServer stopped.")
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)
