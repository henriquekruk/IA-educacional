"""
Models de chat e conversas com IA
"""
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, Boolean, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from core.database import Base


class ChatConversation(Base):
    """Model de conversa de chat"""
    __tablename__ = "chat_conversations"

    id = Column(Integer, primary_key=True, index=True)

    # Relacionamentos
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    # Informações da conversa
    title = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)

    # Metadados
    metadata = Column(JSON, nullable=True)  # Informações adicionais

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_message_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    # user = relationship("User", back_populates="chat_conversations")
    # messages = relationship("ChatMessage", back_populates="conversation", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<ChatConversation {self.id} - User:{self.user_id}>"


class ChatMessage(Base):
    """Model de mensagem de chat"""
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)

    # Relacionamentos
    conversation_id = Column(Integer, ForeignKey("chat_conversations.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Conteúdo
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)

    # Metadados
    tokens_used = Column(Integer, nullable=True)
    model_used = Column(String(100), nullable=True)
    metadata = Column(JSON, nullable=True)

    # Contexto (embeddings)
    embedding_id = Column(String(255), nullable=True)  # ID no Vector DB
    context_used = Column(JSON, nullable=True)  # Contexto usado para gerar resposta

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    # conversation = relationship("ChatConversation", back_populates="messages")
    # user = relationship("User", back_populates="chat_messages")

    def __repr__(self):
        return f"<ChatMessage {self.id} - {self.role}>"


class DocumentUpload(Base):
    """Model de documento/arquivo carregado"""
    __tablename__ = "document_uploads"

    id = Column(Integer, primary_key=True, index=True)

    # Relacionamentos
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    conversation_id = Column(Integer, ForeignKey("chat_conversations.id", ondelete="SET NULL"), nullable=True)

    # Informações do arquivo
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)  # Path no S3
    file_size = Column(Integer, nullable=False)  # Em bytes
    mime_type = Column(String(100), nullable=True)

    # Processamento
    is_processed = Column(Boolean, default=False)
    processing_status = Column(String(50), default="pending")  # pending, processing, completed, failed
    error_message = Column(Text, nullable=True)

    # Embeddings
    embedding_ids = Column(JSON, nullable=True)  # Lista de IDs no Vector DB

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self):
        return f"<DocumentUpload {self.filename}>"
