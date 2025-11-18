"""
FastAPI - Sistema Educacional
Aplicação principal com todos os microsserviços
"""
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager
import logging
import time

from core.config import settings
from core.database import init_db, close_db
from core.redis import redis_client
from core.vectordb import vectordb_client
from core.storage import s3_client

# Configurar logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Context manager para gerenciar lifecycle da aplicação
    Startup e shutdown events
    """
    # Startup
    logger.info("🚀 Iniciando Sistema Educacional...")

    try:
        # Conectar ao Redis
        await redis_client.connect()
        logger.info("✅ Redis conectado")

        # Conectar ao Vector DB
        try:
            await vectordb_client.connect()
        except Exception as e:
            logger.warning(f"⚠️  Vector DB não disponível: {e}")

        # Conectar ao S3
        try:
            s3_client.connect()
        except Exception as e:
            logger.warning(f"⚠️  S3 não disponível: {e}")

        # Inicializar banco de dados (apenas em dev)
        if settings.ENVIRONMENT == "development":
            await init_db()
            logger.info("✅ Banco de dados inicializado")

        logger.info("✅ Sistema pronto!")

    except Exception as e:
        logger.error(f"❌ Erro no startup: {e}")
        raise

    yield

    # Shutdown
    logger.info("🛑 Encerrando Sistema Educacional...")

    try:
        await redis_client.disconnect()
        await vectordb_client.disconnect()
        await close_db()
        logger.info("✅ Recursos liberados")
    except Exception as e:
        logger.error(f"❌ Erro no shutdown: {e}")


# Criar aplicação FastAPI
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Sistema Educacional com IA - Backend API",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Middleware para logging de requests
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Middleware para log de todas as requests"""
    start_time = time.time()

    # Log da request
    logger.info(f"➡️  {request.method} {request.url.path}")

    # Processar request
    try:
        response = await call_next(request)

        # Log da response
        process_time = time.time() - start_time
        logger.info(
            f"⬅️  {request.method} {request.url.path} "
            f"[{response.status_code}] {process_time:.3f}s"
        )

        # Adicionar header com tempo de processamento
        response.headers["X-Process-Time"] = str(process_time)

        return response

    except Exception as e:
        process_time = time.time() - start_time
        logger.error(
            f"❌ {request.method} {request.url.path} "
            f"Error: {str(e)} [{process_time:.3f}s]"
        )
        raise


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handler para erros de validação"""
    errors = []
    for error in exc.errors():
        errors.append({
            "field": " -> ".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "Erro de validação",
            "errors": errors
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handler para exceções gerais"""
    logger.error(f"Erro não tratado: {exc}", exc_info=True)

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Erro interno do servidor",
            "message": str(exc) if settings.DEBUG else "Ocorreu um erro inesperado"
        }
    )


# Rotas básicas
@app.get("/", tags=["Root"])
async def root():
    """Endpoint raiz"""
    return {
        "message": "Sistema Educacional API",
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "status": "online"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    try:
        # Verificar Redis
        redis_ok = await redis_client.redis.ping() if redis_client.redis else False

        return {
            "status": "healthy",
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
            "services": {
                "api": "ok",
                "redis": "ok" if redis_ok else "error",
                "database": "ok"  # TODO: adicionar check real
            }
        }
    except Exception as e:
        logger.error(f"Health check falhou: {e}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "error": str(e)
            }
        )


# Importar e registrar routers dos serviços
from services.auth.router import router as auth_router
from services.students.router import router as students_router
from services.privacy.router import router as privacy_router
from services.assessments.router import router as assessments_router
from services.chat.router import router as chat_router

app.include_router(auth_router, prefix="/api/auth", tags=["Auth"])
app.include_router(students_router, prefix="/api/students", tags=["Students"])
app.include_router(privacy_router, prefix="/api/privacy", tags=["Privacy"])
app.include_router(assessments_router, prefix="/api/assessments", tags=["Assessments"])
app.include_router(chat_router, prefix="/api/chat", tags=["Chat"])


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
