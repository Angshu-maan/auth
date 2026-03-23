import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_send_otp(phone):
    """Test sending OTP"""
    response = requests.post(
        f"{BASE_URL}/auth/send-otp",
        json={"phone": phone, "purpose": "login"}
    )
    print("Send OTP Response:", response.json())
    return response.json()

def test_verify_otp(phone, otp_code):
    """Test OTP verification and login"""
    response = requests.post(
        f"{BASE_URL}/auth/verify-otp",
        json={
            "phone": phone,
            "otp_code": otp_code,
            "device_name": "Test Device",
            "device_type": "web"
        }
    )
    print("Verify OTP Response:", response.json())
    return response.json()

def test_get_user_info(access_token):
    """Test getting user info"""
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.get(
        f"{BASE_URL}/user/me",
        headers=headers
    )
    print("User Info:", response.json())
    return response.json()

def test_get_devices(access_token):
    """Test getting user devices"""
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.get(
        f"{BASE_URL}/user/devices",
        headers=headers
    )
    print("Devices:", response.json())
    return response.json()

def test_refresh_token(refresh_token):
    """Test token refresh"""
    response = requests.post(
        f"{BASE_URL}/auth/refresh",
        json={"refresh_token": refresh_token}
    )
    print("Refresh Token Response:", response.json())
    return response.json()

def test_logout(access_token):
    """Test logout"""
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.post(
        f"{BASE_URL}/auth/logout",
        headers=headers
    )
    print("Logout Response:", response.json())

def test_logout_all(access_token):
    """Test logout from all devices"""
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.post(
        f"{BASE_URL}/auth/logout-all",
        headers=headers,
        json={"device_id": None}
    )
    print("Logout All Response:", response.json())

def test_revoke_device(access_token, device_id):
    """Test revoking a specific device"""
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.delete(
        f"{BASE_URL}/user/devices/{device_id}",
        headers=headers
    )
    print("Revoke Device Response:", response.json())

def run_full_test():
    """Run full authentication flow test"""
    print("=" * 60)
    print("OTP Authentication System Test")
    print("=" * 60)
    
    # Test phone number
    phone = "+1234567890"
    
    # Step 1: Send OTP
    print("\n1. Sending OTP...")
    send_response = test_send_otp(phone)
    
    if not send_response.get("success"):
        print("Failed to send OTP.")
        return
    
    # Step 2: Get OTP from console output
    print("\n2. Check the console output for the OTP code")
    print("   The OTP is printed in the terminal where the server is running")
    otp = input("Enter the OTP code shown in the server console: ")
    
    # Step 3: Verify OTP and login
    print("\n3. Verifying OTP...")
    verify_response = test_verify_otp(phone, otp)
    
    if "access_token" not in verify_response:
        print("OTP verification failed!")
        return
    
    access_token = verify_response["access_token"]
    refresh_token = verify_response["refresh_token"]
    print(f"Access Token: {access_token[:50]}...")
    print(f"Refresh Token: {refresh_token[:50]}...")
    
    # Step 4: Get user info
    print("\n4. Getting user info...")
    user_info = test_get_user_info(access_token)
    
    # Step 5: Get devices
    print("\n5. Getting devices...")
    devices = test_get_devices(access_token)
    
    # Step 6: Refresh token
    print("\n6. Refreshing token...")
    refresh_response = test_refresh_token(refresh_token)
    
    if "access_token" in refresh_response:
        new_access_token = refresh_response["access_token"]
        print("Token refreshed successfully!")
        
        # Step 7: Test with new token
        print("\n7. Testing with new token...")
        test_get_user_info(new_access_token)
    
    # Step 8: Revoke a device (if any devices exist)
    if devices and len(devices) > 0:
        print(f"\n8. Revoking device: {devices[0]['device_name']}")
        test_revoke_device(access_token, devices[0]['device_id'])
    
    # Step 9: Logout
    print("\n9. Logging out...")
    test_logout(access_token)
    
    # Step 10: Try to use token after logout (should fail)
    print("\n10. Trying to use token after logout (should fail)...")
    test_get_user_info(access_token)
    
    print("\n" + "=" * 60)
    print("Test completed!")
    print("=" * 60)

def run_multi_device_test():
    """Test multiple device login"""
    print("=" * 60)
    print("Multi-Device Login Test")
    print("=" * 60)
    
    phone = "+1234567890"
    
    # First device login
    print("\n1. First device login...")
    send_response = test_send_otp(phone)
    otp = input("Enter OTP for first device: ")
    verify_response1 = test_verify_otp(phone, otp)
    token1 = verify_response1.get("access_token")
    
    # Second device login
    print("\n2. Second device login...")
    send_response = test_send_otp(phone)
    otp = input("Enter OTP for second device: ")
    verify_response2 = test_verify_otp(phone, otp)
    token2 = verify_response2.get("access_token")
    
    # Get devices
    print("\n3. Getting devices from first device...")
    devices1 = test_get_devices(token1)
    
    print("\n4. Getting devices from second device...")
    devices2 = test_get_devices(token2)
    
    # Logout from all devices
    print("\n5. Logout from all devices...")
    test_logout_all(token1)
    
    # Try to use both tokens (should fail)
    print("\n6. Trying to use tokens after logout-all...")
    test_get_user_info(token1)
    test_get_user_info(token2)
    
    print("\n" + "=" * 60)
    print("Multi-device test completed!")
    print("=" * 60)

if __name__ == "__main__":
    print("Select test to run:")
    print("1. Full authentication flow test")
    print("2. Multi-device test")
    choice = input("Enter choice (1 or 2): ")
    
    if choice == "1":
        run_full_test()
    elif choice == "2":
        run_multi_device_test()
    else:
        print("Invalid choice")