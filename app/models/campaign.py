from sqlalchemy import Column, String, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.session import Base
from app.models.base import UUIDMixin, TimestampMixin


class Campaign(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "campaigns"
    
    name = Column(String, nullable=False)
    slug = Column(String, nullable=False, index=True)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)
    monthly_metrics = Column(JSON, default=dict)  # {YYYY-MM: {impressions, clicks, cost}}
    
    # Relationships
    client = relationship("Client", back_populates="campaigns")

