"""
Models de avaliações e resultados
"""
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from core.database import Base


class AssessmentType(str, enum.Enum):
    """Tipos de avaliação"""
    PROVA = "prova"
    TRABALHO = "trabalho"
    ATIVIDADE = "atividade"
    PROJETO = "projeto"
    PARTICIPACAO = "participacao"
    OUTRO = "outro"


class Assessment(Base):
    """Model de avaliação"""
    __tablename__ = "assessments"

    id = Column(Integer, primary_key=True, index=True)

    # Informações básicas
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    assessment_type = Column(SQLEnum(AssessmentType), nullable=False)

    # Configurações
    max_score = Column(Float, default=10.0, nullable=False)
    weight = Column(Float, default=1.0, nullable=False)  # Peso na média

    # Datas
    due_date = Column(DateTime(timezone=True), nullable=True)

    # Relacionamentos
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    class_name = Column(String(100), nullable=False)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    # created_by_user = relationship("User", back_populates="assessments_created")
    # results = relationship("AssessmentResult", back_populates="assessment", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Assessment {self.title} ({self.assessment_type})>"


class AssessmentResult(Base):
    """Model de resultado de avaliação"""
    __tablename__ = "assessment_results"

    id = Column(Integer, primary_key=True, index=True)

    # Relacionamentos
    assessment_id = Column(Integer, ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False)

    # Resultado
    score = Column(Float, nullable=False)
    feedback = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    graded_at = Column(DateTime(timezone=True), nullable=True)
    graded_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Relationships
    # assessment = relationship("Assessment", back_populates="results")
    # student = relationship("Student", back_populates="assessment_results")

    def __repr__(self):
        return f"<AssessmentResult Assessment:{self.assessment_id} Student:{self.student_id} Score:{self.score}>"
