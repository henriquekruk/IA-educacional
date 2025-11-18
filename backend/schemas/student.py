"""
Schemas Pydantic para alunos
"""
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from datetime import datetime, date
from typing import Optional


# Schemas Base
class StudentBase(BaseModel):
    """Base schema para aluno"""
    full_name: str = Field(..., min_length=3, max_length=255)
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=50)
    birth_date: Optional[date] = None
    enrollment_number: str = Field(..., min_length=1, max_length=100)
    class_name: str = Field(..., min_length=1, max_length=100)
    grade_level: Optional[str] = Field(None, max_length=50)
    notes: Optional[str] = None


class StudentCreate(StudentBase):
    """Schema para criação de aluno"""
    user_id: Optional[int] = None


class StudentUpdate(BaseModel):
    """Schema para atualização de aluno"""
    full_name: Optional[str] = Field(None, min_length=3, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    birth_date: Optional[date] = None
    class_name: Optional[str] = Field(None, min_length=1, max_length=100)
    grade_level: Optional[str] = Field(None, max_length=50)
    notes: Optional[str] = None


class StudentResponse(StudentBase):
    """Schema de resposta de aluno"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


# Schema para listagem paginada
class StudentListResponse(BaseModel):
    """Schema de resposta de listagem de alunos"""
    items: list[StudentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
