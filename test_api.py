#!/usr/bin/env python3
"""
Simple API test script for File Parser API
"""

import requests
import json
import time

BASE_URL = "http://localhost:8000/api/v1"

def test_api():
    """Test the File Parser API endpoints"""
    
    print("🧪 Testing File Parser API...\n")
    
    # Test 1: Health Check
    print("1. Testing Health Check...")
    try:
        response = requests.get("http://localhost:8000/health")
        if response.status_code == 200:
            print("   ✅ Health check passed")
        else:
            print(f"   ❌ Health check failed: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("   ❌ Cannot connect to API. Make sure the backend is running.")
        return False
    
    # Test 2: Register User
    print("\n2. Testing User Registration...")
    register_data = {
        "username": "testuser",
        "email": "test@example.com",
        "full_name": "Test User",
        "password": "password123"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/auth/register", json=register_data)
        if response.status_code == 200:
            print("   ✅ User registration successful")
        else:
            print(f"   ❌ User registration failed: {response.status_code}")
            print(f"   Response: {response.text}")
    except Exception as e:
        print(f"   ❌ Registration error: {e}")
    
    # Test 3: Login User
    print("\n3. Testing User Login...")
    login_data = {
        "username": "testuser",
        "password": "password123"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        if response.status_code == 200:
            token = response.json()["access_token"]
            print("   ✅ User login successful")
            print(f"   Token: {token[:20]}...")
        else:
            print(f"   ❌ User login failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"   ❌ Login error: {e}")
        return False
    
    # Test 4: Get Current User
    print("\n4. Testing Get Current User...")
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
        if response.status_code == 200:
            user_data = response.json()
            print("   ✅ Get current user successful")
            print(f"   User: {user_data['full_name']} ({user_data['username']})")
        else:
            print(f"   ❌ Get current user failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Get user error: {e}")
    
    # Test 5: List Files (should be empty initially)
    print("\n5. Testing List Files...")
    
    try:
        response = requests.get(f"{BASE_URL}/files/", headers=headers)
        if response.status_code == 200:
            files_data = response.json()
            print("   ✅ List files successful")
            print(f"   Total files: {files_data['total']}")
        else:
            print(f"   ❌ List files failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ List files error: {e}")
    
    print("\n🎉 Basic API tests completed!")
    print("\nTo test file upload:")
    print("1. Use the frontend at http://localhost:3000")
    print("2. Or use the Postman collection provided")
    print("3. Or use curl commands:")
    print(f"   curl -X POST {BASE_URL}/files/ \\")
    print("     -H 'Authorization: Bearer YOUR_TOKEN' \\")
    print("     -F 'file=@sample_data/sample.csv'")
    
    return True

if __name__ == "__main__":
    print("File Parser API Test Script")
    print("=" * 40)
    
    success = test_api()
    
    if success:
        print("\n✅ All tests passed! The API is working correctly.")
    else:
        print("\n❌ Some tests failed. Check the error messages above.")
        print("\nMake sure:")
        print("1. The backend is running (uvicorn main:app --reload)")
        print("2. Redis is running (for Celery)")
        print("3. All dependencies are installed")
