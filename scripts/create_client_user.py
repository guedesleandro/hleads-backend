"""
Script to create a client user
Usage: python scripts/create_client_user.py
"""
import asyncio
import sys
from pathlib import Path
from uuid import UUID

# Add parent directory to path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.user import User, UserRole
from app.models.client import Client
from app.core.security import hash_password


async def create_client_user():
    # List clients
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Client))
        clients = result.scalars().all()
        
        if not clients:
            print("❌ No clients found! Create a client first using create_client.py")
            return
        
        print("\nAvailable clients:")
        for i, client in enumerate(clients, 1):
            print(f"{i}. {client.name} (slug: {client.slug}, id: {client.id})")
        
        client_idx = int(input("\nSelect client number: ")) - 1
        selected_client = clients[client_idx]
        
        email = input("Enter user email: ")
        password = input("Enter password: ")
        password_confirm = input("Confirm password: ")
        
        if password != password_confirm:
            print("❌ Passwords do not match!")
            return
        
        # Check if user already exists
        result = await session.execute(select(User).where(User.email == email))
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            print(f"❌ User with email {email} already exists!")
            return
        
        # Create user
        user = User(
            email=email,
            hashed_password=hash_password(password),
            role=UserRole.CLIENT_ADMIN,
            client_id=selected_client.id
        )
        
        session.add(user)
        await session.commit()
        await session.refresh(user)
        
        print(f"✅ User created successfully!")
        print(f"   Email: {user.email}")
        print(f"   Role: {user.role.value}")
        print(f"   Client: {selected_client.name}")
        print(f"   ID: {user.id}")


if __name__ == "__main__":
    asyncio.run(create_client_user())



