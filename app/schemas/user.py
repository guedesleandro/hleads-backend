from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from uuid import UUID


class UserBase(BaseModel):
    email: EmailStr
    role: str = Field(..., pattern="^(superadmin|client_admin|client_staff)$")


class UserCreate(BaseModel):
    email: EmailStr
    role: str = Field(..., pattern="^(client_admin|client_staff)$")
    client_id: UUID
    password: str | None = None


class UserResponse(BaseModel):
    id: UUID
    email: str
    role: str
    client_id: UUID | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class UserCreateResponse(UserResponse):
    """Response when creating a user - includes generated password"""
    password: str


class PasswordResetResponse(BaseModel):
    """Response when resetting a user's password"""
    user_id: UUID
    email: str
    new_password: str

