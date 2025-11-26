from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID

from app.db.session import get_db
from app.models.lead import Lead, LeadStatus
from app.models.user import User
from app.core.deps import get_current_user
from app.schemas.lead import (
    LeadResponse, 
    LeadDetailResponse, 
    UpdateLeadStatusRequest,
    AddLeadNoteRequest,
    LeadHistoryResponse
)
from app.services.lead_service import update_lead_status, add_lead_note

router = APIRouter(prefix="/api/leads", tags=["leads"])


@router.get("", response_model=List[LeadResponse])
async def list_leads(
    status_filter: Optional[str] = Query(None, alias="status"),
    list_id: Optional[UUID] = None,
    campaign_slug: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List leads with filters and pagination
    """
    # Build query
    query = select(Lead).where(Lead.client_id == current_user.client_id)
    
    if status_filter:
        query = query.where(Lead.status == status_filter)
    
    if campaign_slug:
        query = query.where(Lead.campaign_slug == campaign_slug)
    
    # TODO: Add list_id filter (requires join with LeadListMembership)
    
    query = query.order_by(Lead.last_interaction_at.desc())
    query = query.offset(skip).limit(limit)
    
    result = await db.execute(query)
    leads = result.scalars().all()
    
    return leads


@router.get("/{lead_id}", response_model=LeadDetailResponse)
async def get_lead(
    lead_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get lead detail with history
    """
    result = await db.execute(
        select(Lead).where(
            Lead.id == lead_id,
            Lead.client_id == current_user.client_id
        )
    )
    lead = result.scalar_one_or_none()
    
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found"
        )
    
    # Fetch history
    from app.models.lead_history import LeadHistory
    history_result = await db.execute(
        select(LeadHistory)
        .where(LeadHistory.lead_id == lead_id)
        .order_by(LeadHistory.created_at.desc())
    )
    history = history_result.scalars().all()
    
    # Convert to response
    lead_dict = {
        "id": lead.id,
        "client_id": lead.client_id,
        "name": lead.name,
        "email": lead.email,
        "phone": lead.phone,
        "campaign_slug": lead.campaign_slug,
        "status": lead.status.value,
        "is_returning": lead.is_returning,
        "score": lead.score,
        "last_interaction_at": lead.last_interaction_at,
        "created_at": lead.created_at,
        "history": [
            {
                "id": h.id,
                "action_type": h.action_type.value,
                "description": h.description,
                "meta_data": h.meta_data,
                "created_at": h.created_at
            }
            for h in history
        ]
    }
    
    return lead_dict


@router.patch("/{lead_id}", response_model=LeadResponse)
async def update_lead(
    lead_id: UUID,
    payload: UpdateLeadStatusRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update lead status
    """
    result = await db.execute(
        select(Lead).where(
            Lead.id == lead_id,
            Lead.client_id == current_user.client_id
        )
    )
    lead = result.scalar_one_or_none()
    
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found"
        )
    
    # Validate status
    try:
        new_status = LeadStatus(payload.status)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status: {payload.status}"
        )
    
    # Update status
    lead = await update_lead_status(db, lead, new_status)
    await db.commit()
    await db.refresh(lead)
    
    return lead


@router.post("/{lead_id}/notes", response_model=LeadHistoryResponse)
async def add_note(
    lead_id: UUID,
    payload: AddLeadNoteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Add a note to lead history
    """
    result = await db.execute(
        select(Lead).where(
            Lead.id == lead_id,
            Lead.client_id == current_user.client_id
        )
    )
    lead = result.scalar_one_or_none()
    
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found"
        )
    
    # Add note
    history_entry = await add_lead_note(db, lead, payload.note)
    await db.commit()
    await db.refresh(history_entry)
    
    return history_entry



