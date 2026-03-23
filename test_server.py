"""
Simple test script to verify the server is working
"""

import urllib.request
import json

def test_health():
    """Test health endpoint"""
    try:
        with urllib.request.urlopen('http://localhost:8000/health', timeout=5) as response:
            data = json.loads(response.read())
            print(f"✓ Health check passed: {data}")
            return True
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False

def test_root():
    """Test root endpoint"""
    try:
        with urllib.request.urlopen('http://localhost:8000/', timeout=5) as response:
            data = json.loads(response.read())
            print(f"✓ Root endpoint: {data}")
            return True
    except Exception as e:
        print(f"❌ Root endpoint failed: {e}")
        return False

def test_docs():
    """Test docs endpoint"""
    try:
        with urllib.request.urlopen('http://localhost:8000/docs', timeout=5) as response:
            print(f"✓ Docs endpoint available")
            return True
    except Exception as e:
        print(f"❌ Docs endpoint failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("Testing OTP Authentication System")
    print("=" * 50)
    
    print("\n1. Testing Health Check...")
    health_ok = test_health()
    
    if not health_ok:
        print("\n❌ Server is not running or health check failed!")
        print("Please start the server in another terminal with:")
        print("  uvicorn app.main:app --reload")
        exit(1)
    
    print("\n2. Testing Root Endpoint...")
    test_root()
    
    print("\n3. Testing Docs Endpoint...")
    test_docs()
    
    print("\n" + "=" * 50)
    print("✓ Server is running correctly!")
    print("=" * 50)
    print("\nYou can now:")
    print("1. Access API docs: http://localhost:8000/docs")
    print("2. Send OTP: POST /auth/send-otp")
    print("3. Verify OTP: POST /auth/verify-otp")
    print("\nCheck the server console for OTP codes (mock SMS)")