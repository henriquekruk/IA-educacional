"""
Auth Service - Autenticação e autorização
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
from typing import Dict, Any

from core.database import get_db
from core.security import (
    password_handler,
    jwt_handler,
    get_current_user,
    security
)
from core.redis import get_redis, RedisClient
from core.config import settings
from models.user import User
from schemas.user import UserLogin, Token, TokenRefresh, UserCreate, UserResponse

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Registra um novo usuário

    - **email**: Email único do usuário
    - **password**: Senha (mínimo 6 caracteres)
    - **full_name**: Nome completo
    - **role**: professor ou aluno
    """
    # Verificar se o email já existe
    result = await db.execute(select(User).where(User.email == user_data.email))
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email já cadastrado"
        )

    # Criar novo usuário
    new_user = User(
        email=user_data.email,
        hashed_password=password_handler.hash_password(user_data.password),
        full_name=user_data.full_name,
        role=user_data.role,
        is_active=True
    )

    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    return new_user


@router.post("/login", response_model=Token)
async def login(
    credentials: UserLogin,
    request: Request,
    db: AsyncSession = Depends(get_db),
    redis: RedisClient = Depends(get_redis)
):
    """
    Login de usuário

    - **email**: Email do usuário
    - **password**: Senha

    Retorna access_token e refresh_token
    """
    # Buscar usuário
    result = await db.execute(select(User).where(User.email == credentials.email))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verificar senha
    if not password_handler.verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verificar se usuário está ativo
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuário inativo"
        )

    # Criar tokens
    token_data = {
        "user_id": user.id,
        "email": user.email,
        "role": user.role.value,
    }

    access_token = jwt_handler.create_access_token(token_data)
    refresh_token = jwt_handler.create_refresh_token(token_data)

    # Armazenar refresh token no Redis (para possível revogação)
    await redis.set(
        f"refresh_token:{user.id}:{refresh_token[-20:]}",
        {"user_id": user.id, "created_at": datetime.utcnow().isoformat()},
        expire=settings.JWT_REFRESH_EXPIRE_DAYS * 24 * 60 * 60
    )

    # Atualizar last_login
    user.last_login = datetime.utcnow()
    await db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


@router.post("/refresh", response_model=Token)
async def refresh_token(
    token_data: TokenRefresh,
    redis: RedisClient = Depends(get_redis)
):
    """
    Refresh do token de acesso

    - **refresh_token**: Token de refresh

    Retorna novo access_token e refresh_token
    """
    try:
        # Decodificar refresh token
        payload = jwt_handler.decode_token(token_data.refresh_token)

        # Verificar se é um refresh token
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token de tipo incorreto",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Verificar se o refresh token existe no Redis
        token_key = f"refresh_token:{payload['user_id']}:{token_data.refresh_token[-20:]}"
        token_exists = await redis.exists(token_key)

        if not token_exists:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token de refresh inválido ou expirado",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Criar novos tokens
        new_token_data = {
            "user_id": payload["user_id"],
            "email": payload["email"],
            "role": payload["role"],
        }

        new_access_token = jwt_handler.create_access_token(new_token_data)
        new_refresh_token = jwt_handler.create_refresh_token(new_token_data)

        # Remover old refresh token e adicionar novo
        await redis.delete(token_key)
        await redis.set(
            f"refresh_token:{payload['user_id']}:{new_refresh_token[-20:]}",
            {"user_id": payload["user_id"], "created_at": datetime.utcnow().isoformat()},
            expire=settings.JWT_REFRESH_EXPIRE_DAYS * 24 * 60 * 60
        )

        return {
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer"
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post("/logout")
async def logout(
    current_user: Dict[str, Any] = Depends(get_current_user),
    redis: RedisClient = Depends(get_redis)
):
    """
    Logout do usuário (invalida o token atual)

    Requer autenticação
    """
    # Adicionar token à blacklist no Redis
    # O token expira automaticamente baseado no tempo de expiração do JWT
    token_exp = current_user.get("exp")
    if token_exp:
        # Calcular tempo até expiração
        exp_datetime = datetime.fromtimestamp(token_exp)
        ttl = int((exp_datetime - datetime.utcnow()).total_seconds())

        if ttl > 0:
            # Aqui precisaríamos do token atual, mas não temos fácil acesso
            # Alternativa: armazenar user_id e invalidar todas as sessões
            await redis.set(
                f"logout:{current_user['user_id']}:{int(datetime.utcnow().timestamp())}",
                {"logged_out": True},
                expire=ttl
            )

    return {"message": "Logout realizado com sucesso"}


@router.get("/validate")
async def validate_token(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Valida o token atual

    Requer autenticação

    Retorna informações do usuário autenticado
    """
    return {
        "valid": True,
        "user": {
            "id": current_user["user_id"],
            "email": current_user["email"],
            "role": current_user["role"]
        }
    }


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Obtém informações do usuário autenticado

    Requer autenticação
    """
    result = await db.execute(select(User).where(User.id == current_user["user_id"]))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuário não encontrado"
        )

    return user
