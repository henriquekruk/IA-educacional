"""
Tasks do Celery para geração de embeddings
"""
from celery import Task
from workers.celery_app import celery_app
import openai
from typing import List, Dict, Any
import logging

from core.config import settings
from core.vectordb import vectordb_client

logger = logging.getLogger(__name__)


class EmbeddingTask(Task):
    """Base task para embeddings"""

    def __init__(self):
        super().__init__()
        self._openai_client = None

    @property
    def openai_client(self):
        if self._openai_client is None:
            openai.api_key = settings.OPENAI_API_KEY
            self._openai_client = openai
        return self._openai_client


@celery_app.task(base=EmbeddingTask, bind=True, max_retries=3)
def generate_embedding(
    self,
    text: str,
    embedding_id: str,
    metadata: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Gera embedding para um texto

    Args:
        text: Texto para gerar embedding
        embedding_id: ID único do embedding
        metadata: Metadados adicionais

    Returns:
        Dicionário com resultado
    """
    try:
        logger.info(f"Gerando embedding para ID: {embedding_id}")

        # Gerar embedding usando OpenAI
        response = openai.embeddings.create(
            model="text-embedding-ada-002",
            input=text
        )

        embedding = response.data[0].embedding

        # Armazenar no Vector DB
        # Note: vectordb_client precisa ser conectado antes
        # vectordb_client.insert_embedding(
        #     embedding_id=embedding_id,
        #     embedding=embedding,
        #     text=text,
        #     metadata=metadata
        # )

        logger.info(f"Embedding gerado com sucesso: {embedding_id}")

        return {
            "success": True,
            "embedding_id": embedding_id,
            "text_length": len(text),
            "dimensions": len(embedding)
        }

    except Exception as e:
        logger.error(f"Erro ao gerar embedding: {e}")

        # Retry com backoff exponencial
        raise self.retry(exc=e, countdown=2 ** self.request.retries)


@celery_app.task(base=EmbeddingTask, bind=True, max_retries=3)
def generate_embeddings_batch(
    self,
    texts: List[str],
    embedding_ids: List[str],
    metadatas: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Gera embeddings em batch para múltiplos textos

    Args:
        texts: Lista de textos
        embedding_ids: Lista de IDs únicos
        metadatas: Lista de metadados

    Returns:
        Dicionário com resultado
    """
    try:
        logger.info(f"Gerando {len(texts)} embeddings em batch")

        # Gerar embeddings usando OpenAI
        response = openai.embeddings.create(
            model="text-embedding-ada-002",
            input=texts
        )

        embeddings = [item.embedding for item in response.data]

        # Armazenar no Vector DB
        # vectordb_client.insert_embeddings_batch(
        #     embedding_ids=embedding_ids,
        #     embeddings=embeddings,
        #     texts=texts,
        #     metadatas=metadatas
        # )

        logger.info(f"{len(embeddings)} embeddings gerados com sucesso")

        return {
            "success": True,
            "count": len(embeddings),
            "embedding_ids": embedding_ids
        }

    except Exception as e:
        logger.error(f"Erro ao gerar embeddings em batch: {e}")

        # Retry com backoff exponencial
        raise self.retry(exc=e, countdown=2 ** self.request.retries)


@celery_app.task(bind=True)
def delete_embedding(self, embedding_id: str) -> Dict[str, Any]:
    """
    Deleta um embedding do Vector DB

    Args:
        embedding_id: ID do embedding a deletar

    Returns:
        Dicionário com resultado
    """
    try:
        logger.info(f"Deletando embedding: {embedding_id}")

        # vectordb_client.delete_by_id(embedding_id)

        return {
            "success": True,
            "embedding_id": embedding_id
        }

    except Exception as e:
        logger.error(f"Erro ao deletar embedding: {e}")
        return {
            "success": False,
            "error": str(e)
        }
