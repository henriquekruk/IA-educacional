"""
Model de alunos com informações adicionais
"""
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, Date
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from core.database import Base


class Student(Base):
    """Model de aluno com informações detalhadas"""
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)

    # Informações pessoais
    full_name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    phone = Column(String(50), nullable=True)
    birth_date = Column(Date, nullable=True)

    # Informações acadêmicas
    enrollment_number = Column(String(100), unique=True, index=True, nullable=False)
    class_name = Column(String(100), nullable=False)
    grade_level = Column(String(50), nullable=True)

    # Observações
    notes = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    # user = relationship("User", back_populates="students")
    # assessment_results = relationship("AssessmentResult", back_populates="student")
    # consents = relationship("ConsentRecord", back_populates="student")

    def __repr__(self):
        return f"<Student {self.enrollment_number} - {self.full_name}>"
