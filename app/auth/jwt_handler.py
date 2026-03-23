from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import HTTPException, status
from app.config import settings
import uuid
import logging

logger = logging.getLogger(__name__)

# In-memory blacklist for revoked tokens
revoked_tokens = {}

class TokenManager:
    """JWT token management"""
    
    @staticmethod
    def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Create access token"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        
        token_id = str(uuid.uuid4())
        to_encode.update({
            "exp": expire,
            "type": "access",
            "jti": token_id,
            "iat": datetime.utcnow()
        })
        
        encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
        logger.info(f"Created access token with jti: {token_id}, expires: {expire}")
        return encoded_jwt
    
    @staticmethod
    def decode_token(token: str) -> Dict[str, Any]:
        """Decode and validate JWT token"""
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            logger.info(f"Decoded token successfully, payload: {payload}")
            
            # Check if token is revoked
            jti = payload.get("jti")
            if jti and jti in revoked_tokens:
                logger.warning(f"Token {jti} is revoked")
                raise JWTError("Token revoked")
            
            return payload
        except JWTError as e:
            logger.error(f"Token decode error: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
            )
    
    @staticmethod
    def verify_token(token: str) -> Dict[str, Any]:
        """Verify token"""
        return TokenManager.decode_token(token)
    
    @staticmethod
    def revoke_token(token: str):
        """Revoke token"""
        try:
            payload = jwt.decode(
                token, 
                settings.SECRET_KEY, 
                algorithms=[settings.ALGORITHM],
                options={"verify_exp": False}
            )
            jti = payload.get("jti")
            exp = payload.get("exp")
            
            if jti and exp:
                revoked_tokens[jti] = datetime.utcnow()
                logger.info(f"Token {jti} revoked")
        except Exception as e:
            logger.error(f"Error revoking token: {e}")

# Singleton instance
token_manager = TokenManager()