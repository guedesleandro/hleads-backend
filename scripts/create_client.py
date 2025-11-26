"""
Script to create a client
Usage: python scripts/create_client.py
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.db.session import AsyncSessionLocal
from app.models.client import Client


async def create_client():
    name = input("Enter client name: ")
    slug = input("Enter client slug (URL-friendly): ")
    
    async with AsyncSessionLocal() as session:
        # Check if slug already exists
        from sqlalchemy import select
        result = await session.execute(select(Client).where(Client.slug == slug))
        existing = result.scalar_one_or_none()
        
        if existing:
            print(f"❌ Client with slug '{slug}' already exists!")
            return
        
        # Create client
        client = Client(
            name=name,
            slug=slug
        )
        
        session.add(client)
        await session.commit()
        await session.refresh(client)
        
        print(f"✅ Client created successfully!")
        print(f"   Name: {client.name}")
        print(f"   Slug: {client.slug}")
        print(f"   ID: {client.id}")
        print(f"\n   Use this ID to create users for this client.")


if __name__ == "__main__":
    asyncio.run(create_client())



