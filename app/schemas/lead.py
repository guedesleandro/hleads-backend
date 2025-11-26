from typing import Optional, List
from pydantic import BaseModel, EmailStr
from datetime import datetime
from uuid import UUID


class WebhookLeadPayload(BaseModel):
    name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    campaign_slug: str
    list_slug: Optional[str] = None


class LeadResponse(BaseModel):
    id: UUID
    client_id: UUID
    name: str
    email: Optional[str]
    phone: Optional[str]
    campaign_slug: str
    status: str
    is_returning: bool
    score: int
    last_interaction_at: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True


class LeadHistoryResponse(BaseModel):
    id: UUID
    action_type: str
    description: str
    meta_data: dict
    created_at: datetime
    
    class Config:
        from_attributes = True


class LeadDetailResponse(LeadResponse):
    history: List[LeadHistoryResponse] = []


class UpdateLeadStatusRequest(BaseModel):
    status: str


class AddLeadNoteRequest(BaseModel):
    note: str



