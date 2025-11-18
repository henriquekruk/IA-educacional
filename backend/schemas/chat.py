"""
Schemas Pydantic para chat e conversas
"""
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List, Dict, Any


# Schemas de Conversation
class ChatConversationBase(BaseModel):
    """Base schema para conversa"""
    title: Optional[str] = Field(None, max_length=255)


class ChatConversationCreate(ChatConversationBase):
    """Schema para criação de conversa"""
    pass


class ChatConversationResponse(ChatConversationBase):
    """Schema de resposta de conversa"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    last_message_at: Optional[datetime] = None


# Schemas de Message
class ChatMessageBase(BaseModel):
    """Base schema para mensagem"""
    content: str = Field(..., min_length=1)


class ChatMessageCreate(ChatMessageBase):
    """Schema para criação de mensagem"""
    conversation_id: Optional[int] = None  # Se None, cria nova conversa


class ChatMessageResponse(ChatMessageBase):
    """Schema de resposta de mensagem"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    user_id: Optional[int] = None
    role: str  # user, assistant, system
    tokens_used: Optional[int] = None
    model_used: Optional[str] = None
    created_at: datetime


class ChatResponse(BaseModel):
    """Schema de resposta do chat (mensagem + conversa)"""
    message: ChatMessageResponse
    conversation: ChatConversationResponse
    context_used: Optional[List[Dict[str, Any]]] = None


# Schema para histórico
class ChatHistoryResponse(BaseModel):
    """Schema de histórico de conversa"""
    conversation: ChatConversationResponse
    messages: List[ChatMessageResponse]
    total_messages: int


# Schemas de Document Upload
class DocumentUploadBase(BaseModel):
    """Base schema para upload"""
    conversation_id: Optional[int] = None


class DocumentUploadResponse(BaseModel):
    """Schema de resposta de upload"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    conversation_id: Optional[int] = None
    filename: str
    original_filename: str
    file_size: int
    mime_type: Optional[str] = None
    is_processed: bool
    processing_status: str
    created_at: datetime
    processed_at: Optional[datetime] = None


# Schema para busca contextual
class ContextSearchRequest(BaseModel):
    """Schema para busca de contexto"""
    query: str = Field(..., min_length=3)
    top_k: int = Field(default=5, ge=1, le=20)
    conversation_id: Optional[int] = None


class ContextSearchResult(BaseModel):
    """Schema de resultado de busca contextual"""
    content: str
    similarity: float
    metadata: Optional[Dict[str, Any]] = None


class ContextSearchResponse(BaseModel):
    """Schema de resposta de busca contextual"""
    results: List[ContextSearchResult]
    total_found: int
