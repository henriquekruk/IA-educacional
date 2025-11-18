"""
Students Service - Gerenciamento de alunos
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional, List
import math

from core.database import get_db
from core.security import get_current_professor
from core.redis import get_redis, RedisClient
from core.config import settings
from models.student import Student
from schemas.student import (
    StudentCreate,
    StudentUpdate,
    StudentResponse,
    StudentListResponse
)

router = APIRouter()


async def get_student_from_cache(
    student_id: int,
    redis: RedisClient
) -> Optional[dict]:
    """Busca aluno no cache"""
    cache_key = f"student:{student_id}"
    return await redis.get(cache_key)


async def set_student_cache(
    student_id: int,
    student_data: dict,
    redis: RedisClient
):
    """Armazena aluno no cache"""
    cache_key = f"student:{student_id}"
    await redis.set(cache_key, student_data, expire=settings.REDIS_CACHE_TTL)


async def invalidate_student_cache(
    student_id: int,
    redis: RedisClient
):
    """Invalida cache do aluno"""
    cache_key = f"student:{student_id}"
    await redis.delete(cache_key)


async def invalidate_students_list_cache(redis: RedisClient):
    """Invalida cache de listagem de alunos"""
    # Buscar todas as chaves de lista de alunos
    keys = await redis.keys("students:list:*")
    for key in keys:
        await redis.delete(key)


@router.get("/", response_model=StudentListResponse)
async def list_students(
    page: int = Query(1, ge=1, description="Número da página"),
    page_size: int = Query(20, ge=1, le=100, description="Itens por página"),
    class_name: Optional[str] = Query(None, description="Filtrar por turma"),
    search: Optional[str] = Query(None, description="Buscar por nome ou email"),
    db: AsyncSession = Depends(get_db),
    redis: RedisClient = Depends(get_redis),
    current_user: dict = Depends(get_current_professor)
):
    """
    Lista todos os alunos com paginação

    Requer autenticação de professor

    - **page**: Número da página (padrão: 1)
    - **page_size**: Itens por página (padrão: 20, máximo: 100)
    - **class_name**: Filtrar por turma (opcional)
    - **search**: Buscar por nome ou email (opcional)
    """
    # Tentar buscar do cache (apenas se não houver filtros)
    if not class_name and not search:
        cache_key = f"students:list:{page}:{page_size}"
        cached_data = await redis.get(cache_key)
        if cached_data:
            return cached_data

    # Construir query
    query = select(Student)

    # Aplicar filtros
    if class_name:
        query = query.where(Student.class_name == class_name)

    if search:
        search_pattern = f"%{search}%"
        query = query.where(
            (Student.full_name.ilike(search_pattern)) |
            (Student.email.ilike(search_pattern)) |
            (Student.enrollment_number.ilike(search_pattern))
        )

    # Contar total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Calcular paginação
    offset = (page - 1) * page_size
    total_pages = math.ceil(total / page_size)

    # Buscar alunos
    query = query.offset(offset).limit(page_size).order_by(Student.full_name)
    result = await db.execute(query)
    students = result.scalars().all()

    response_data = {
        "items": [StudentResponse.model_validate(s) for s in students],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages
    }

    # Cachear se não houver filtros
    if not class_name and not search:
        cache_key = f"students:list:{page}:{page_size}"
        await redis.set(cache_key, response_data, expire=settings.REDIS_CACHE_TTL)

    return response_data


@router.get("/{student_id}", response_model=StudentResponse)
async def get_student(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    redis: RedisClient = Depends(get_redis),
    current_user: dict = Depends(get_current_professor)
):
    """
    Busca um aluno específico por ID

    Requer autenticação de professor
    """
    # Tentar buscar do cache
    cached_student = await get_student_from_cache(student_id, redis)
    if cached_student:
        return StudentResponse(**cached_student)

    # Buscar no banco
    result = await db.execute(select(Student).where(Student.id == student_id))
    student = result.scalar_one_or_none()

    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Aluno com ID {student_id} não encontrado"
        )

    # Cachear
    student_dict = StudentResponse.model_validate(student).model_dump()
    await set_student_cache(student_id, student_dict, redis)

    return student


@router.post("/", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
async def create_student(
    student_data: StudentCreate,
    db: AsyncSession = Depends(get_db),
    redis: RedisClient = Depends(get_redis),
    current_user: dict = Depends(get_current_professor)
):
    """
    Cria um novo aluno

    Requer autenticação de professor
    """
    # Verificar se o email já existe
    result = await db.execute(select(Student).where(Student.email == student_data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email já cadastrado"
        )

    # Verificar se o enrollment_number já existe
    result = await db.execute(
        select(Student).where(Student.enrollment_number == student_data.enrollment_number)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Matrícula já cadastrada"
        )

    # Criar aluno
    new_student = Student(**student_data.model_dump())

    db.add(new_student)
    await db.commit()
    await db.refresh(new_student)

    # Invalidar cache de listagem
    await invalidate_students_list_cache(redis)

    return new_student


@router.put("/{student_id}", response_model=StudentResponse)
async def update_student(
    student_id: int,
    student_data: StudentUpdate,
    db: AsyncSession = Depends(get_db),
    redis: RedisClient = Depends(get_redis),
    current_user: dict = Depends(get_current_professor)
):
    """
    Atualiza um aluno existente

    Requer autenticação de professor
    """
    # Buscar aluno
    result = await db.execute(select(Student).where(Student.id == student_id))
    student = result.scalar_one_or_none()

    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Aluno com ID {student_id} não encontrado"
        )

    # Verificar email duplicado (se alterado)
    if student_data.email and student_data.email != student.email:
        result = await db.execute(select(Student).where(Student.email == student_data.email))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email já cadastrado"
            )

    # Atualizar campos
    update_data = student_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(student, field, value)

    await db.commit()
    await db.refresh(student)

    # Invalidar caches
    await invalidate_student_cache(student_id, redis)
    await invalidate_students_list_cache(redis)

    return student


@router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_student(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    redis: RedisClient = Depends(get_redis),
    current_user: dict = Depends(get_current_professor)
):
    """
    Deleta um aluno

    Requer autenticação de professor
    """
    # Buscar aluno
    result = await db.execute(select(Student).where(Student.id == student_id))
    student = result.scalar_one_or_none()

    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Aluno com ID {student_id} não encontrado"
        )

    # Deletar
    await db.delete(student)
    await db.commit()

    # Invalidar caches
    await invalidate_student_cache(student_id, redis)
    await invalidate_students_list_cache(redis)

    return None


@router.get("/by-class/{class_name}", response_model=List[StudentResponse])
async def get_students_by_class(
    class_name: str,
    db: AsyncSession = Depends(get_db),
    redis: RedisClient = Depends(get_redis),
    current_user: dict = Depends(get_current_professor)
):
    """
    Busca todos os alunos de uma turma específica

    Requer autenticação de professor
    """
    # Tentar buscar do cache
    cache_key = f"students:class:{class_name}"
    cached_data = await redis.get(cache_key)
    if cached_data:
        return [StudentResponse(**s) for s in cached_data]

    # Buscar no banco
    result = await db.execute(
        select(Student)
        .where(Student.class_name == class_name)
        .order_by(Student.full_name)
    )
    students = result.scalars().all()

    # Cachear
    students_list = [StudentResponse.model_validate(s).model_dump() for s in students]
    await redis.set(cache_key, students_list, expire=settings.REDIS_CACHE_TTL)

    return students
