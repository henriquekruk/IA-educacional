# Guia de Instalação

## Pré-requisitos

- Docker 20.10+
- Docker Compose 2.0+
- Git
- Node.js 18+ (para desenvolvimento local)
- Python 3.11+ (para desenvolvimento local)

## Instalação com Docker (Recomendado)

### 1. Clone o Repositório

```bash
git clone <repository-url>
cd teste
```

### 2. Configure as Variáveis de Ambiente

```bash
cp .env.example .env
```

Edite o arquivo `.env` com suas configurações:
- Adicione suas chaves de API (OpenAI/Anthropic)
- Configure credenciais de AWS/S3 se necessário
- Ajuste senhas e secrets

### 3. Inicie os Serviços

```bash
docker-compose up -d
```

Isso irá iniciar todos os serviços:
- PostgreSQL (porta 5432)
- Redis (porta 6379)
- Milvus Vector DB (porta 19530)
- Backend API (porta 8000)
- Celery Workers
- Frontend Professor (porta 3000)
- Frontend Aluno (porta 3001)
- Nginx Gateway (porta 80)
- Prometheus (porta 9090)
- Grafana (porta 3002)

### 4. Execute as Migrations

```bash
docker-compose exec backend alembic upgrade head
```

### 5. Crie um Usuário Admin (Opcional)

```bash
docker-compose exec backend python -c "
from sqlalchemy import create_engine
from models.user import User, UserRole
from core.security import password_handler
from core.config import settings

engine = create_engine(settings.DATABASE_URL.replace('+asyncpg', ''))
from sqlalchemy.orm import sessionmaker
Session = sessionmaker(bind=engine)
session = Session()

admin = User(
    email='admin@example.com',
    hashed_password=password_handler.hash_password('admin123'),
    full_name='Administrador',
    role=UserRole.PROFESSOR,
    is_active=True
)
session.add(admin)
session.commit()
print('Usuário admin criado com sucesso!')
"
```

### 6. Acesse as Aplicações

- **API Backend:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **Frontend Professor:** http://localhost:3000
- **Frontend Aluno:** http://localhost:3001
- **Grafana:** http://localhost:3002 (admin/admin)
- **Prometheus:** http://localhost:9090

## Instalação Local (Desenvolvimento)

### Backend

```bash
cd backend

# Criar ambiente virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows

# Instalar dependências
pip install -r requirements.txt

# Configurar banco de dados
createdb education_db
alembic upgrade head

# Iniciar servidor
uvicorn main:app --reload --port 8000
```

### Frontend Professor

```bash
cd frontend-professor

# Instalar dependências
npm install

# Iniciar servidor de desenvolvimento
npm run dev
```

### Frontend Aluno

```bash
cd frontend-aluno

# Instalar dependências
npm install

# Iniciar servidor de desenvolvimento
npm run dev
```

### Celery Workers

```bash
cd backend
celery -A workers.celery_app worker --loglevel=info
```

## Verificação

Para verificar se tudo está funcionando:

```bash
# Health check da API
curl http://localhost:8000/health

# Verificar serviços Docker
docker-compose ps

# Ver logs
docker-compose logs -f backend
```

## Troubleshooting

### Porta já em uso

Se alguma porta já estiver em uso, edite o `docker-compose.yml` e altere as portas.

### Erro de conexão com banco de dados

Aguarde alguns segundos para o PostgreSQL inicializar completamente, então execute as migrations novamente.

### Erro com Milvus

O Milvus pode demorar para inicializar. Verifique os logs:

```bash
docker-compose logs milvus-standalone
```

### Limpar e reiniciar

```bash
docker-compose down -v
docker-compose up -d
docker-compose exec backend alembic upgrade head
```
