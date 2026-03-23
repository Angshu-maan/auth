import random
import string
import hashlib
import hmac
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict
import uuid
import logging
from sqlalchemy.orm import Session
from app.models import User, Device
from app.config import settings

logger = logging.getLogger(__name__)

# Store OTP with client_id - Global dictionary
otp_store: Dict[str, dict] = {}
# Store pending authentication with client_id
pending_auth: Dict[str, dict] = {}

class OTPManager:
    """OTP Management with Client ID"""
    
    @staticmethod
    def generate_otp() -> str:
        """Generate a 6-digit OTP"""
        return ''.join(random.choices(string.digits, k=settings.OTP_LENGTH))
    
    @staticmethod
    def generate_client_id() -> str:
        """Generate unique client ID for this authentication session"""
        return str(uuid.uuid4())
    
    @staticmethod
    def create_auth_session(phone: str) -> Tuple[str, str]:
        """Create a new authentication session with client ID"""
        client_id = OTPManager.generate_client_id()
        otp_code = OTPManager.generate_otp()
        
        # Hash OTP for storage
        otp_hash = hashlib.sha256(otp_code.encode()).hexdigest()
        
        # Store OTP with client_id
        key = f"otp:{client_id}:{phone}"
        otp_store[key] = {
            "hash": otp_hash,
            "expires_at": datetime.utcnow() + timedelta(minutes=settings.OTP_EXPIRE_MINUTES),
            "attempts": 0,
            "phone": phone,
            "client_id": client_id
        }
        
        # Store pending authentication
        pending_auth[client_id] = {
            "phone": phone,
            "client_id": client_id,
            "created_at": datetime.utcnow(),
            "expires_at": datetime.utcnow() + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)
        }
        
        logger.info(f"Created auth session for {phone} with client_id: {client_id}")
        logger.info(f"OTP for {phone}: {otp_code}")
        
        # Print for development
        print(f"\n{'='*60}")
        print(f"🔐 NEW AUTHENTICATION SESSION")
        print(f"📱 Phone: {phone}")
        print(f"🆔 Client ID: {client_id}")
        print(f"🔢 OTP Code: {otp_code}")
        print(f"⏰ Expires in: {settings.OTP_EXPIRE_MINUTES} minutes")
        print(f"{'='*60}\n")
        
        return client_id, otp_code
    
    @staticmethod
    def verify_otp(client_id: str, phone: str, otp_code: str) -> bool:
        """Verify OTP for given client ID"""
        key = f"otp:{client_id}:{phone}"
        stored = otp_store.get(key)
        
        print(f"🔍 Verifying OTP - Client ID: {client_id}, Phone: {phone}, OTP: {otp_code}")
        print(f"Stored OTP data: {stored}")
        
        if not stored:
            print(f"❌ No OTP found for key: {key}")
            return False
        
        # Check expiry
        if datetime.utcnow() > stored["expires_at"]:
            print(f"❌ OTP expired at {stored['expires_at']}")
            del otp_store[key]
            return False
        
        # Rate limiting (max 5 attempts)
        if stored["attempts"] >= 5:
            print(f"❌ Too many attempts: {stored['attempts']}")
            del otp_store[key]
            return False
        
        # Verify OTP
        stored["attempts"] += 1
        expected_hash = stored["hash"]
        actual_hash = hashlib.sha256(otp_code.encode()).hexdigest()
        
        print(f"Expected hash: {expected_hash}")
        print(f"Actual hash: {actual_hash}")
        
        if hmac.compare_digest(expected_hash, actual_hash):
            print(f"✅ OTP verified successfully!")
            # Delete OTP after successful verification
            del otp_store[key]
            return True
        
        print(f"❌ Invalid OTP - Attempt {stored['attempts']}/5")
        return False
    
    @staticmethod
    def get_pending_auth(client_id: str) -> Optional[dict]:
        """Get pending authentication for client ID"""
        auth_data = pending_auth.get(client_id)
        if auth_data and datetime.utcnow() <= auth_data.get("expires_at", datetime.utcnow()):
            return auth_data
        return None
    
    @staticmethod
    def clear_pending_auth(client_id: str):
        """Clear pending authentication after successful login"""
        if client_id in pending_auth:
            del pending_auth[client_id]
            print(f"🗑️ Cleared pending auth for client_id: {client_id}")
    
    @staticmethod
    def debug_print_store():
        """Debug function to print store contents"""
        print("\n📦 OTP STORE CONTENTS:")
        for key, value in otp_store.items():
            print(f"  {key}: expires_at={value['expires_at']}, attempts={value['attempts']}")
        
        print("\n📦 PENDING AUTH CONTENTS:")
        for key, value in pending_auth.items():
            print(f"  {key}: phone={value['phone']}, expires_at={value['expires_at']}")

# Create singleton instance
otp_manager = OTPManager()

def send_sms(phone: str, otp_code: str) -> bool:
    """Send OTP via SMS (mock implementation)"""
    if settings.MOCK_SMS:
        logger.info(f"[MOCK SMS] OTP for {phone}: {otp_code}")
        print(f"\n📱 MOCK SMS - OTP: {otp_code} sent to {phone}")
        return True
    return True

def generate_device_fingerprint(user_agent: str, ip_address: str) -> str:
    """Generate unique device fingerprint"""
    fingerprint_data = f"{user_agent}|{ip_address}"
    return hashlib.sha256(fingerprint_data.encode()).hexdigest()

def get_or_create_user(db: Session, phone: str) -> User:
    """Get existing user or create new one"""
    user = db.query(User).filter(User.phone == phone).first()
    
    if not user:
        user = User(
            phone=phone,
            is_verified=False
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"✅ Created new user with phone: {phone}")
    
    return user

def get_or_create_device(db: Session, user_id: int, device_name: str, device_type: str, 
                          user_agent: str, ip_address: str) -> Device:
    """Get existing device by fingerprint or create new one"""
    fingerprint_hash = generate_device_fingerprint(user_agent, ip_address)
    
    # Check if device exists with this fingerprint
    device = db.query(Device).filter(
        Device.user_id == user_id,
        Device.fingerprint_hash == fingerprint_hash
    ).first()
    
    if not device:
        device = Device(
            user_id=user_id,
            device_id=str(uuid.uuid4()),
            device_name=device_name,
            device_type=device_type,
            browser=detect_browser(user_agent),
            os=detect_os(user_agent),
            ip_address=ip_address,
            user_agent=user_agent,
            fingerprint_hash=fingerprint_hash,
            is_active=True
        )
        db.add(device)
        db.commit()
        db.refresh(device)
        print(f"✅ Created new device: {device_name} for user {user_id}")
    
    return device

def detect_browser(user_agent: str) -> str:
    if not user_agent:
        return "Unknown"
    if "Chrome" in user_agent:
        return "Chrome"
    elif "Firefox" in user_agent:
        return "Firefox"
    elif "Safari" in user_agent:
        return "Safari"
    elif "Edge" in user_agent:
        return "Edge"
    return "Unknown"

def detect_os(user_agent: str) -> str:
    if not user_agent:
        return "Unknown"
    if "Windows" in user_agent:
        return "Windows"
    elif "Mac" in user_agent:
        return "macOS"
    elif "Linux" in user_agent:
        return "Linux"
    elif "Android" in user_agent:
        return "Android"
    elif "iPhone" in user_agent or "iPad" in user_agent:
        return "iOS"
    return "Unknown"