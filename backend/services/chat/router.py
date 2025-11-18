"""
Chat Service - Chat com IA e busca contextual
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List
from datetime import datetime
import uuid
import openai

from core.database import get_db
from core.security import get_current_user
from core.vectordb import get_vectordb, VectorDBClient
from core.storage import get_s3, S3Client
from core.config import settings
from models.chat import ChatConversation, ChatMessage, DocumentUpload
from schemas.chat import (
    ChatMessageCreate,
    ChatMessageResponse,
    ChatResponse,
    ChatHistoryResponse,
    ChatConversationResponse,
    DocumentUploadResponse,
    ContextSearchRequest,
    ContextSearchResponse,
    ContextSearchResult
)
from workers.tasks.embeddings import generate_embedding
from workers.tasks.llm import generate_completion, generate_completion_with_context
from workers.tasks.documents import process_document

router = APIRouter()

# Configurar OpenAI
openai.api_key = settings.OPENAI_API_KEY


@router.post("/message", response_model=ChatResponse)
async def send_message(
    message_data: ChatMessageCreate,
    db: AsyncSession = Depends(get_db),
    vectordb: VectorDBClient = Depends(get_vectordb),
    current_user: dict = Depends(get_current_user)
):
    """
    Envia uma mensagem e recebe resposta da IA

    Requer autenticação

    - **content**: Mensagem do usuário
    - **conversation_id**: ID da conversa (opcional, cria nova se não fornecido)
    """
    user_id = current_user["user_id"]

    # Buscar ou criar conversa
    if message_data.conversation_id:
        result = await db.execute(
            select(ChatConversation).where(
                ChatConversation.id == message_data.conversation_id,
                ChatConversation.user_id == user_id
            )
        )
        conversation = result.scalar_one_or_none()

        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversa não encontrada"
            )
    else:
        # Criar nova conversa
        conversation = ChatConversation(
            user_id=user_id,
            title=message_data.content[:50],  # Primeiros 50 caracteres como título
            is_active=True
        )
        db.add(conversation)
        await db.commit()
        await db.refresh(conversation)

    # Gerar embedding da mensagem para busca contextual
    try:
        embedding_response = openai.embeddings.create(
            model="text-embedding-ada-002",
            input=message_data.content
        )
        query_embedding = embedding_response.data[0].embedding

        # Buscar contexto relevante
        context_results = await vectordb.search(
            query_embedding=query_embedding,
            top_k=3
        )

        context_documents = [result["text"] for result in context_results]

    except Exception as e:
        # Se falhar, continuar sem contexto
        context_documents = []
        context_results = []

    # Salvar mensagem do usuário
    user_message = ChatMessage(
        conversation_id=conversation.id,
        user_id=user_id,
        role="user",
        content=message_data.content
    )
    db.add(user_message)
    await db.commit()
    await db.refresh(user_message)

    # Gerar resposta da IA
    try:
        if context_documents:
            # Usar contexto
            task_result = generate_completion_with_context.apply_async(
                kwargs={
                    "user_message": message_data.content,
                    "context_documents": context_documents,
                    "system_prompt": "Você é um assistente educacional prestativo. Ajude o usuário com suas dúvidas."
                }
            )
            llm_response = task_result.get(timeout=30)
        else:
            # Sem contexto
            messages = [
                {"role": "system", "content": "Você é um assistente educacional prestativo."},
                {"role": "user", "content": message_data.content}
            ]
            task_result = generate_completion.apply_async(
                args=[messages]
            )
            llm_response = task_result.get(timeout=30)

        assistant_content = llm_response["content"]
        tokens_used = llm_response.get("tokens_used", 0)
        model_used = llm_response.get("model", "unknown")

    except Exception as e:
        assistant_content = f"Desculpe, ocorreu um erro ao processar sua mensagem: {str(e)}"
        tokens_used = 0
        model_used = "error"

    # Salvar resposta da IA
    assistant_message = ChatMessage(
        conversation_id=conversation.id,
        user_id=None,  # Mensagem da IA
        role="assistant",
        content=assistant_content,
        tokens_used=tokens_used,
        model_used=model_used,
        context_used=[r["embedding_id"] for r in context_results] if context_results else None
    )
    db.add(assistant_message)

    # Atualizar conversa
    conversation.last_message_at = datetime.utcnow()

    await db.commit()
    await db.refresh(assistant_message)
    await db.refresh(conversation)

    return {
        "message": ChatMessageResponse.model_validate(assistant_message),
        "conversation": ChatConversationResponse.model_validate(conversation),
        "context_used": [
            {
                "content": r["text"][:200],
                "similarity": r["similarity"],
                "metadata": r["metadata"]
            }
            for r in context_results
        ] if context_results else None
    }


@router.get("/history/{conversation_id}", response_model=ChatHistoryResponse)
async def get_conversation_history(
    conversation_id: int,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Obtém o histórico de uma conversa

    Requer autenticação
    """
    user_id = current_user["user_id"]

    # Buscar conversa
    result = await db.execute(
        select(ChatConversation).where(
            ChatConversation.id == conversation_id,
            ChatConversation.user_id == user_id
        )
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversa não encontrada"
        )

    # Buscar mensagens
    messages_result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.conversation_id == conversation_id)
        .order_by(ChatMessage.created_at.asc())
        .limit(limit)
    )
    messages = messages_result.scalars().all()

    return {
        "conversation": ChatConversationResponse.model_validate(conversation),
        "messages": [ChatMessageResponse.model_validate(m) for m in messages],
        "total_messages": len(messages)
    }


