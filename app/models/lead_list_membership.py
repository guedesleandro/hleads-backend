from sqlalchemy import Column, ForeignKey, DateTime, PrimaryKeyConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db.session import Base


class LeadListMembership(Base):
    __tablename__ = "lead_list_memberships"
    
    lead_id = Column(UUID(as_uuid=True), ForeignKey("leads.id"), nullable=False)
    list_id = Column(UUID(as_uuid=True), ForeignKey("lists.id"), nullable=False)
    joined_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Composite primary key
    __table_args__ = (
        PrimaryKeyConstraint('lead_id', 'list_id'),
    )
    
    # Relationships
    lead = relationship("Lead", back_populates="list_memberships")
    list = relationship("List", back_populates="lead_memberships")

