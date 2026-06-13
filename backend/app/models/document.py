"""Document ORM model."""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.db.database import Base

class DocumentType(str, enum.Enum):
    aadhaar          = "aadhaar"
    pan              = "pan"
    salary_slip      = "salary_slip"
    income_cert      = "income_cert"
    employment_cert  = "employment_cert"
    bank_statement   = "bank_statement"
    loan_application = "loan_application"

class Document(Base):
    __tablename__ = "documents"
    id             = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    document_type  = Column(SAEnum(DocumentType), nullable=False)
    file_path      = Column(String(500), nullable=False)
    original_name  = Column(String(255))
    extracted_text = Column(Text)
    processed      = Column(Integer, default=0)  # 0=raw,1=preprocessed,2=ocr-done
    created_at     = Column(DateTime, default=datetime.utcnow)
    application = relationship("Application", back_populates="documents")
