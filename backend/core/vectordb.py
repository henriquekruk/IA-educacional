"""
Configuração do Vector Database (Milvus) para embeddings
"""
from pymilvus import (
    connections,
    Collection,
    CollectionSchema,
    FieldSchema,
    DataType,
    utility
)
from typing import List, Dict, Any, Optional
import logging

from .config import settings

logger = logging.getLogger(__name__)


class VectorDBClient:
    """Cliente para operações com Vector Database (Milvus)"""

    def __init__(self):
        self.collection_name = settings.MILVUS_COLLECTION_NAME
        self.collection: Optional[Collection] = None
        self.connected = False

    async def connect(self):
        """Conecta ao Milvus"""
        try:
            connections.connect(
                alias="default",
                host=settings.MILVUS_HOST,
                port=settings.MILVUS_PORT
            )
            self.connected = True

            # Criar coleção se não existir
            await self._ensure_collection()

            logger.info("✅ Milvus conectado e coleção pronta")

        except Exception as e:
            logger.error(f"❌ Erro ao conectar ao Milvus: {e}")
            self.connected = False

    async def disconnect(self):
        """Desconecta do Milvus"""
        try:
            if self.connected:
                connections.disconnect("default")
                self.connected = False
                logger.info("Milvus desconectado")
        except Exception as e:
            logger.error(f"Erro ao desconectar do Milvus: {e}")

    async def _ensure_collection(self):
        """Garante que a coleção existe"""
        if utility.has_collection(self.collection_name):
            self.collection = Collection(self.collection_name)
            logger.info(f"Coleção '{self.collection_name}' já existe")
        else:
            # Criar coleção
            fields = [
                FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
                FieldSchema(name="embedding_id", dtype=DataType.VARCHAR, max_length=255),
                FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1536),  # OpenAI embeddings dimension
                FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=65535),
                FieldSchema(name="metadata", dtype=DataType.JSON),
            ]

            schema = CollectionSchema(
                fields=fields,
                description="Educational system embeddings"
            )

            self.collection = Collection(
                name=self.collection_name,
                schema=schema
            )

            # Criar índice para busca
            index_params = {
                "metric_type": "L2",
                "index_type": "IVF_FLAT",
                "params": {"nlist": 128}
            }

            self.collection.create_index(
                field_name="embedding",
                index_params=index_params
            )

            logger.info(f"Coleção '{self.collection_name}' criada com sucesso")

        # Carregar coleção na memória
        self.collection.load()

    async def insert_embedding(
        self,
        embedding_id: str,
        embedding: List[float],
        text: str,
        metadata: Dict[str, Any]
    ) -> str:
        """
        Insere um embedding no Vector DB

        Args:
            embedding_id: ID único do embedding
            embedding: Vector de embedding
            text: Texto original
            metadata: Metadados adicionais

        Returns:
            ID do embedding inserido
        """
        if not self.connected or not self.collection:
            raise RuntimeError("Milvus não está conectado")

        try:
            entities = [
                [embedding_id],
                [embedding],
                [text],
                [metadata]
            ]

            result = self.collection.insert(entities)
            self.collection.flush()

            return embedding_id

        except Exception as e:
            logger.error(f"Erro ao inserir embedding: {e}")
            raise

    async def insert_embeddings_batch(
        self,
        embedding_ids: List[str],
        embeddings: List[List[float]],
        texts: List[str],
        metadatas: List[Dict[str, Any]]
    ) -> List[str]:
        """
        Insere múltiplos embeddings em batch

        Args:
            embedding_ids: Lista de IDs únicos
            embeddings: Lista de vectors de embedding
            texts: Lista de textos originais
            metadatas: Lista de metadados

        Returns:
            Lista de IDs dos embeddings inseridos
        """
        if not self.connected or not self.collection:
            raise RuntimeError("Milvus não está conectado")

        try:
            entities = [
                embedding_ids,
                embeddings,
                texts,
                metadatas
            ]

            result = self.collection.insert(entities)
            self.collection.flush()

            return embedding_ids

        except Exception as e:
            logger.error(f"Erro ao inserir embeddings em batch: {e}")
            raise

    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Busca embeddings similares

        Args:
            query_embedding: Vector de embedding da query
            top_k: Quantidade de resultados a retornar
            filters: Filtros adicionais (opcional)

        Returns:
            Lista de resultados com similarity scores
        """
        if not self.connected or not self.collection:
            raise RuntimeError("Milvus não está conectado")

        try:
            search_params = {
                "metric_type": "L2",
                "params": {"nprobe": 10}
            }

            results = self.collection.search(
                data=[query_embedding],
                anns_field="embedding",
                param=search_params,
                limit=top_k,
                output_fields=["embedding_id", "text", "metadata"]
            )

            # Processar resultados
            output = []
            for hits in results:
                for hit in hits:
                    output.append({
                        "id": hit.id,
                        "embedding_id": hit.entity.get("embedding_id"),
                        "text": hit.entity.get("text"),
                        "metadata": hit.entity.get("metadata"),
                        "distance": hit.distance,
                        "similarity": 1 / (1 + hit.distance)  # Converter distância para similarity
                    })

            return output

        except Exception as e:
            logger.error(f"Erro ao buscar embeddings: {e}")
            raise

    async def delete_by_id(self, embedding_id: str):
        """
        Deleta um embedding por ID

        Args:
            embedding_id: ID do embedding a deletar
        """
        if not self.connected or not self.collection:
            raise RuntimeError("Milvus não está conectado")

        try:
            expr = f'embedding_id == "{embedding_id}"'
            self.collection.delete(expr)
            self.collection.flush()

        except Exception as e:
            logger.error(f"Erro ao deletar embedding: {e}")
            raise

    async def delete_by_filter(self, filters: Dict[str, Any]):
        """
        Deleta embeddings por filtro

        Args:
            filters: Filtros para deletar
        """
        if not self.connected or not self.collection:
            raise RuntimeError("Milvus não está conectado")

        try:
            # Construir expressão de filtro
            expr_parts = []
            for key, value in filters.items():
                if isinstance(value, str):
                    expr_parts.append(f'metadata["{key}"] == "{value}"')
                else:
                    expr_parts.append(f'metadata["{key}"] == {value}')

            expr = " and ".join(expr_parts)

            self.collection.delete(expr)
            self.collection.flush()

        except Exception as e:
            logger.error(f"Erro ao deletar embeddings por filtro: {e}")
            raise

    async def count(self) -> int:
        """
        Retorna o total de embeddings na coleção

        Returns:
            Número de embeddings
        """
        if not self.connected or not self.collection:
            return 0

        try:
            return self.collection.num_entities
        except Exception as e:
            logger.error(f"Erro ao contar embeddings: {e}")
            return 0


# Singleton instance
vectordb_client = VectorDBClient()


async def get_vectordb() -> VectorDBClient:
    """Dependency para obter o cliente VectorDB"""
    return vectordb_client
