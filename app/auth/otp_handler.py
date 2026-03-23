import random
import string
import hashlib
import hmac
from datetime import datetime, timedelta
from typing import Optional
import logging
from sqlalchemy.orm import Session
from app.models import User
from app.config import settings

logger = logging.getLogger(__name__)

# In-memory OTP storage (for development)
# In production, use Redis with TTL
otp_store = {}

class OTPManager:
    """Stateless OTP management using Redis or In-Memory"""
    
    @staticmethod
    def generate_otp() -> str:
        """Generate a 6-digit OTP"""
        return ''.join(random.choices(string.digits, k=settings.OTP_LENGTH))
    
    @staticmethod
    def _get_otp_key(phone: str, purpose: str) -> str:
        """Generate unique key for OTP"""
        return f"otp:{phone}:{purpose}"
    
    @staticmethod
    def store_otp(phone: str, otp_code: str, purpose: str = "login") -> bool:
        """Store OTP with TTL (no database persistence)"""
        key = OTPManager._get_otp_key(phone, purpose)
        
        # Hash OTP for storage
        otp_hash = hashlib.sha256(otp_code.encode()).hexdigest()
        
        # Store with expiry
        otp_store[key] = {
            "hash": otp_hash,
            "expires_at": datetime.utcnow() + timedelta(minutes=settings.OTP_EXPIRE_MINUTES),
            "attempts": 0
        }
        
        logger.info(f"OTP stored for {phone} (expires in {settings.OTP_EXPIRE_MINUTES} minutes)")
        return True
    
    @staticmethod
    def verify_otp(phone: str, otp_code: str, purpose: str = "login") -> bool:
        """Verify OTP without database query"""
        key = OTPManager._get_otp_key(phone, purpose)
        
        # Get stored OTP
        stored = otp_store.get(key)
        
        if not stored:
            return False
        
        # Check expiry
        if datetime.utcnow() > stored["expires_at"]:
            del otp_store[key]
            return False
        
        # Rate limiting (max 5 attempts)
        if stored["attempts"] >= 5:
            del otp_store[key]
            return False
        
        # Verify OTP
        stored["attempts"] += 1
        if hmac.compare_digest(stored["hash"], hashlib.sha256(otp_code.encode()).hexdigest()):
            # Delete OTP after successful verification
            del otp_store[key]
            return True
        
        return False
    
    @staticmethod
    def cleanup_expired_otps():
        """Cleanup expired OTPs (run as background task)"""
        now = datetime.utcnow()
        expired_keys = [
            key for key, value in otp_store.items()
            if value["expires_at"] < now
        ]
        for key in expired_keys:
            del otp_store[key]
        
        if expired_keys:
            logger.info(f"Cleaned up {len(expired_keys)} expired OTPs")

# Create singleton instance
otp_manager = OTPManager()

def send_sms(phone: str, otp_code: str) -> bool:
    """Send OTP via SMS (mock implementation)"""
    if settings.MOCK_SMS:
        logger.info(f"[MOCK SMS] OTP for {phone}: {otp_code}")
        print(f"\n{'='*50}")
        print(f"MOCK SMS - OTP Code: {otp_code}")
        print(f"Phone: {phone}")
        print(f"This OTP will expire in {settings.OTP_EXPIRE_MINUTES} minutes")
        print(f"{'='*50}\n")
        return True
    
    # Real SMS implementation would go here
    # Example with Twilio:
    # from twilio.rest import Client
    # client = Client(account_sid, auth_token)
    # message = client.messages.create(
    #     body=f"Your OTP code is: {otp_code}",
    #     from_=twilio_phone,
    #     to=phone
    # )
    
    logger.warning(f"Real SMS not configured. Using mock mode.")
    return send_sms(phone, otp_code)  # Fallback to mock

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
        logger.info(f"Created new user with phone: {phone}")
    
    return user

def get_mock_otp(phone: str) -> Optional[str]:
    """Helper function to retrieve mock OTP for testing"""
    key = OTPManager._get_otp_key(phone, "login")
    stored = otp_store.get(key)
    if stored:
        # This is a hash, we can't retrieve the original OTP
        # For testing, we need to print the OTP when sending
        return None
    return None