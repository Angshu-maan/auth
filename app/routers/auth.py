from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import uuid

from app.database import get_db
from app.models import User, Device, Session as UserSession
from app.schemas import (
    OTPRequest, OTPResponse, OTPVerify, LoginResponse,
    RenewTokenRequest, TokenResponse, APIResponse
)
from app.auth.otp_handler import (
    otp_manager, send_sms, get_or_create_user, get_or_create_device,
    generate_device_fingerprint, pending_auth
)
from app.auth.jwt_handler import token_manager
from app.auth.dependencies import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["authentication"])

@router.post("/send-otp", response_model=OTPResponse)
async def send_otp(
    request: OTPRequest,
    db: Session = Depends(get_db)
):
    """
    Step 1: Send OTP and get client ID
    Client must store this client_id in memory
    """
    print(f"\n📱 SEND OTP REQUEST - Phone: {request.phone}")
    
    # Get or create user
    user = get_or_create_user(db, request.phone)
    
    # Create authentication session with client ID
    client_id, otp_code = otp_manager.create_auth_session(request.phone)
    
    # Send OTP via SMS
    sent = send_sms(request.phone, otp_code)
    if not sent:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send OTP"
        )
    
    return OTPResponse(
        success=True,
        message="OTP sent successfully",
        client_id=client_id
    )


    



@router.post("/renew", response_model=TokenResponse)
async def renew_token(
    request: RenewTokenRequest,
    http_request: Request,
    db: Session = Depends(get_db)
):
    """
    Step 3: Renew expired token using device fingerprint
    Client sends client_id and fingerprint to get new token
    """
    print(f"\n🔄 RENEW TOKEN REQUEST")
    print(f"  Client ID: {request.client_id}")
    print(f"  Fingerprint: {request.fingerprint[:16]}...")
    
    # Find active session by client_id
    session = db.query(UserSession).filter(
        UserSession.client_id == request.client_id,
        UserSession.is_active == True
    ).first()
    
    if not session:
        print(f"❌ No active session found for client_id: {request.client_id}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session. Please login again."
        )
    
    # Get device
    device = db.query(Device).filter(Device.id == session.device_id).first()
    if not device or not device.is_active:
        print(f"❌ Device not found or inactive")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Device not found or revoked"
        )
    
    # Verify fingerprint matches
    user_agent = http_request.headers.get("user-agent", "")
    ip_address = http_request.client.host if http_request.client else "unknown"
    current_fingerprint = generate_device_fingerprint(user_agent, ip_address)
    
    print(f"  Stored fingerprint: {device.fingerprint_hash[:16]}...")
    print(f"  Current fingerprint: {current_fingerprint[:16]}...")
    
    if device.fingerprint_hash != current_fingerprint:
        print(f"❌ Fingerprint mismatch!")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Device fingerprint mismatch. Please login again."
        )
    
    # Check if token expired
    if session.access_token_expires > datetime.utcnow():
        print(f"⚠️ Token still valid until {session.access_token_expires}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token still valid. No renewal needed."
        )
    
    print(f"✅ Token expired, renewing...")
    
    # Revoke old token
    if session.access_token:
        token_manager.revoke_token(session.access_token)
    
    # Create new access token
    new_access_token = token_manager.create_access_token(
        data={
            "sub": str(session.user_id),
            "device_id": device.device_id,
            "session_id": session.id,
            "client_id": request.client_id,
            "fingerprint": device.fingerprint_hash
        }
    )
    
    # Update session
    session.access_token = new_access_token
    session.access_token_expires = datetime.utcnow() + timedelta(minutes=15)
    device.last_active = datetime.utcnow()
    db.commit()
    
    print(f"✅ New access token created: {new_access_token[:50]}...")
    
    return TokenResponse(
        access_token=new_access_token,
        expires_in=900
    )

