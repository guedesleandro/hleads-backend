from sqlalchemy import Column, String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.session import Base
from app.models.base import UUIDMixin, TimestampMixin


class List(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "lists"
    
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)
    name = Column(String, nullable=False)
    slug = Column(String, nullable=False, index=True)
    
    # Relationships
    client = relationship("Client", back_populates="lists")
    lead_memberships = relationship("LeadListMembership", back_populates="list", cascade="all, delete-orphan")

