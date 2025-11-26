from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from uuid import UUID
from typing import List

from app.db.session import get_db
from app.core.deps import get_current_superadmin
from app.models.user import User
from app.models.client import Client
from app.schemas.client import ClientResponse, ClientCreate, ClientUpdate

router = APIRouter()


@router.get("/clients", response_model=List[ClientResponse])
async def get_clients(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superadmin)
):
    """Get all clients (superadmin only)"""
    result = await db.execute(select(Client).order_by(Client.name))
    clients = result.scalars().all()
    return clients


@router.get("/clients/{client_id}", response_model=ClientResponse)
async def get_client(
    client_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superadmin)
):
    """Get a specific client by ID (superadmin only)"""
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found"
        )
    
    return client


@router.post("/clients", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
async def create_client(
    client_data: ClientCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superadmin)
):
    """Create a new client (superadmin only)"""
    # Check if slug already exists
    result = await db.execute(select(Client).where(Client.slug == client_data.slug))
    existing_client = result.scalar_one_or_none()
    
    if existing_client:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Client with this slug already exists"
        )
    
    # Create new client
    new_client = Client(**client_data.model_dump())
    db.add(new_client)
    await db.commit()
    await db.refresh(new_client)
    
    return new_client


@router.patch("/clients/{client_id}", response_model=ClientResponse)
async def update_client(
    client_id: UUID,
    client_data: ClientUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superadmin)
):
    """Update a client (superadmin only)"""
    # Get existing client
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found"
        )
    
    # Check if new slug already exists (if slug is being updated)
    if client_data.slug and client_data.slug != client.slug:
        result = await db.execute(select(Client).where(Client.slug == client_data.slug))
        existing_client = result.scalar_one_or_none()
        
        if existing_client:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Client with this slug already exists"
            )
    
    # Update client fields
    update_data = client_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(client, field, value)
    
    await db.commit()
    await db.refresh(client)
    
    return client


@router.delete("/clients/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_client(
    client_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superadmin)
):
    """Delete a client and all related data (superadmin only)"""
    from app.models.lead import Lead
    from app.models.campaign import Campaign
    from app.models.list import List
    from app.models.lead_history import LeadHistory
    from app.models.lead_list_membership import LeadListMembership
    
    # Get client
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found"
        )
    
    # Delete all lead history for leads of this client
    await db.execute(
        delete(LeadHistory).where(
            LeadHistory.lead_id.in_(
                select(Lead.id).where(Lead.client_id == client_id)
            )
        )
    )
    
    # Delete all lead list memberships for leads of this client
    await db.execute(
        delete(LeadListMembership).where(
            LeadListMembership.lead_id.in_(
                select(Lead.id).where(Lead.client_id == client_id)
            )
        )
    )
    
    # Delete all leads
    await db.execute(delete(Lead).where(Lead.client_id == client_id))
    
    # Delete all lists
    await db.execute(delete(List).where(List.client_id == client_id))
    
    # Delete all campaigns
    await db.execute(delete(Campaign).where(Campaign.client_id == client_id))
    
    # Delete all users
    await db.execute(delete(User).where(User.client_id == client_id))
    
    # Finally, delete the client
    await db.delete(client)
    await db.commit()
    
    return None