@router.get("/conversations", response_model=List[ChatConversationResponse])
async def list_conversations(
    active_only: bool = True,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Lista todas as conversas do usuário

    Requer autenticação
    """
    user_id = current_user["user_id"]

    query = select(ChatConversation).where(ChatConversation.user_id == user_id)

    if active_only:
        query = query.where(ChatConversation.is_active == True)

    query = query.order_by(ChatConversation.last_message_at.desc()).limit(limit)

    result = await db.execute(query)
    conversations = result.scalars().all()

    return conversations


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    conversation_id: Optional[int] = Form(None),
    db: AsyncSession = Depends(get_db),
    s3: S3Client = Depends(get_s3),
    current_user: dict = Depends(get_current_user)
):
    """
    Upload de documento para o chat

    Requer autenticação

    O documento será processado em background para:
    - Extrair texto
    - Gerar embeddings
    - Disponibilizar para busca contextual
    """
    user_id = current_user["user_id"]

    # Validar tamanho do arquivo (max 10MB)
    MAX_SIZE = 10 * 1024 * 1024
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)

    if file_size > MAX_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Arquivo muito grande. Máximo: 10MB"
        )

    # Gerar nome único para o arquivo
    file_extension = file.filename.split('.')[-1] if '.' in file.filename else ''
    unique_filename = f"uploads/{user_id}/{uuid.uuid4()}.{file_extension}"

    # Upload para S3
    success = s3.upload_file(
        file_obj=file.file,
        object_name=unique_filename,
        content_type=file.content_type,
        metadata={
            "user_id": str(user_id),
            "original_filename": file.filename
        }
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao fazer upload do arquivo"
        )

    # Criar registro no banco
    document = DocumentUpload(
        user_id=user_id,
        conversation_id=conversation_id,
        filename=unique_filename,
        original_filename=file.filename,
        file_path=unique_filename,
        file_size=file_size,
        mime_type=file.content_type,
        is_processed=False,
        processing_status="pending"
    )

    db.add(document)
    await db.commit()
    await db.refresh(document)

    # Enfileirar processamento em background
    process_document.delay(
        document_id=document.id,
        file_path=unique_filename,
        user_id=user_id
    )

    return document


@router.post("/context/search", response_model=ContextSearchResponse)
async def search_context(
    search_request: ContextSearchRequest,
    vectordb: VectorDBClient = Depends(get_vectordb),
    current_user: dict = Depends(get_current_user)
):
    """
    Busca contextual em documentos e conversas anteriores

    Requer autenticação
    """
    try:
        # Gerar embedding da query
        embedding_response = openai.embeddings.create(
            model="text-embedding-ada-002",
            input=search_request.query
        )
        query_embedding = embedding_response.data[0].embedding

        # Buscar no Vector DB
        results = await vectordb.search(
            query_embedding=query_embedding,
            top_k=search_request.top_k
        )

        return {
            "results": [
                ContextSearchResult(
                    content=r["text"],
                    similarity=r["similarity"],
                    metadata=r.get("metadata")
                )
                for r in results
            ],
            "total_found": len(results)
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro na busca contextual: {str(e)}"
        )


@router.delete("/conversation/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Deleta uma conversa

    Requer autenticação
    """
    user_id = current_user["user_id"]

    # Buscar conversa
    result = await db.execute(
        select(ChatConversation).where(
            ChatConversation.id == conversation_id,
            ChatConversation.user_id == user_id
        )
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversa não encontrada"
        )

    # Marcar como inativa (soft delete)
    conversation.is_active = False
    await db.commit()

    return {"message": "Conversa deletada com sucesso"}
