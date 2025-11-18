"""
Schemas Pydantic para consentimentos LGPD
"""
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional
from models.consent import ConsentType, ConsentStatus


# Schemas Base
class ConsentRecordBase(BaseModel):
    """Base schema para consentimento"""
    consent_type: ConsentType
    purpose: str = Field(..., min_length=10)
    description: Optional[str] = None
    expires_at: Optional[datetime] = None


class ConsentRecordCreate(ConsentRecordBase):
    """Schema para criação de consentimento"""
    student_id: int
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None


class ConsentRecordUpdate(BaseModel):
    """Schema para atualização de consentimento"""
    status: ConsentStatus
    description: Optional[str] = None


class ConsentRecordResponse(ConsentRecordBase):
    """Schema de resposta de consentimento"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    user_id: Optional[int] = None
    status: ConsentStatus
    granted_at: datetime
    revoked_at: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


class ConsentRecordListResponse(BaseModel):
    """Schema de resposta de listagem de consentimentos"""
    items: list[ConsentRecordResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ConsentRevoke(BaseModel):
    """Schema para revogar consentimento"""
    reason: Optional[str] = None
