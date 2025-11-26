from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.models.client import Client
from app.schemas.lead import WebhookLeadPayload, LeadResponse
from app.services.lead_service import process_webhook_lead

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


@router.post("/{client_slug}", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
async def receive_webhook(
    client_slug: str,
    payload: WebhookLeadPayload,
    db: AsyncSession = Depends(get_db)
):
    """
    Webhook endpoint to receive leads from external sources
    """
    # Find client by slug
    result = await db.execute(select(Client).where(Client.slug == client_slug))
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client with slug '{client_slug}' not found"
        )
    
    # Process lead
    lead = await process_webhook_lead(
        db=db,
        client_id=client.id,
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        campaign_slug=payload.campaign_slug,
        list_slug=payload.list_slug
    )
    
    return lead



