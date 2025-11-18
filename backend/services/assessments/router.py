"""
Assessments Service - Gerenciamento de avaliações e resultados
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional
from datetime import datetime
import math
import statistics

from core.database import get_db
from core.security import get_current_professor, get_current_user, get_current_student
from models.assessment import Assessment, AssessmentResult
from models.student import Student
from schemas.assessment import (
    AssessmentCreate,
    AssessmentUpdate,
    AssessmentResponse,
    AssessmentListResponse,
    AssessmentResultCreate,
    AssessmentResultUpdate,
    AssessmentResultResponse,
    AssessmentResultListResponse,
    AssessmentStatistics
)

router = APIRouter()


# ========== Endpoints de Avaliações ==========

@router.get("/", response_model=AssessmentListResponse)
async def list_assessments(
    page: int = Query(1, ge=1, description="Número da página"),
    page_size: int = Query(20, ge=1, le=100, description="Itens por página"),
    class_name: Optional[str] = Query(None, description="Filtrar por turma"),
    assessment_type: Optional[str] = Query(None, description="Filtrar por tipo"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_professor)
):
    """
    Lista todas as avaliações com paginação

    Requer autenticação de professor
    """
    # Construir query
    query = select(Assessment).where(Assessment.created_by == current_user["user_id"])

    # Aplicar filtros
    if class_name:
        query = query.where(Assessment.class_name == class_name)

    if assessment_type:
        query = query.where(Assessment.assessment_type == assessment_type)

    # Contar total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Calcular paginação
    offset = (page - 1) * page_size
    total_pages = math.ceil(total / page_size)

    # Buscar avaliações
    query = query.offset(offset).limit(page_size).order_by(Assessment.created_at.desc())
    result = await db.execute(query)
    assessments = result.scalars().all()

    return {
        "items": [AssessmentResponse.model_validate(a) for a in assessments],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages
    }


@router.get("/{assessment_id}", response_model=AssessmentResponse)
async def get_assessment(
    assessment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_professor)
):
    """
    Busca uma avaliação específica

    Requer autenticação de professor
    """
    result = await db.execute(
        select(Assessment).where(Assessment.id == assessment_id)
    )
    assessment = result.scalar_one_or_none()

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Avaliação com ID {assessment_id} não encontrada"
        )

    # Verificar se o professor é o criador
    if assessment.created_by != current_user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para acessar esta avaliação"
        )

    return assessment


@router.post("/", response_model=AssessmentResponse, status_code=status.HTTP_201_CREATED)
async def create_assessment(
    assessment_data: AssessmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_professor)
):
    """
    Cria uma nova avaliação

    Requer autenticação de professor
    """
    new_assessment = Assessment(
        **assessment_data.model_dump(),
        created_by=current_user["user_id"]
    )

    db.add(new_assessment)
    await db.commit()
    await db.refresh(new_assessment)

    return new_assessment


@router.put("/{assessment_id}", response_model=AssessmentResponse)
async def update_assessment(
    assessment_id: int,
    assessment_data: AssessmentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_professor)
):
    """
    Atualiza uma avaliação existente

    Requer autenticação de professor
    """
    # Buscar avaliação
    result = await db.execute(
        select(Assessment).where(Assessment.id == assessment_id)
    )
    assessment = result.scalar_one_or_none()

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Avaliação com ID {assessment_id} não encontrada"
        )

    # Verificar se o professor é o criador
    if assessment.created_by != current_user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para editar esta avaliação"
        )

    # Atualizar campos
    update_data = assessment_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(assessment, field, value)

    await db.commit()
    await db.refresh(assessment)

    return assessment


@router.delete("/{assessment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_assessment(
    assessment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_professor)
):
    """
    Deleta uma avaliação

    Requer autenticação de professor
    """
    # Buscar avaliação
    result = await db.execute(
        select(Assessment).where(Assessment.id == assessment_id)
    )
    assessment = result.scalar_one_or_none()

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Avaliação com ID {assessment_id} não encontrada"
        )

    # Verificar se o professor é o criador
    if assessment.created_by != current_user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para deletar esta avaliação"
        )

    await db.delete(assessment)
    await db.commit()

    return None


# ========== Endpoints de Resultados ==========

@router.get("/{assessment_id}/results", response_model=AssessmentResultListResponse)
async def get_assessment_results(
    assessment_id: int,
    page: int = Query(1, ge=1, description="Número da página"),
    page_size: int = Query(50, ge=1, le=100, description="Itens por página"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_professor)
):
    """
    Lista todos os resultados de uma avaliação

    Requer autenticação de professor
    """
    # Verificar se a avaliação existe e pertence ao professor
    result = await db.execute(
        select(Assessment).where(Assessment.id == assessment_id)
    )
    assessment = result.scalar_one_or_none()

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Avaliação com ID {assessment_id} não encontrada"
        )

    if assessment.created_by != current_user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para acessar os resultados desta avaliação"
        )

    # Construir query
    query = select(AssessmentResult).where(
        AssessmentResult.assessment_id == assessment_id
    )

    # Contar total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Calcular paginação
    offset = (page - 1) * page_size
    total_pages = math.ceil(total / page_size) if total > 0 else 0

    # Buscar resultados
    query = query.offset(offset).limit(page_size).order_by(AssessmentResult.created_at.desc())
    results_query = await db.execute(query)
    results = results_query.scalars().all()

    return {
        "items": [AssessmentResultResponse.model_validate(r) for r in results],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages
    }


@router.post("/{assessment_id}/grade", response_model=AssessmentResultResponse, status_code=status.HTTP_201_CREATED)
async def grade_student(
    assessment_id: int,
    result_data: AssessmentResultCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_professor)
):
    """
    Registra ou atualiza a nota de um aluno em uma avaliação

    Requer autenticação de professor
    """
    # Verificar se a avaliação existe e pertence ao professor
    result = await db.execute(
        select(Assessment).where(Assessment.id == assessment_id)
    )
    assessment = result.scalar_one_or_none()

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Avaliação com ID {assessment_id} não encontrada"
        )

    if assessment.created_by != current_user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para lançar notas nesta avaliação"
        )

    # Verificar se a nota não excede o máximo
    if result_data.score > assessment.max_score:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Nota não pode exceder {assessment.max_score}"
        )

    # Verificar se já existe um resultado
    existing_result = await db.execute(
        select(AssessmentResult).where(
            AssessmentResult.assessment_id == assessment_id,
            AssessmentResult.student_id == result_data.student_id
        )
    )
    existing = existing_result.scalar_one_or_none()

    if existing:
        # Atualizar resultado existente
        existing.score = result_data.score
        existing.feedback = result_data.feedback
        existing.graded_at = datetime.utcnow()
        existing.graded_by = current_user["user_id"]

        await db.commit()
        await db.refresh(existing)

        return existing
    else:
        # Criar novo resultado
        new_result = AssessmentResult(
            assessment_id=assessment_id,
            student_id=result_data.student_id,
            score=result_data.score,
            feedback=result_data.feedback,
            graded_at=datetime.utcnow(),
            graded_by=current_user["user_id"]
        )

        db.add(new_result)
        await db.commit()
        await db.refresh(new_result)

        return new_result


@router.get("/{assessment_id}/statistics", response_model=AssessmentStatistics)
async def get_assessment_statistics(
    assessment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_professor)
):
    """
    Obtém estatísticas de uma avaliação

    Requer autenticação de professor

    Retorna:
    - Total de alunos na turma
    - Quantidade de notas lançadas
    - Quantidade pendente
    - Média, mediana, mínimo, máximo e desvio padrão
    """
    # Verificar se a avaliação existe e pertence ao professor
    result = await db.execute(
        select(Assessment).where(Assessment.id == assessment_id)
    )
    assessment = result.scalar_one_or_none()

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Avaliação com ID {assessment_id} não encontrada"
        )

    if assessment.created_by != current_user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para acessar as estatísticas desta avaliação"
        )

    # Contar total de alunos na turma
    total_students_result = await db.execute(
        select(func.count(Student.id)).where(Student.class_name == assessment.class_name)
    )
    total_students = total_students_result.scalar()

    # Buscar todos os resultados
    results_query = await db.execute(
        select(AssessmentResult.score).where(
            AssessmentResult.assessment_id == assessment_id
        )
    )
    scores = [row[0] for row in results_query.all()]

    graded_count = len(scores)
    pending_count = total_students - graded_count

    if graded_count == 0:
        # Sem notas lançadas
        return AssessmentStatistics(
            assessment_id=assessment_id,
            total_students=total_students,
            graded_count=0,
            pending_count=pending_count,
            average_score=0.0,
            median_score=0.0,
            min_score=0.0,
            max_score=0.0,
            std_deviation=0.0
        )

    # Calcular estatísticas
    average_score = statistics.mean(scores)
    median_score = statistics.median(scores)
    min_score = min(scores)
    max_score_value = max(scores)
    std_deviation = statistics.stdev(scores) if graded_count > 1 else 0.0

    return AssessmentStatistics(
        assessment_id=assessment_id,
        total_students=total_students,
        graded_count=graded_count,
        pending_count=pending_count,
        average_score=round(average_score, 2),
        median_score=round(median_score, 2),
        min_score=min_score,
        max_score=max_score_value,
        std_deviation=round(std_deviation, 2)
    )


@router.get("/student/{student_id}", response_model=list[AssessmentResultResponse])
async def get_student_grades(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Busca todas as notas de um aluno

    Requer autenticação (professor ou o próprio aluno)
    """
    # Verificar permissão (professor ou próprio aluno)
    if current_user["role"] != "professor":
        # TODO: Verificar se é o próprio aluno
        pass

    # Buscar resultados
    result = await db.execute(
        select(AssessmentResult)
        .where(AssessmentResult.student_id == student_id)
        .order_by(AssessmentResult.created_at.desc())
    )
    results = result.scalars().all()

    return results
