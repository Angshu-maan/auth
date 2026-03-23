import bcrypt
import secrets
from typing import Dict

def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def hash_otp(otp: str) -> str:
    """Hash OTP for storage"""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(otp.encode('utf-8'), salt).decode('utf-8')

def verify_otp_hash(plain_otp: str, hashed_otp: str) -> bool:
    """Verify OTP against its hash"""
    return bcrypt.checkpw(plain_otp.encode('utf-8'), hashed_otp.encode('utf-8'))

def generate_device_id() -> str:
    """Generate a unique device ID"""
    return secrets.token_urlsafe(32)

def get_device_info(user_agent: str, ip_address: str) -> Dict[str, str]:
    """Extract device information from request"""
    device_info = {
        "ip_address": ip_address,
        "user_agent": user_agent,
        "browser": "Unknown",
        "os": "Unknown",
        "device_type": "web"
    }
    
    # Parse user agent
    if user_agent:
        # Device type detection
        if any(x in user_agent.lower() for x in ['mobile', 'android', 'iphone']):
            device_info["device_type"] = "mobile"
        elif any(x in user_agent.lower() for x in ['tablet', 'ipad']):
            device_info["device_type"] = "tablet"
        
        # Browser detection
        if "Chrome" in user_agent:
            device_info["browser"] = "Chrome"
        elif "Firefox" in user_agent:
            device_info["browser"] = "Firefox"
        elif "Safari" in user_agent:
            device_info["browser"] = "Safari"
        elif "Edge" in user_agent:
            device_info["browser"] = "Edge"
        
        # OS detection
        if "Windows" in user_agent:
            device_info["os"] = "Windows"
        elif "Mac" in user_agent:
            device_info["os"] = "macOS"
        elif "Linux" in user_agent:
            device_info["os"] = "Linux"
        elif "Android" in user_agent:
            device_info["os"] = "Android"
        elif "iPhone" in user_agent or "iPad" in user_agent:
            device_info["os"] = "iOS"
    
    return device_info