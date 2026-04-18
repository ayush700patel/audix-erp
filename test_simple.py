#!/usr/bin/env pythonimport requests

url = 'http://localhost:8000/api/chat/'
login_url = 'http://localhost:8000/api/auth/login'

login_data = {
    'username': 'admin@institution.edu',
    'password': 'password123'
}

print("Testing API...")
try:
    resp = requests.post(login_url, json=login_data, timeout=5)
    print(f"Login Status: {resp.status_code}")
    print(f"Login Response: {resp.text[:200]}")
except Exception as e:
    print(f"Error: {e}")
