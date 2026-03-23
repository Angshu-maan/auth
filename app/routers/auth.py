from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import uuid

from app.database import get_db
from app.models import User, Device, Session as UserSession
from app.schemas import OTPRequest, OTPVerify, APIResponse, LogoutAllRequest
from app.auth.otp_handler import otp_manager, send_sms, get_or_create_user
from app.auth.jwt_handler import token_manager, set_refresh_token_cookie, clear_refresh_token_cookie
from app.auth.dependencies import get_current_user
from app.utils.security import get_device_info
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["authentication"])

@router.post("/send-otp", response_model=APIResponse)
async def send_otp(
    request: OTPRequest,
    db: Session = Depends(get_db)
):
    """Send OTP to user's phone"""
    user = get_or_create_user(db, request.phone)
    
    # Generate OTP
    otp_code = otp_manager.generate_otp()
    
    # Store OTP in memory/Redis (no database)
    otp_manager.store_otp(request.phone, otp_code, request.purpose)
    
    # Send OTP via SMS
    sent = send_sms(request.phone, otp_code)
    if not sent:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send OTP"
        )
    
    return APIResponse(
        success=True,
        message="OTP sent successfully",
        data={"user_id": user.id, "phone": request.phone}
    )

@router.post("/verify-otp")
async def verify_otp_and_login(
    request: OTPVerify,
    response: Response,
    http_request: Request,
    db: Session = Depends(get_db)
):
    """Verify OTP and create tokens"""
    # Get user
    user = db.query(User).filter(User.phone == request.phone).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Verify OTP
    if not otp_manager.verify_otp(request.phone, request.otp_code, "login"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired OTP"
        )
    
    # Mark user as verified
    if not user.is_verified:
        user.is_verified = True
        db.commit()
    
    # Create device
    device_info = get_device_info(
        http_request.headers.get("user-agent", ""),
        http_request.client.host if http_request.client else "unknown"
    )
    
    device = Device(
        user_id=user.id,
        device_id=str(uuid.uuid4()),
        device_name=request.device_name,
        device_type=request.device_type,
        browser=device_info["browser"],
        os=device_info["os"],
        ip_address=device_info["ip_address"],
        user_agent=device_info["user_agent"]
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    
    # Create session
    session = UserSession(
        user_id=user.id,
        device_id=device.id,
        session_id=str(uuid.uuid4()),
        expires_at=datetime.utcnow() + timedelta(days=7),
        is_active=True
    )
    db.add(session)
    db.commit()
    
    # Create tokens
    access_token = token_manager.create_access_token(
        data={
            "sub": str(user.id),
            "device_id": device.device_id,
            "session_id": session.session_id
        }
    )
    
    refresh_token = token_manager.create_refresh_token(
        data={
            "sub": str(user.id),
            "device_id": device.device_id,
            "session_id": session.session_id
        }
    )
    
    # Set refresh token in HTTP-only cookie
    set_refresh_token_cookie(response, refresh_token)
    
    # Update last login
    user.last_login = datetime.utcnow()
    db.commit()
    
    # Return only access token
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": 900
    }

@router.post("/refresh")
async def refresh_access_token(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):
    """Refresh access token using refresh token from cookie"""
    # Get refresh token from cookie
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token not found"
        )
    
    try:
        # Verify refresh token
        payload = token_manager.verify_token(refresh_token, "refresh")
        
        user_id = payload.get("sub")
        device_id = payload.get("device_id")
        session_id = payload.get("session_id")
        
        # Verify user exists
        user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )
        
        # Verify device exists and is active
        device = db.query(Device).filter(
            Device.device_id == device_id,
            Device.is_active == True
        ).first()
        
        if not device:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Device not found or revoked"
            )
        
        # Create new tokens
        new_access_token = token_manager.create_access_token(
            data={
                "sub": user_id,
                "device_id": device_id,
                "session_id": session_id
            }
        )
        
        new_refresh_token = token_manager.create_refresh_token(
            data={
                "sub": user_id,
                "device_id": device_id,
                "session_id": session_id
            }
        )
        
        # Update cookie with new refresh token
        set_refresh_token_cookie(response, new_refresh_token)
        
        return {
            "access_token": new_access_token,
            "token_type": "bearer",
            "expires_in": 900
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Refresh error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )

@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Logout current device"""
    # Get token from header
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
        
        # Revoke token
        token_manager.revoke_token(token)
        
        # Deactivate session
        session_id = request.headers.get("X-Session-ID")
        if session_id:
            session = db.query(UserSession).filter(
                UserSession.session_id == session_id
            ).first()
            if session:
                session.is_active = False
                session.terminated_at = datetime.utcnow()
                db.commit()
    
    # Clear refresh token cookie
    clear_refresh_token_cookie(response)
    
    return APIResponse(
        success=True,
        message="Logged out successfully"
    )

@router.post("/logout-all")
async def logout_all_devices(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Logout from all devices"""
    # Revoke all tokens for this user
    token_manager.revoke_all_user_tokens(str(current_user.id))
    
    # Deactivate all sessions
    sessions = db.query(UserSession).filter(
        UserSession.user_id == current_user.id,
        UserSession.is_active == True
    ).all()
    
    for session in sessions:
        session.is_active = False
        session.terminated_at = datetime.utcnow()
    
    db.commit()
    
    # Clear current refresh token cookie
    clear_refresh_token_cookie(response)
    
    return APIResponse(
        success=True,
        message="Logged out from all devices"
    )