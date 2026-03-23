from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models import User, Device
from app.schemas import UserResponse, DeviceInfo, APIResponse
from app.auth.dependencies import get_current_user

router = APIRouter(prefix="/user", tags=["user"])

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current user information"""
    # Get user devices
    devices = db.query(Device).filter(Device.user_id == current_user.id).all()
    
    device_list = []
    for device in devices:
        device_list.append(DeviceInfo(
            device_id=device.device_id,
            device_name=device.device_name,
            device_type=device.device_type,
            browser=device.browser,
            os=device.os,
            last_active=device.last_active,
            is_active=device.is_active
        ))
    
    return UserResponse(
        id=current_user.id,
        phone=current_user.phone,
        is_active=current_user.is_active,
        is_verified=current_user.is_verified,
        created_at=current_user.created_at,
        devices=device_list
    )

@router.get("/devices", response_model=List[DeviceInfo])
async def get_devices(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all devices for current user"""
    devices = db.query(Device).filter(Device.user_id == current_user.id).all()
    
    return [
        DeviceInfo(
            device_id=device.device_id,
            device_name=device.device_name,
            device_type=device.device_type,
            browser=device.browser,
            os=device.os,
            last_active=device.last_active,
            is_active=device.is_active
        )
        for device in devices
    ]

@router.delete("/devices/{device_id}", response_model=APIResponse)
async def revoke_device(
    device_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Revoke a specific device (logout from that device)"""
    device = db.query(Device).filter(
        Device.device_id == device_id,
        Device.user_id == current_user.id
    ).first()
    
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    # Deactivate device
    device.is_active = False
    
    # Deactivate all sessions for this device
    from app.models import Session as UserSession
    sessions = db.query(UserSession).filter(
        UserSession.device_id == device.id,
        UserSession.is_active == True
    ).all()
    
    for session in sessions:
        session.is_active = False
        session.terminated_at = datetime.utcnow()
    
    db.commit()
    
    return APIResponse(
        success=True,
        message=f"Device {device.device_name} has been revoked"
    )