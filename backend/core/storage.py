"""
Configuração do Object Storage (S3 ou compatível)
"""
import boto3
from botocore.exceptions import ClientError
from typing import Optional, BinaryIO
import logging
import mimetypes
from datetime import timedelta

from .config import settings

logger = logging.getLogger(__name__)


class S3Client:
    """Cliente para operações com S3"""

    def __init__(self):
        self.bucket_name = settings.S3_BUCKET_NAME
        self.client = None
        self.connected = False

    def connect(self):
        """Conecta ao S3"""
        try:
            self.client = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION
            )

            # Verificar se o bucket existe
            try:
                self.client.head_bucket(Bucket=self.bucket_name)
                self.connected = True
                logger.info(f"✅ S3 conectado ao bucket '{self.bucket_name}'")
            except ClientError:
                # Tentar criar o bucket
                try:
                    if settings.AWS_REGION == 'us-east-1':
                        self.client.create_bucket(Bucket=self.bucket_name)
                    else:
                        self.client.create_bucket(
                            Bucket=self.bucket_name,
                            CreateBucketConfiguration={'LocationConstraint': settings.AWS_REGION}
                        )
                    self.connected = True
                    logger.info(f"✅ Bucket '{self.bucket_name}' criado com sucesso")
                except ClientError as e:
                    logger.error(f"❌ Erro ao criar bucket: {e}")
                    self.connected = False

        except Exception as e:
            logger.error(f"❌ Erro ao conectar ao S3: {e}")
            self.connected = False

    def upload_file(
        self,
        file_obj: BinaryIO,
        object_name: str,
        content_type: Optional[str] = None,
        metadata: Optional[dict] = None
    ) -> bool:
        """
        Upload de arquivo para S3

        Args:
            file_obj: Objeto de arquivo binário
            object_name: Nome/path do objeto no S3
            content_type: MIME type do arquivo
            metadata: Metadados adicionais

        Returns:
            True se sucesso, False caso contrário
        """
        if not self.connected:
            logger.error("S3 não está conectado")
            return False

        try:
            # Detectar content_type se não fornecido
            if not content_type:
                content_type, _ = mimetypes.guess_type(object_name)
                if not content_type:
                    content_type = 'application/octet-stream'

            # Preparar argumentos
            extra_args = {
                'ContentType': content_type
            }

            if metadata:
                extra_args['Metadata'] = metadata

            # Upload
            self.client.upload_fileobj(
                file_obj,
                self.bucket_name,
                object_name,
                ExtraArgs=extra_args
            )

            logger.info(f"Arquivo '{object_name}' enviado para S3")
            return True

        except ClientError as e:
            logger.error(f"Erro ao fazer upload: {e}")
            return False

    def download_file(
        self,
        object_name: str,
        file_obj: BinaryIO
    ) -> bool:
        """
        Download de arquivo do S3

        Args:
            object_name: Nome/path do objeto no S3
            file_obj: Objeto de arquivo binário para escrever

        Returns:
            True se sucesso, False caso contrário
        """
        if not self.connected:
            logger.error("S3 não está conectado")
            return False

        try:
            self.client.download_fileobj(
                self.bucket_name,
                object_name,
                file_obj
            )

            logger.info(f"Arquivo '{object_name}' baixado do S3")
            return True

        except ClientError as e:
            logger.error(f"Erro ao fazer download: {e}")
            return False

    def delete_file(self, object_name: str) -> bool:
        """
        Deleta um arquivo do S3

        Args:
            object_name: Nome/path do objeto no S3

        Returns:
            True se sucesso, False caso contrário
        """
        if not self.connected:
            logger.error("S3 não está conectado")
            return False

        try:
            self.client.delete_object(
                Bucket=self.bucket_name,
                Key=object_name
            )

            logger.info(f"Arquivo '{object_name}' deletado do S3")
            return True

        except ClientError as e:
            logger.error(f"Erro ao deletar arquivo: {e}")
            return False

    def file_exists(self, object_name: str) -> bool:
        """
        Verifica se um arquivo existe no S3

        Args:
            object_name: Nome/path do objeto no S3

        Returns:
            True se existe, False caso contrário
        """
        if not self.connected:
            return False

        try:
            self.client.head_object(
                Bucket=self.bucket_name,
                Key=object_name
            )
            return True
        except ClientError:
            return False

    def get_file_url(
        self,
        object_name: str,
        expiration: int = 3600
    ) -> Optional[str]:
        """
        Gera URL pré-assinada para acesso temporário ao arquivo

        Args:
            object_name: Nome/path do objeto no S3
            expiration: Tempo de expiração em segundos (padrão: 1 hora)

        Returns:
            URL pré-assinada ou None em caso de erro
        """
        if not self.connected:
            logger.error("S3 não está conectado")
            return None

        try:
            url = self.client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': object_name
                },
                ExpiresIn=expiration
            )

            return url

        except ClientError as e:
            logger.error(f"Erro ao gerar URL: {e}")
            return None

    def get_upload_url(
        self,
        object_name: str,
        expiration: int = 3600,
        content_type: Optional[str] = None
    ) -> Optional[str]:
        """
        Gera URL pré-assinada para upload direto

        Args:
            object_name: Nome/path do objeto no S3
            expiration: Tempo de expiração em segundos (padrão: 1 hora)
            content_type: MIME type do arquivo

        Returns:
            URL pré-assinada ou None em caso de erro
        """
        if not self.connected:
            logger.error("S3 não está conectado")
            return None

        try:
            params = {
                'Bucket': self.bucket_name,
                'Key': object_name
            }

            if content_type:
                params['ContentType'] = content_type

            url = self.client.generate_presigned_url(
                'put_object',
                Params=params,
                ExpiresIn=expiration
            )

            return url

        except ClientError as e:
            logger.error(f"Erro ao gerar URL de upload: {e}")
            return None

    def list_files(
        self,
        prefix: str = "",
        max_items: int = 1000
    ) -> list:
        """
        Lista arquivos no bucket

        Args:
            prefix: Prefixo para filtrar arquivos
            max_items: Número máximo de itens a retornar

        Returns:
            Lista de objetos
        """
        if not self.connected:
            logger.error("S3 não está conectado")
            return []

        try:
            response = self.client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix,
                MaxKeys=max_items
            )

            if 'Contents' not in response:
                return []

            return [
                {
                    'key': obj['Key'],
                    'size': obj['Size'],
                    'last_modified': obj['LastModified'],
                    'etag': obj['ETag']
                }
                for obj in response['Contents']
            ]

        except ClientError as e:
            logger.error(f"Erro ao listar arquivos: {e}")
            return []

    def get_file_metadata(self, object_name: str) -> Optional[dict]:
        """
        Obtém metadados de um arquivo

        Args:
            object_name: Nome/path do objeto no S3

        Returns:
            Dicionário com metadados ou None
        """
        if not self.connected:
            logger.error("S3 não está conectado")
            return None

        try:
            response = self.client.head_object(
                Bucket=self.bucket_name,
                Key=object_name
            )

            return {
                'content_type': response.get('ContentType'),
                'content_length': response.get('ContentLength'),
                'last_modified': response.get('LastModified'),
                'metadata': response.get('Metadata', {}),
                'etag': response.get('ETag')
            }

        except ClientError as e:
            logger.error(f"Erro ao obter metadados: {e}")
            return None


# Singleton instance
s3_client = S3Client()


def get_s3() -> S3Client:
    """Dependency para obter o cliente S3"""
    return s3_client
