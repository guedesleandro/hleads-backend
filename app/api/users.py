from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from uuid import UUID
from typing import List
import secrets
import string

from app.db.session import get_db
from app.core.deps import get_current_superadmin
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.models.client import Client
from app.schemas.user import UserResponse, UserCreate, UserCreateResponse, PasswordResetResponse

router = APIRouter()


def generate_password(length: int = 12) -> str:
    """Generate a secure random password"""
    alphabet = string.ascii_letters + string.digits + "!@#$%&*"
    password = ''.join(secrets.choice(alphabet) for _ in range(length))
    return password


@router.get("/clients/{client_id}/users", response_model=List[UserResponse])
async def get_client_users(
    client_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superadmin)
):
    """Get all users for a specific client (superadmin only)"""
    # Verify client exists
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found"
        )
    
    # Get users
    result = await db.execute(
        select(User)
        .where(User.client_id == client_id)
        .order_by(User.email)
    )
    users = result.scalars().all()
    return users


@router.post("/clients/{client_id}/users", response_model=UserCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_client_user(
    client_id: UUID,
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superadmin)
):
    """Create a new user for a client with auto-generated password (superadmin only)"""
    # Verify client exists
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found"
        )
    
    # Verify client_id matches
    if user_data.client_id != client_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Client ID mismatch"
        )
    
    # Check if email already exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )
    
    # Use custom password if provided, otherwise generate one
    if user_data.password:
        plain_password = user_data.password
    else:
        plain_password = generate_password()
    hashed_password = hash_password(plain_password)
    
    # Create user
    new_user = User(
        email=user_data.email,
        hashed_password=hashed_password,
        role=UserRole(user_data.role),
        client_id=client_id
    )
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    # Return user with plain password
    return UserCreateResponse(
        id=new_user.id,
        email=new_user.email,
        role=new_user.role.value,
        client_id=new_user.client_id,
        created_at=new_user.created_at,
        updated_at=new_user.updated_at,
        password=plain_password
    )


@router.post("/users/{user_id}/reset-password", response_model=PasswordResetResponse)
async def reset_user_password(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superadmin)
):
    """Generate a new password for a user (superadmin only)"""
    # Get user
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Don't allow resetting superadmin passwords
    if user.role == UserRole.SUPERADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot reset superadmin password"
        )
    
    # Generate new password
    plain_password = generate_password()
    user.hashed_password = hash_password(plain_password)
    
    await db.commit()
    
    return PasswordResetResponse(
        user_id=user.id,
        email=user.email,
        new_password=plain_password
    )


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superadmin)
):
    """Delete a user (superadmin only)"""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Don't allow deleting superadmins
    if user.role == UserRole.SUPERADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete superadmin users"
        )
    
    # Don't allow deleting yourself
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete your own user"
        )
    
    await db.delete(user)
    await db.commit()
    
    return None

