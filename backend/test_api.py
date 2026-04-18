#!/usr/bin/env python3
import requests
import json

# Test the chat API
url = 'http://localhost:8000/api/chat/'
headers = {'Content-Type': 'application/json'}
data = {
    'message': 'Show unpaid students',
    'session_id': 'test'
}

# First, authenticate
login_url = 'http://localhost:8000/api/auth/login'
login_data = {
    'username': 'admin@institution.edu',
    'password': 'password123'
}

print("=" * 60)
print("TESTING CHAT API")
print("=" * 60)

try:
    login_resp = requests.post(login_url, json=login_data, timeout=5)
    print(f"\n✓ Login Status: {login_resp.status_code}")
    
    if login_resp.status_code == 200:
        token = login_resp.json().get('access_token')
        print(f"✓ Token: {token[:20]}...")
        headers['Authorization'] = f'Bearer {token}'
        
        # Test chat API
        resp = requests.post(url, json=data, headers=headers, timeout=5)
        print(f"\n✓ Chat Status: {resp.status_code}")
        print(f"✓ Content-Type: {resp.headers.get('Content-Type')}")
        print(f"✓ Content-Disposition: {resp.headers.get('Content-Disposition', 'None')}")
        
        try:
            result = resp.json()
            print(f"\n✓ Response is JSON:")
            print(json.dumps(result, indent=2)[:500])
        except:
            print(f"\n✗ Response is NOT JSON:")
            print(resp.text[:500])
    else:
        print(f"✗ Login failed: {login_resp.text}")
        
except Exception as e:
    print(f"✗ Error: {e}")
    print("\nMake sure backend is running on http://localhost:8000")
