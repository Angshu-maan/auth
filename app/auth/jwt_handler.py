from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import HTTPException, status, Response
from app.config import settings
import uuid
import logging

logger = logging.getLogger(__name__)

# In-memory blacklist for revoked tokens (for immediate revocation)
# In production, use Redis with TTL
revoked_tokens = {}

class TokenManager:
    """Stateless JWT token management"""
    
    @staticmethod
    def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Create stateless access token"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        
        # Add token ID and type
        token_id = str(uuid.uuid4())
        to_encode.update({
            "exp": expire,
            "type": "access",
            "jti": token_id,
            "iat": datetime.utcnow()
        })
        
        encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
        return encoded_jwt
    
    @staticmethod
    def create_refresh_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Create stateless refresh token"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        
        token_id = str(uuid.uuid4())
        to_encode.update({
            "exp": expire,
            "type": "refresh",
            "jti": token_id,
            "iat": datetime.utcnow()
        })
        
        encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
        return encoded_jwt
    
    @staticmethod
    def decode_token(token: str) -> Dict[str, Any]:
        """Decode and validate JWT token"""
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            
            # Check if token is revoked (optional - for immediate logout)
            jti = payload.get("jti")
            if jti and jti in revoked_tokens:
                raise JWTError("Token revoked")
            
            return payload
        except JWTError as e:
            logger.error(f"Token decode error: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    @staticmethod
    def verify_token(token: str, token_type: str = "access") -> Dict[str, Any]:
        """Verify token type and validity"""
        payload = TokenManager.decode_token(token)
        if payload.get("type") != token_type:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid {token_type} token",
            )
        return payload
    
    @staticmethod
    def revoke_token(token: str):
        """Revoke token immediately (add to blacklist)"""
        try:
            payload = jwt.decode(
                token, 
                settings.SECRET_KEY, 
                algorithms=[settings.ALGORITHM],
                options={"verify_exp": False}  # Don't check expiry for revocation
            )
            jti = payload.get("jti")
            exp = payload.get("exp")
            
            if jti and exp:
                # Store in blacklist until token would have expired
                revoked_tokens[jti] = datetime.utcnow()
                logger.info(f"Token {jti} revoked")
        except Exception as e:
            logger.error(f"Error revoking token: {e}")
    
    @staticmethod
    def revoke_all_user_tokens(user_id: str):
        """Revoke all tokens for a user (add to blacklist with pattern)"""
        revoked_tokens[f"user:{user_id}:all"] = datetime.utcnow()
        logger.info(f"All tokens revoked for user {user_id}")
    
    @staticmethod
    def is_token_revoked(jti: str, user_id: Optional[str] = None) -> bool:
        """Check if token is revoked"""
        if jti and jti in revoked_tokens:
            return True
        
        if user_id and f"user:{user_id}:all" in revoked_tokens:
            return True
        
        return False
    
    @staticmethod
    def set_refresh_token_cookie(response: Response, refresh_token: str):
        """Set refresh token as HTTP-only cookie"""
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=not settings.DEBUG,
            samesite="lax",
            max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
            path="/auth/refresh",
        )
    
    @staticmethod
    def clear_refresh_token_cookie(response: Response):
        """Clear refresh token cookie"""
        response.delete_cookie(
            key="refresh_token",
            path="/auth/refresh",
            httponly=True,
            secure=not settings.DEBUG,
            samesite="lax"
        )

# Create singleton instance
token_manager = TokenManager()

# For backward compatibility
create_access_token = token_manager.create_access_token
create_refresh_token = token_manager.create_refresh_token
decode_token = token_manager.decode_token
verify_token = token_manager.verify_token
set_refresh_token_cookie = token_manager.set_refresh_token_cookie
clear_refresh_token_cookie = token_manager.clear_refresh_token_cookie