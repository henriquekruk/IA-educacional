"""
Schemas Pydantic para avaliações e resultados
"""
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional
from models.assessment import AssessmentType


# Schemas de Assessment
class AssessmentBase(BaseModel):
    """Base schema para avaliação"""
    title: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = None
    assessment_type: AssessmentType
    max_score: float = Field(default=10.0, gt=0)
    weight: float = Field(default=1.0, gt=0)
    due_date: Optional[datetime] = None
    class_name: str = Field(..., min_length=1, max_length=100)


class AssessmentCreate(AssessmentBase):
    """Schema para criação de avaliação"""
    pass


class AssessmentUpdate(BaseModel):
    """Schema para atualização de avaliação"""
    title: Optional[str] = Field(None, min_length=3, max_length=255)
    description: Optional[str] = None
    assessment_type: Optional[AssessmentType] = None
    max_score: Optional[float] = Field(None, gt=0)
    weight: Optional[float] = Field(None, gt=0)
    due_date: Optional[datetime] = None
    class_name: Optional[str] = Field(None, min_length=1, max_length=100)


class AssessmentResponse(AssessmentBase):
    """Schema de resposta de avaliação"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_by: int
    created_at: datetime
    updated_at: Optional[datetime] = None


# Schemas de AssessmentResult
class AssessmentResultBase(BaseModel):
    """Base schema para resultado"""
    score: float = Field(..., ge=0)
    feedback: Optional[str] = None


class AssessmentResultCreate(AssessmentResultBase):
    """Schema para criação de resultado"""
    assessment_id: int
    student_id: int


class AssessmentResultUpdate(BaseModel):
    """Schema para atualização de resultado"""
    score: Optional[float] = Field(None, ge=0)
    feedback: Optional[str] = None


class AssessmentResultResponse(AssessmentResultBase):
    """Schema de resposta de resultado"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    assessment_id: int
    student_id: int
    graded_at: Optional[datetime] = None
    graded_by: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


# Schema de estatísticas
class AssessmentStatistics(BaseModel):
    """Schema de estatísticas de avaliação"""
    assessment_id: int
    total_students: int
    graded_count: int
    pending_count: int
    average_score: float
    median_score: float
    min_score: float
    max_score: float
    std_deviation: float


# Schemas de listagem
class AssessmentListResponse(BaseModel):
    """Schema de resposta de listagem de avaliações"""
    items: list[AssessmentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class AssessmentResultListResponse(BaseModel):
    """Schema de resposta de listagem de resultados"""
    items: list[AssessmentResultResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
