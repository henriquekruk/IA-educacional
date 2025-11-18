# Sistema Educacional Completo

Sistema educacional full-stack com arquitetura de microsserviços, incluindo backend FastAPI, frontends NextJS para professores e alunos, integração com IA, e infraestrutura completa.

## 🏗️ Arquitetura

Este projeto implementa uma arquitetura de microsserviços com os seguintes componentes:

- **Backend FastAPI**: API principal com microsserviços modulares
- **Frontend Professor**: Interface NextJS para professores
- **Frontend Aluno**: Interface NextJS para alunos
- **Gateway**: Nginx como reverse proxy e balanceador de carga
- **Bancos de Dados**: PostgreSQL (principal), Redis (cache), Vector DB (embeddings)
- **Background Jobs**: Celery com Redis como broker
- **Object Storage**: S3 para uploads
- **Monitoramento**: Prometheus + Grafana

## 📁 Estrutura do Projeto

```
.
├── backend/              # API FastAPI
│   ├── main.py
│   ├── core/            # Configurações centrais
│   ├── models/          # Models SQLAlchemy
│   ├── schemas/         # Schemas Pydantic
│   ├── services/        # Microsserviços
│   └── workers/         # Celery workers
├── frontend-professor/   # NextJS - Professores
├── frontend-aluno/      # NextJS - Alunos
├── gateway/             # Nginx configs
├── infra/               # Docker e infraestrutura
└── monitoring/          # Prometheus + Grafana
```

## 🚀 Tecnologias

### Backend
- FastAPI 0.104+
- SQLAlchemy 2.0 (async)
- Alembic (migrations)
- Pydantic v2
- Redis
- Celery
- Boto3 (S3)
- OpenAI/Anthropic SDK
- PyJWT

### Frontend
- Next.js 14+ (App Router)
- React 18+
- TypeScript
- Axios
- Tailwind CSS
- Recharts

### Infraestrutura
- Docker & Docker Compose
- Nginx
- PostgreSQL 15+
- Redis 7+
- Milvus (Vector DB)

## 🔧 Instalação

Para instruções detalhadas de instalação, consulte [docs/INSTALLATION.md](docs/INSTALLATION.md).

### Quick Start

```bash
# Clone o repositório
git clone <repo-url>
cd teste

# Configure as variáveis de ambiente
cp .env.example .env

# Suba todos os serviços com Docker
docker-compose up -d

# Execute as migrations
docker-compose exec backend alembic upgrade head

# Acesse as aplicações:
# - Frontend Professor: http://localhost:3000
# - Frontend Aluno: http://localhost:3001
# - API Backend: http://localhost:8000
# - API Docs: http://localhost:8000/docs
# - Grafana: http://localhost:3002
```

### Setup Local (Desenvolvimento)

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # ou venv\Scripts\activate no Windows
pip install -r requirements.txt

# Execute as migrations
alembic upgrade head

# Inicie o servidor
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend Professor

```bash
cd frontend-professor
npm install
npm run dev
```

#### Frontend Aluno

```bash
cd frontend-aluno
npm install
npm run dev
```

## 🔑 Configuração de Ambiente

Crie um arquivo `.env` na raiz do projeto com as seguintes variáveis:

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/education_db

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT
JWT_SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=30

# OpenAI / Anthropic
OPENAI_API_KEY=your-openai-key
# ou
ANTHROPIC_API_KEY=your-anthropic-key

# S3 / Object Storage
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_REGION=us-east-1
S3_BUCKET_NAME=education-system-uploads

# Vector DB
MILVUS_HOST=localhost
MILVUS_PORT=19530

# Frontend URLs (para CORS)
FRONTEND_PROFESSOR_URL=http://localhost:3000
FRONTEND_ALUNO_URL=http://localhost:3001

# Celery
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2
```

## 📚 Serviços da API

### Auth Service
- `POST /api/auth/login` - Login com JWT
- `POST /api/auth/refresh` - Refresh token
- `POST /api/auth/logout` - Logout
- `GET /api/auth/validate` - Validar token

### Students Service
- `GET /api/students` - Listar alunos
- `GET /api/students/{id}` - Buscar aluno
- `POST /api/students` - Criar aluno
- `PUT /api/students/{id}` - Atualizar aluno
- `DELETE /api/students/{id}` - Deletar aluno

### Privacy Service
- `GET /api/privacy/consent` - Obter consentimentos
- `POST /api/privacy/consent` - Registrar consentimento
- `PUT /api/privacy/consent/{id}` - Atualizar consentimento

### Assessments Service
- `GET /api/assessments` - Listar avaliações
- `POST /api/assessments` - Criar avaliação
- `GET /api/assessments/{id}/results` - Resultados
- `POST /api/assessments/{id}/grade` - Registrar nota

### Chat Service
- `POST /api/chat/message` - Enviar mensagem
- `GET /api/chat/history` - Histórico
- `POST /api/chat/upload` - Upload de documentos

## 🧪 Testes

### Backend
```bash
cd backend
pytest
pytest --cov=. --cov-report=html
```

### Frontend
```bash
cd frontend-professor  # ou frontend-aluno
npm test
npm run test:e2e
```

## 📊 Monitoramento

- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3002 (admin/admin)
- **Logs**: Centralizados no Docker

## 🔒 Segurança

- Autenticação JWT com refresh tokens
- Senhas hasheadas com bcrypt
- Rate limiting no gateway
- CORS configurado
- Consentimentos LGPD registrados
- Validação de inputs com Pydantic

## 🤝 Contribuindo

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

## 📝 Licença

Este projeto está sob a licença MIT.

## 📚 Documentação

- [Guia de Instalação](docs/INSTALLATION.md)
- [Guia de Desenvolvimento](docs/DEVELOPMENT.md)
- [Documentação da API](docs/API.md)
- [API Interativa (Swagger)](http://localhost:8000/docs)

## 🎯 Próximos Passos

Após a instalação:

1. Acesse http://localhost:8000/docs para explorar a API
2. Crie um usuário professor via API
3. Faça login no frontend professor (http://localhost:3000)
4. Comece a cadastrar alunos e criar avaliações
5. Experimente o chat com IA

## 🤝 Contribuindo

Consulte [DEVELOPMENT.md](docs/DEVELOPMENT.md) para guidelines de desenvolvimento.

## 👥 Equipe

Desenvolvido para sistema educacional moderno com foco em privacidade, performance e experiência do usuário.