@router.post("/logout", response_model=APIResponse)
async def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Logout current session"""
    print(f"\n🚪 LOGOUT REQUEST - User: {current_user.id}")
    
    # Get token from header
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
        
        # Find session by token
        session = db.query(UserSession).filter(
            UserSession.access_token == token
        ).first()
        
        if session:
            # Revoke token
            token_manager.revoke_token(token)
            
            # Deactivate session
            session.is_active = False
            session.terminated_at = datetime.utcnow()
            db.commit()
            print(f"✅ Session {session.id} deactivated")
    
    return APIResponse(
        success=True,
        message="Logged out successfully"
    )

@router.post("/logout-all", response_model=APIResponse)
async def logout_all_devices(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Logout from all devices"""
    print(f"\n🚪 LOGOUT ALL - User: {current_user.id}")
    
    # Get all active sessions
    sessions = db.query(UserSession).filter(
        UserSession.user_id == current_user.id,
        UserSession.is_active == True
    ).all()
    
    revoked_count = 0
    for session in sessions:
        if session.access_token:
            token_manager.revoke_token(session.access_token)
        session.is_active = False
        session.terminated_at = datetime.utcnow()
        revoked_count += 1
    
    db.commit()
    
    print(f"✅ Revoked {revoked_count} sessions")
    
    return APIResponse(
        success=True,
        message=f"Logged out from {revoked_count} devices"
    )


@router.post("/verify-otp", response_model=LoginResponse)
async def verify_otp_and_login(
    request: OTPVerify,
    http_request: Request,
    db: Session = Depends(get_db)
):
    """Step 2: Verify OTP with client ID and login"""
    
    print(f"\n🔐 VERIFY OTP REQUEST")
    print(f"  Client ID: {request.client_id}")
    print(f"  Phone: {request.phone}")
    print(f"  OTP: {request.otp_code}")
    
    # Check pending authentication
    pending = otp_manager.get_pending_auth(request.client_id)
    if not pending:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired client ID. Please request a new OTP."
        )
    
    # Verify OTP
    is_valid = otp_manager.verify_otp(request.client_id, request.phone, request.otp_code)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired OTP"
        )
    
    # Get user
    user = get_or_create_user(db, request.phone)
    
    # Mark user as verified
    if not user.is_verified:
        user.is_verified = True
        db.commit()
    
    # Get device info
    user_agent = http_request.headers.get("user-agent", "")
    ip_address = http_request.client.host if http_request.client else "unknown"
    
    # Create or get device
    device = get_or_create_device(
        db, user.id, request.device_name, request.device_type,
        user_agent, ip_address
    )
    
    # CRITICAL: Check if session already exists for this client_id
    existing_session = db.query(UserSession).filter(
        UserSession.client_id == request.client_id
    ).first()
    
    if existing_session:
        # Update existing session
        session = existing_session
        session.device_id = device.id
        session.is_active = True
        session.access_token_expires = datetime.utcnow() + timedelta(minutes=15)
        logger.info(f"Updating existing session {session.id}")
    else:
        # Create new session
        session = UserSession(
            user_id=user.id,
            device_id=device.id,
            client_id=request.client_id,
            access_token_expires=datetime.utcnow() + timedelta(minutes=15),
            is_active=True
        )
        db.add(session)
        logger.info(f"Creating new session for client_id: {request.client_id}")
    
    db.commit()
    db.refresh(session)
    
    # Create access token
    access_token = token_manager.create_access_token(
        data={
            "sub": str(user.id),
            "device_id": device.device_id,
            "session_id": session.id,
            "client_id": request.client_id,
            "fingerprint": device.fingerprint_hash
        }
    )
    
    # Store access token in session
    session.access_token = access_token
    db.commit()
    
    # Update last login and activity
    user.last_login = datetime.utcnow()
    device.last_active = datetime.utcnow()
    db.commit()
    
    # Clear pending authentication
    otp_manager.clear_pending_auth(request.client_id)
    
    print(f"✅ Login successful! Session ID: {session.id}")
    print(f"✅ Access token created: {access_token[:50]}...")
    
    return LoginResponse(
        access_token=access_token,
        expires_in=900,
        client_id=request.client_id
    )