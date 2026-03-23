from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Optional
from app.database import get_db
from app.models import User, Device, Session as UserSession
from app.auth.jwt_handler import token_manager
import logging

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=False)

async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Get current user from access token"""
    
    # Get token from Authorization header
    if not credentials:
        logger.warning("No authorization credentials provided")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated - No token provided",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    logger.info(f"Validating token: {token[:50]}...")
    
    try:
        # Decode and verify token
        payload = token_manager.decode_token(token)
        logger.info(f"Token payload: {payload}")
        
        # Check token type
        if payload.get("type") != "access":
            logger.warning(f"Invalid token type: {payload.get('type')}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type",
            )
        
        # Extract claims
        user_id = payload.get("sub")
        device_id = payload.get("device_id")
        session_id = payload.get("session_id")
        
        if not user_id:
            logger.warning("No user_id in token")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload - missing user_id",
            )
        
        # Find session by token
        session = db.query(UserSession).filter(
            UserSession.access_token == token,
            UserSession.is_active == True
        ).first()
        
        if not session:
            logger.warning(f"No active session found for token")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session not found or inactive",
            )
        
        # Check if token is expired
        if session.access_token_expires < datetime.utcnow():
            logger.warning(f"Token expired at {session.access_token_expires}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
            )
        
        # Get user
        user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
        if not user:
            logger.warning(f"User {user_id} not found or inactive")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive",
            )
        
        # Get device
        device = db.query(Device).filter(Device.device_id == device_id).first()
        if not device:
            logger.warning(f"Device {device_id} not found")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Device not found",
            )
        
        # Check if device is active
        if not device.is_active:
            logger.warning(f"Device {device_id} is inactive")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Device has been revoked",
            )
        
        # Update last active
        device.last_active = datetime.utcnow()
        
        # Extend session expiry if within 5 minutes
        if session.access_token_expires - datetime.utcnow() < timedelta(minutes=5):
            session.access_token_expires = datetime.utcnow() + timedelta(minutes=15)
            logger.info(f"Extended session expiry to {session.access_token_expires}")
        
        db.commit()
        
        logger.info(f"✅ User {user.id} authenticated successfully")
        return user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Authentication error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication credentials: {str(e)}",
        )