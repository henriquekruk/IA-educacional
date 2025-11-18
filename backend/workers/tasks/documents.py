"""
Tasks do Celery para processamento de documentos
"""
from celery import Task
from workers.celery_app import celery_app
from typing import Dict, Any, List
import logging
import io

from core.config import settings
from core.storage import s3_client

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3)
def process_document(
    self,
    document_id: int,
    file_path: str,
    user_id: int
) -> Dict[str, Any]:
    """
    Processa um documento: extrai texto, gera embeddings

    Args:
        document_id: ID do documento no banco
        file_path: Path do arquivo no S3
        user_id: ID do usuário

    Returns:
        Dicionário com resultado do processamento
    """
    try:
        logger.info(f"Processando documento {document_id}: {file_path}")

        # Fazer download do arquivo
        file_obj = io.BytesIO()
        s3_client.download_file(file_path, file_obj)
        file_obj.seek(0)

        # Aqui você pode adicionar lógica para:
        # 1. Extrair texto do documento (PDF, DOCX, etc.)
        # 2. Dividir em chunks
        # 3. Gerar embeddings para cada chunk
        # 4. Armazenar embeddings no Vector DB

        # Exemplo simplificado:
        content = file_obj.read().decode('utf-8', errors='ignore')

        # Dividir em chunks (exemplo simples - 500 caracteres)
        chunk_size = 500
        chunks = [
            content[i:i+chunk_size]
            for i in range(0, len(content), chunk_size)
        ]

        logger.info(f"Documento dividido em {len(chunks)} chunks")

        # Gerar embeddings para cada chunk (chamar task de embeddings)
        from workers.tasks.embeddings import generate_embeddings_batch

        embedding_ids = [f"doc_{document_id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "document_id": document_id,
                "user_id": user_id,
                "chunk_index": i,
                "total_chunks": len(chunks)
            }
            for i in range(len(chunks))
        ]

        # Enfileirar task de embeddings
        generate_embeddings_batch.delay(
            texts=chunks,
            embedding_ids=embedding_ids,
            metadatas=metadatas
        )

        logger.info(f"Documento {document_id} processado com sucesso")

        return {
            "success": True,
            "document_id": document_id,
            "chunks_created": len(chunks),
            "embedding_ids": embedding_ids
        }

    except Exception as e:
        logger.error(f"Erro ao processar documento: {e}")

        # Retry com backoff exponencial
        raise self.retry(exc=e, countdown=2 ** self.request.retries)


@celery_app.task(bind=True)
def delete_document_embeddings(
    self,
    document_id: int
) -> Dict[str, Any]:
    """
    Deleta todos os embeddings de um documento

    Args:
        document_id: ID do documento

    Returns:
        Dicionário com resultado
    """
    try:
        logger.info(f"Deletando embeddings do documento {document_id}")

        # Deletar embeddings do Vector DB
        # vectordb_client.delete_by_filter({"document_id": document_id})

        return {
            "success": True,
            "document_id": document_id
        }

    except Exception as e:
        logger.error(f"Erro ao deletar embeddings do documento: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@celery_app.task(bind=True)
def cleanup_old_documents(self, days_old: int = 90) -> Dict[str, Any]:
    """
    Limpa documentos antigos (task periódica)

    Args:
        days_old: Idade em dias para considerar "antigo"

    Returns:
        Dicionário com resultado
    """
    try:
        from datetime import datetime, timedelta

        logger.info(f"Limpando documentos com mais de {days_old} dias")

        cutoff_date = datetime.utcnow() - timedelta(days=days_old)

        # Aqui você implementaria a lógica para:
        # 1. Buscar documentos antigos no banco
        # 2. Deletar do S3
        # 3. Deletar embeddings do Vector DB
        # 4. Deletar do banco de dados

        deleted_count = 0

        logger.info(f"Limpeza concluída: {deleted_count} documentos removidos")

        return {
            "success": True,
            "deleted_count": deleted_count,
            "cutoff_date": cutoff_date.isoformat()
        }

    except Exception as e:
        logger.error(f"Erro na limpeza de documentos: {e}")
        return {
            "success": False,
            "error": str(e)
        }
