"""
Model de usuários (professores e alunos)
"""
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from core.database import Base


class UserRole(str, enum.Enum):
    """Roles de usuário"""
    PROFESSOR = "professor"
    ALUNO = "aluno"


class User(Base):
    """Model de usuário"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), nullable=False)
    is_active = Column(Boolean, default=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    # students = relationship("Student", back_populates="user", cascade="all, delete-orphan")
    # assessments_created = relationship("Assessment", back_populates="created_by_user")
    # chat_messages = relationship("ChatMessage", back_populates="user")

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"
