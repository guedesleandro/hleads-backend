import enum
from sqlalchemy import Column, String, Enum, ForeignKey, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.session import Base
from app.models.base import UUIDMixin, TimestampMixin


class HistoryActionType(str, enum.Enum):
    STATUS_CHANGE = "status_change"
    NOTE = "note"
    LIST_JOIN = "list_join"
    RETURNING_DETECTED = "returning_detected"


class LeadHistory(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "lead_history"
    
    lead_id = Column(UUID(as_uuid=True), ForeignKey("leads.id"), nullable=False)
    action_type = Column(Enum(HistoryActionType), nullable=False)
    description = Column(Text, nullable=False)
    meta_data = Column(JSON, default=dict)
    
    # Relationships
    lead = relationship("Lead", back_populates="history")

