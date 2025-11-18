"""
Configuração do Redis para cache e sessões
"""
import json
import redis.asyncio as aioredis
from typing import Optional, Any
from .config import settings


class RedisClient:
    """Cliente Redis assíncrono"""

    def __init__(self):
        self.redis: Optional[aioredis.Redis] = None

    async def connect(self):
        """Conecta ao Redis"""
        self.redis = await aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
            max_connections=10,
        )

    async def disconnect(self):
        """Desconecta do Redis"""
        if self.redis:
            await self.redis.close()

    async def get(self, key: str) -> Optional[Any]:
        """
        Obtém um valor do cache

        Args:
            key: Chave do cache

        Returns:
            Valor deserializado ou None
        """
        if not self.redis:
            return None

        value = await self.redis.get(key)
        if value:
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
        return None

    async def set(
        self,
        key: str,
        value: Any,
        expire: Optional[int] = None
    ) -> bool:
        """
        Define um valor no cache

        Args:
            key: Chave do cache
            value: Valor a ser armazenado
            expire: Tempo de expiração em segundos (None = sem expiração)

        Returns:
            True se sucesso, False caso contrário
        """
        if not self.redis:
            return False

        try:
            serialized = json.dumps(value) if not isinstance(value, str) else value
            if expire:
                await self.redis.setex(key, expire, serialized)
            else:
                await self.redis.set(key, serialized)
            return True
        except Exception:
            return False

    async def delete(self, key: str) -> bool:
        """
        Deleta uma chave do cache

        Args:
            key: Chave a ser deletada

        Returns:
            True se sucesso, False caso contrário
        """
        if not self.redis:
            return False

        await self.redis.delete(key)
        return True

    async def exists(self, key: str) -> bool:
        """
        Verifica se uma chave existe

        Args:
            key: Chave a verificar

        Returns:
            True se existe, False caso contrário
        """
        if not self.redis:
            return False

        return await self.redis.exists(key) > 0

    async def expire(self, key: str, seconds: int) -> bool:
        """
        Define tempo de expiração para uma chave

        Args:
            key: Chave
            seconds: Tempo em segundos

        Returns:
            True se sucesso
        """
        if not self.redis:
            return False

        return await self.redis.expire(key, seconds)

    async def keys(self, pattern: str = "*") -> list:
        """
        Lista chaves por padrão

        Args:
            pattern: Padrão de busca (ex: "user:*")

        Returns:
            Lista de chaves
        """
        if not self.redis:
            return []

        return await self.redis.keys(pattern)

    async def flush_db(self):
        """Limpa todo o banco Redis (use com cuidado!)"""
        if self.redis:
            await self.redis.flushdb()


# Singleton instance
redis_client = RedisClient()


async def get_redis() -> RedisClient:
    """Dependency para obter o cliente Redis"""
    return redis_client
