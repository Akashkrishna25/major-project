"""Pydantic schemas for Application."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from app.models.application import ApplicationStatus

class ApplicationCreate(BaseModel):
    loan_amount: float
    applicant_name: Optional[str] = None

class ApplicationOut(BaseModel):
    id: int
    user_id: int
    applicant_name: Optional[str]
    loan_amount: float
    status: ApplicationStatus
    created_at: datetime
    class Config:
        from_attributes = True
