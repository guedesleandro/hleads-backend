"""
Lead service - business logic for lead management
"""
from typing import Optional, Tuple
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from uuid import UUID

from app.models.lead import Lead, LeadStatus
from app.models.list import List
from app.models.lead_list_membership import LeadListMembership
from app.models.lead_history import LeadHistory, HistoryActionType
from app.services.deduplication import normalize_email, normalize_phone


async def get_or_create_lead(
    db: AsyncSession,
    client_id: UUID,
    name: str,
    email: Optional[str],
    phone: Optional[str],
    campaign_slug: str
) -> Tuple[Lead, bool]:
    """
    Get existing lead or create new one
    Returns: (lead, is_new)
    """
    # Normalize for search
    email_norm = normalize_email(email) if email else None
    phone_norm = normalize_phone(phone) if phone else None
    
    # Search for existing lead by email or phone
    query = select(Lead).where(Lead.client_id == client_id)
    
    if email_norm:
        query = query.where(Lead.email == email_norm)
    elif phone_norm:
        query = query.where(Lead.phone == phone_norm)
    else:
        # If no email or phone, always create new
        new_lead = Lead(
            client_id=client_id,
            name=name,
            email=email_norm,
            phone=phone_norm,
            campaign_slug=campaign_slug,
            status=LeadStatus.NEW,
            is_returning=False,
            score=0,
            last_interaction_at=datetime.utcnow()
        )
        db.add(new_lead)
        await db.flush()
        return new_lead, True
    
    result = await db.execute(query)
    existing_lead = result.scalar_one_or_none()
    
    if existing_lead:
        # Lead exists - mark as returning
        return existing_lead, False
    else:
        # Create new lead
        new_lead = Lead(
            client_id=client_id,
            name=name,
            email=email_norm,
            phone=phone_norm,
            campaign_slug=campaign_slug,
            status=LeadStatus.NEW,
            is_returning=False,
            score=0,
            last_interaction_at=datetime.utcnow()
        )
        db.add(new_lead)
        await db.flush()
        return new_lead, True


async def add_lead_to_list(
    db: AsyncSession,
    lead: Lead,
    list_slug: str
) -> bool:
    """
    Add lead to a list if not already member
    Returns: True if added, False if already member
    """
    # Find list by slug and client_id
    result = await db.execute(
        select(List).where(
            List.client_id == lead.client_id,
            List.slug == list_slug
        )
    )
    list_obj = result.scalar_one_or_none()
    
    if not list_obj:
        # Create list if doesn't exist
        list_obj = List(
            client_id=lead.client_id,
            name=list_slug.replace("_", " ").title(),
            slug=list_slug
        )
        db.add(list_obj)
        await db.flush()
    
    # Check if already member
    result = await db.execute(
        select(LeadListMembership).where(
            LeadListMembership.lead_id == lead.id,
            LeadListMembership.list_id == list_obj.id
        )
    )
    existing = result.scalar_one_or_none()
    
    if existing:
        return False
    
    # Add to list
    membership = LeadListMembership(
        lead_id=lead.id,
        list_id=list_obj.id,
        joined_at=datetime.utcnow()
    )
    db.add(membership)
    return True


async def log_history(
    db: AsyncSession,
    lead_id: UUID,
    action_type: HistoryActionType,
    description: str,
    meta_data: Optional[dict] = None
):
    """Log an action in lead history"""
    history = LeadHistory(
        lead_id=lead_id,
        action_type=action_type,
        description=description,
        meta_data=meta_data or {}
    )
    db.add(history)


async def update_lead_status(
    db: AsyncSession,
    lead: Lead,
    new_status: LeadStatus
) -> Lead:
    """Update lead status and log to history"""
    old_status = lead.status
    lead.status = new_status
    lead.last_interaction_at = datetime.utcnow()
    
    await log_history(
        db,
        lead.id,
        HistoryActionType.STATUS_CHANGE,
        f"Status alterado de {old_status.value} para {new_status.value}",
        {"old_status": old_status.value, "new_status": new_status.value}
    )
    
    return lead


async def add_lead_note(
    db: AsyncSession,
    lead: Lead,
    note: str
) -> LeadHistory:
    """Add a note to lead history"""
    lead.last_interaction_at = datetime.utcnow()
    
    await log_history(
        db,
        lead.id,
        HistoryActionType.NOTE,
        note
    )
    
    await db.flush()
    
    # Return the created history entry
    result = await db.execute(
        select(LeadHistory)
        .where(LeadHistory.lead_id == lead.id)
        .order_by(LeadHistory.created_at.desc())
        .limit(1)
    )
    return result.scalar_one()


async def process_webhook_lead(
    db: AsyncSession,
    client_id: UUID,
    name: str,
    email: Optional[str],
    phone: Optional[str],
    campaign_slug: str,
    list_slug: Optional[str] = None
) -> Lead:
    """
    Process a lead from webhook
    Handles deduplication, list assignment, and history logging
    """
    # Get or create lead
    lead, is_new = await get_or_create_lead(
        db, client_id, name, email, phone, campaign_slug
    )
    
    if is_new:
        # New lead
        await log_history(
            db,
            lead.id,
            HistoryActionType.LIST_JOIN,
            f"Lead criado via campanha {campaign_slug}",
            {"campaign_slug": campaign_slug}
        )
    else:
        # Returning lead
        lead.is_returning = True
        lead.status = LeadStatus.RETURNING
        lead.score += 10  # Increment score for returning
        lead.last_interaction_at = datetime.utcnow()
        
        await log_history(
            db,
            lead.id,
            HistoryActionType.RETURNING_DETECTED,
            f"Lead retornou via campanha {campaign_slug}",
            {"campaign_slug": campaign_slug, "score_increment": 10}
        )
    
    # Add to list if specified
    if list_slug:
        added = await add_lead_to_list(db, lead, list_slug)
        if added:
            await log_history(
                db,
                lead.id,
                HistoryActionType.LIST_JOIN,
                f"Adicionado à lista {list_slug}",
                {"list_slug": list_slug}
            )
    
    await db.commit()
    await db.refresh(lead)
    
    return lead

