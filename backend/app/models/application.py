"""Loan Application ORM model."""
from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.db.database import Base

class ApplicationStatus(str, enum.Enum):
    pending       = "pending"
    approved      = "approved"
    rejected      = "rejected"
    manual_review = "manual_review"

class Application(Base):
    __tablename__ = "applications"
    id             = Column(Integer, primary_key=True, index=True)
    user_id        = Column(Integer, ForeignKey("users.id"), nullable=False)
    applicant_name = Column(String(255))
    loan_amount    = Column(Float, nullable=False)
    status         = Column(SAEnum(ApplicationStatus), default=ApplicationStatus.pending)
    created_at     = Column(DateTime, default=datetime.utcnow)
    updated_at     = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user      = relationship("User", back_populates="applications")
    documents = relationship("Document", back_populates="application", cascade="all, delete-orphan")
    report    = relationship("VerificationReport", back_populates="application", uselist=False,
                             cascade="all, delete-orphan")
