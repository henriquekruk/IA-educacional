"""
Privacy Service - Gerenciamento de consentimentos LGPD
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime
from typing import Optional
import math

from core.database import get_db
from core.security import get_current_professor, get_current_user
from models.consent import ConsentRecord, ConsentStatus
from schemas.consent import (
    ConsentRecordCreate,
    ConsentRecordUpdate,
    ConsentRecordResponse,
    ConsentRecordListResponse,
    ConsentRevoke
)

router = APIRouter()


@router.get("/consent", response_model=ConsentRecordListResponse)
async def list_consents(
    page: int = Query(1, ge=1, description="Número da página"),
    page_size: int = Query(20, ge=1, le=100, description="Itens por página"),
    student_id: Optional[int] = Query(None, description="Filtrar por aluno"),
    consent_type: Optional[str] = Query(None, description="Filtrar por tipo"),
    status_filter: Optional[ConsentStatus] = Query(None, alias="status", description="Filtrar por status"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_professor)
):
    """
    Lista consentimentos com paginação

    Requer autenticação de professor

    - **page**: Número da página (padrão: 1)
    - **page_size**: Itens por página (padrão: 20)
    - **student_id**: Filtrar por aluno (opcional)
    - **consent_type**: Filtrar por tipo de consentimento (opcional)
    - **status**: Filtrar por status (opcional)
    """
    # Construir query
    query = select(ConsentRecord)

    # Aplicar filtros
    if student_id:
        query = query.where(ConsentRecord.student_id == student_id)

    if consent_type:
        query = query.where(ConsentRecord.consent_type == consent_type)

    if status_filter:
        query = query.where(ConsentRecord.status == status_filter)

    # Contar total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Calcular paginação
    offset = (page - 1) * page_size
    total_pages = math.ceil(total / page_size)

    # Buscar consentimentos
    query = query.offset(offset).limit(page_size).order_by(ConsentRecord.created_at.desc())
    result = await db.execute(query)
    consents = result.scalars().all()

    return {
        "items": [ConsentRecordResponse.model_validate(c) for c in consents],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages
    }


@router.get("/consent/{consent_id}", response_model=ConsentRecordResponse)
async def get_consent(
    consent_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_professor)
):
    """
    Busca um consentimento específico

    Requer autenticação de professor
    """
    result = await db.execute(
        select(ConsentRecord).where(ConsentRecord.id == consent_id)
    )
    consent = result.scalar_one_or_none()

    if not consent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consentimento com ID {consent_id} não encontrado"
        )

    return consent


@router.post("/consent", response_model=ConsentRecordResponse, status_code=status.HTTP_201_CREATED)
async def create_consent(
    consent_data: ConsentRecordCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Registra um novo consentimento

    Requer autenticação

    - **student_id**: ID do aluno
    - **consent_type**: Tipo de consentimento
    - **purpose**: Finalidade do consentimento
    - **description**: Descrição adicional (opcional)
    - **expires_at**: Data de expiração (opcional)
    """
    # Capturar metadados da request
    client_host = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    # Criar consentimento
    new_consent = ConsentRecord(
        student_id=consent_data.student_id,
        user_id=current_user["user_id"],
        consent_type=consent_data.consent_type,
        status=ConsentStatus.GRANTED,
        purpose=consent_data.purpose,
        description=consent_data.description,
        expires_at=consent_data.expires_at,
        granted_at=datetime.utcnow(),
        ip_address=client_host or consent_data.ip_address,
        user_agent=user_agent or consent_data.user_agent
    )

    db.add(new_consent)
    await db.commit()
    await db.refresh(new_consent)

    return new_consent


@router.put("/consent/{consent_id}", response_model=ConsentRecordResponse)
async def update_consent(
    consent_id: int,
    consent_data: ConsentRecordUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_professor)
):
    """
    Atualiza o status de um consentimento

    Requer autenticação de professor

    - **status**: Novo status do consentimento
    - **description**: Descrição adicional (opcional)
    """
    # Buscar consentimento
    result = await db.execute(
        select(ConsentRecord).where(ConsentRecord.id == consent_id)
    )
    consent = result.scalar_one_or_none()

    if not consent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consentimento com ID {consent_id} não encontrado"
        )

    # Atualizar status
    consent.status = consent_data.status

    if consent_data.description:
        consent.description = consent_data.description

    # Se foi revogado, registrar data
    if consent_data.status == ConsentStatus.REVOKED:
        consent.revoked_at = datetime.utcnow()

    await db.commit()
    await db.refresh(consent)

    return consent


