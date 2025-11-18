"""
Schemas Pydantic para usuários
"""
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from datetime import datetime
from typing import Optional
from models.user import UserRole


# Schemas Base
class UserBase(BaseModel):
    """Base schema para usuário"""
    email: EmailStr
    full_name: str = Field(..., min_length=3, max_length=255)
    role: UserRole


class UserCreate(UserBase):
    """Schema para criação de usuário"""
    password: str = Field(..., min_length=6, max_length=100)


class UserUpdate(BaseModel):
    """Schema para atualização de usuário"""
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, min_length=3, max_length=255)
    password: Optional[str] = Field(None, min_length=6, max_length=100)
    is_active: Optional[bool] = None


class UserInDB(UserBase):
    """Schema de usuário no banco"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    last_login: Optional[datetime] = None


class UserResponse(UserBase):
    """Schema de resposta de usuário (sem senha)"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None


# Schemas de autenticação
class UserLogin(BaseModel):
    """Schema para login"""
    email: EmailStr
    password: str


class Token(BaseModel):
    """Schema de token JWT"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefresh(BaseModel):
    """Schema para refresh de token"""
    refresh_token: str


class TokenData(BaseModel):
    """Schema dos dados do token"""
    user_id: int
    email: str
    role: UserRole
    exp: datetime
