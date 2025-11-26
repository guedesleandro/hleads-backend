import enum
from sqlalchemy import Column, String, Enum, ForeignKey, Boolean, Integer, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db.session import Base
from app.models.base import UUIDMixin, TimestampMixin


class LeadStatus(str, enum.Enum):
    NEW = "new"
    CONTACTED = "contacted"
    RETURNING = "returning"
    CONVERTED = "converted"
    LOST = "lost"


class Lead(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "leads"
    
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)
    name = Column(String, nullable=False)
    email = Column(String, nullable=True, index=True)
    phone = Column(String, nullable=True, index=True)
    campaign_slug = Column(String, nullable=False, index=True)
    status = Column(Enum(LeadStatus), nullable=False, default=LeadStatus.NEW)
    is_returning = Column(Boolean, default=False, nullable=False)
    score = Column(Integer, default=0, nullable=False)
    last_interaction_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    client = relationship("Client", back_populates="leads")
    list_memberships = relationship("LeadListMembership", back_populates="lead", cascade="all, delete-orphan")
    history = relationship("LeadHistory", back_populates="lead", cascade="all, delete-orphan", order_by="LeadHistory.created_at.desc()")