@router.post("/consent/{consent_id}/revoke", response_model=ConsentRecordResponse)
async def revoke_consent(
    consent_id: int,
    revoke_data: Optional[ConsentRevoke] = None,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Revoga um consentimento

    Requer autenticação

    - **reason**: Motivo da revogação (opcional)
    """
    # Buscar consentimento
    result = await db.execute(
        select(ConsentRecord).where(ConsentRecord.id == consent_id)
    )
    consent = result.scalar_one_or_none()

    if not consent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consentimento com ID {consent_id} não encontrado"
        )

    # Verificar se o usuário pode revogar (mesmo aluno ou professor)
    if current_user["role"] != "professor" and consent.student_id != current_user.get("student_id"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para revogar este consentimento"
        )

    # Revogar
    consent.status = ConsentStatus.REVOKED
    consent.revoked_at = datetime.utcnow()

    if revoke_data and revoke_data.reason:
        current_description = consent.description or ""
        consent.description = f"{current_description}\n\nRevogado: {revoke_data.reason}"

    await db.commit()
    await db.refresh(consent)

    return consent


@router.get("/consent/student/{student_id}", response_model=list[ConsentRecordResponse])
async def get_student_consents(
    student_id: int,
    active_only: bool = Query(False, description="Apenas consentimentos ativos"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_professor)
):
    """
    Lista todos os consentimentos de um aluno específico

    Requer autenticação de professor

    - **student_id**: ID do aluno
    - **active_only**: Retornar apenas consentimentos ativos
    """
    # Construir query
    query = select(ConsentRecord).where(ConsentRecord.student_id == student_id)

    if active_only:
        query = query.where(ConsentRecord.status == ConsentStatus.GRANTED)

    query = query.order_by(ConsentRecord.created_at.desc())

    result = await db.execute(query)
    consents = result.scalars().all()

    return consents


@router.get("/logs", response_model=ConsentRecordListResponse)
async def get_consent_logs(
    page: int = Query(1, ge=1, description="Número da página"),
    page_size: int = Query(50, ge=1, le=100, description="Itens por página"),
    student_id: Optional[int] = Query(None, description="Filtrar por aluno"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_professor)
):
    """
    Obtém logs de consentimentos (auditoria)

    Requer autenticação de professor

    Retorna histórico completo de todos os consentimentos para fins de auditoria LGPD
    """
    # Construir query
    query = select(ConsentRecord)

    if student_id:
        query = query.where(ConsentRecord.student_id == student_id)

    # Contar total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Calcular paginação
    offset = (page - 1) * page_size
    total_pages = math.ceil(total / page_size)

    # Buscar todos os registros ordenados por data
    query = query.offset(offset).limit(page_size).order_by(ConsentRecord.created_at.desc())
    result = await db.execute(query)
    consents = result.scalars().all()

    return {
        "items": [ConsentRecordResponse.model_validate(c) for c in consents],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages
    }


@router.get("/stats")
async def get_consent_stats(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_professor)
):
    """
    Obtém estatísticas de consentimentos

    Requer autenticação de professor

    Retorna estatísticas gerais sobre consentimentos no sistema
    """
    # Total de consentimentos
    total_result = await db.execute(select(func.count(ConsentRecord.id)))
    total = total_result.scalar()

    # Consentimentos ativos
    active_result = await db.execute(
        select(func.count(ConsentRecord.id))
        .where(ConsentRecord.status == ConsentStatus.GRANTED)
    )
    active = active_result.scalar()

    # Consentimentos revogados
    revoked_result = await db.execute(
        select(func.count(ConsentRecord.id))
        .where(ConsentRecord.status == ConsentStatus.REVOKED)
    )
    revoked = revoked_result.scalar()

    # Consentimentos por tipo
    type_query = select(
        ConsentRecord.consent_type,
        func.count(ConsentRecord.id).label('count')
    ).group_by(ConsentRecord.consent_type)

    type_result = await db.execute(type_query)
    by_type = {row[0].value: row[1] for row in type_result}

    return {
        "total": total,
        "active": active,
        "revoked": revoked,
        "denied": 0,  # Podemos adicionar se necessário
        "by_type": by_type
    }
