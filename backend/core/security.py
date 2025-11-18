"""
Utilitários de segurança, autenticação e JWT
"""
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from .config import settings
from .redis import get_redis, RedisClient

# Context para hash de senhas
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Security scheme para JWT
security = HTTPBearer()


class PasswordHandler:
    """Handler para operações com senhas"""

    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hash de senha com bcrypt

        Args:
            password: Senha em texto plano

        Returns:
            Hash da senha
        """
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """
        Verifica se a senha corresponde ao hash

        Args:
            plain_password: Senha em texto plano
            hashed_password: Hash armazenado

        Returns:
            True se a senha está correta
        """
        return pwd_context.verify(plain_password, hashed_password)


class JWTHandler:
    """Handler para operações com JWT"""

    @staticmethod
    def create_access_token(
        data: Dict[str, Any],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Cria um token JWT de acesso

        Args:
            data: Dados a serem codificados no token
            expires_delta: Tempo de expiração customizado

        Returns:
            Token JWT
        """
        to_encode = data.copy()

        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                minutes=settings.JWT_EXPIRE_MINUTES
            )

        to_encode.update({
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "access"
        })

        encoded_jwt = jwt.encode(
            to_encode,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM
        )

        return encoded_jwt

    @staticmethod
    def create_refresh_token(
        data: Dict[str, Any],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Cria um token JWT de refresh

        Args:
            data: Dados a serem codificados no token
            expires_delta: Tempo de expiração customizado

        Returns:
            Token JWT de refresh
        """
        to_encode = data.copy()

        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                days=settings.JWT_REFRESH_EXPIRE_DAYS
            )

        to_encode.update({
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "refresh"
        })

        encoded_jwt = jwt.encode(
            to_encode,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM
        )

        return encoded_jwt

    @staticmethod
    def decode_token(token: str) -> Dict[str, Any]:
        """
        Decodifica um token JWT

        Args:
            token: Token JWT

        Returns:
            Payload do token

        Raises:
            JWTError: Se o token for inválido
        """
        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM]
            )
            return payload
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido ou expirado",
                headers={"WWW-Authenticate": "Bearer"},
            )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    redis_client: RedisClient = Depends(get_redis)
) -> Dict[str, Any]:
    """
    Dependency para obter o usuário atual do token JWT

    Args:
        credentials: Credenciais HTTP Bearer
        redis_client: Cliente Redis

    Returns:
        Dados do usuário do token

    Raises:
        HTTPException: Se o token for inválido ou estiver na blacklist
    """
    token = credentials.credentials

    # Verifica se o token está na blacklist (logout)
    is_blacklisted = await redis_client.exists(f"blacklist:{token}")
    if is_blacklisted:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token foi invalidado",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Decodifica o token
    payload = JWTHandler.decode_token(token)

    # Verifica se é um token de acesso
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de tipo incorreto",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload


async def get_current_professor(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Dependency para verificar se o usuário é um professor

    Args:
        current_user: Dados do usuário atual

    Returns:
        Dados do professor

    Raises:
        HTTPException: Se o usuário não for professor
    """
    if current_user.get("role") != "professor":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso permitido apenas para professores"
        )

    return current_user


async def get_current_student(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Dependency para verificar se o usuário é um aluno

    Args:
        current_user: Dados do usuário atual

    Returns:
        Dados do aluno

    Raises:
        HTTPException: Se o usuário não for aluno
    """
    if current_user.get("role") != "aluno":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso permitido apenas para alunos"
        )

    return current_user


# Exports
password_handler = PasswordHandler()
jwt_handler = JWTHandler()
