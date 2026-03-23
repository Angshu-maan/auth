import requests
import time
import sys

def test_health():
    """Test health endpoint"""
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        print(f"Health check status: {response.status_code}")
        print(f"Response: {response.json()}")
        return response.status_code == 200
    except requests.exceptions.ConnectionError:
        print("❌ Server is not running. Please start the server first.")
        print("   Run: uvicorn app.main:app --reload")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_root():
    """Test root endpoint"""
    try:
        response = requests.get("http://localhost:8000/")
        print(f"Root endpoint: {response.json()}")
        return True
    except Exception as e:
        print(f"❌ Root endpoint error: {e}")
        return False

def test_send_otp():
    """Test send OTP"""
    try:
        response = requests.post(
            "http://localhost:8000/auth/send-otp",
            json={"phone": "+1234567890", "purpose": "login"}
        )
        print(f"Send OTP response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Send OTP error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("Testing OTP Authentication System")
    print("=" * 50)
    
    # Test 1: Health check
    print("\n1. Testing Health Check...")
    if not test_health():
        print("\n❌ Server is not running!")
        print("Please start the server with:")
        print("  uvicorn app.main:app --reload")
        sys.exit(1)
    
    # Test 2: Root endpoint
    print("\n2. Testing Root Endpoint...")
    test_root()
    
    # Test 3: Send OTP
    print("\n3. Testing Send OTP...")
    test_send_otp()
    
    print("\n" + "=" * 50)
    print("✓ Basic tests completed!")
    print("=" * 50)
    print("\nTo continue testing:")
    print("1. Check the server console for OTP code")
    print("2. Run: python test_api.py")