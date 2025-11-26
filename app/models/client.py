from sqlalchemy import Column, String
from sqlalchemy.orm import relationship
from app.db.session import Base
from app.models.base import UUIDMixin, TimestampMixin


class Client(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "clients"
    
    name = Column(String, nullable=False)
    slug = Column(String, unique=True, nullable=False, index=True)
    
    # Relationships
    users = relationship("User", back_populates="client", cascade="all, delete-orphan")
    campaigns = relationship("Campaign", back_populates="client", cascade="all, delete-orphan")
    leads = relationship("Lead", back_populates="client", cascade="all, delete-orphan")
    lists = relationship("List", back_populates="client", cascade="all, delete-orphan")

