"""
Script to create a superadmin user
Usage: python scripts/create_superuser.py
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.user import User, UserRole
from app.core.security import hash_password


async def create_superuser():
    email = input("Enter superadmin email: ")
    password = input("Enter password: ")
    password_confirm = input("Confirm password: ")
    
    if password != password_confirm:
        print("❌ Passwords do not match!")
        return
    
    async with AsyncSessionLocal() as session:
        # Check if user already exists
        result = await session.execute(select(User).where(User.email == email))
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            print(f"❌ User with email {email} already exists!")
            return
        
        # Create superuser
        superuser = User(
            email=email,
            hashed_password=hash_password(password),
            role=UserRole.SUPERADMIN,
            client_id=None
        )
        
        session.add(superuser)
        await session.commit()
        await session.refresh(superuser)
        
        print(f"✅ Superadmin created successfully!")
        print(f"   Email: {superuser.email}")
        print(f"   ID: {superuser.id}")
        print(f"   Role: {superuser.role.value}")


if __name__ == "__main__":
    asyncio.run(create_superuser())

