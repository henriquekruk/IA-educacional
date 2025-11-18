"""
Model de consentimentos LGPD
"""
from sqlalchemy import Column, String, Integer, Boolean, DateTime, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from core.database import Base


class ConsentType(str, enum.Enum):
    """Tipos de consentimento"""
    DATA_COLLECTION = "data_collection"
    DATA_PROCESSING = "data_processing"
    DATA_SHARING = "data_sharing"
    MARKETING = "marketing"
    AI_PROCESSING = "ai_processing"
    OTHER = "other"


class ConsentStatus(str, enum.Enum):
    """Status do consentimento"""
    GRANTED = "granted"
    DENIED = "denied"
    REVOKED = "revoked"
    EXPIRED = "expired"


class ConsentRecord(Base):
    """Model de registro de consentimento LGPD"""
    __tablename__ = "consent_records"

    id = Column(Integer, primary_key=True, index=True)

    # Relacionamentos
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Informações do consentimento
    consent_type = Column(SQLEnum(ConsentType), nullable=False)
    status = Column(SQLEnum(ConsentStatus), nullable=False, default=ConsentStatus.GRANTED)

    # Detalhes
    purpose = Column(Text, nullable=False)  # Finalidade do consentimento
    description = Column(Text, nullable=True)

    # Datas
    granted_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)

    # Metadados
    ip_address = Column(String(45), nullable=True)  # IPv4 ou IPv6
    user_agent = Column(String(255), nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    # student = relationship("Student", back_populates="consents")

    def __repr__(self):
        return f"<ConsentRecord Student:{self.student_id} Type:{self.consent_type} Status:{self.status}>"
