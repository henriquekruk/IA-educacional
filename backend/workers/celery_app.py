"""
Configuração do Celery para background jobs
"""
from celery import Celery
from core.config import settings

# Criar app Celery
celery_app = Celery(
    "education_system",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "workers.tasks.embeddings",
        "workers.tasks.llm",
        "workers.tasks.documents"
    ]
)

# Configuração
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutos
    task_soft_time_limit=25 * 60,  # 25 minutos
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# Configuração de rotas
celery_app.conf.task_routes = {
    'workers.tasks.embeddings.*': {'queue': 'embeddings'},
    'workers.tasks.llm.*': {'queue': 'llm'},
    'workers.tasks.documents.*': {'queue': 'documents'},
}

if __name__ == '__main__':
    celery_app.start()
