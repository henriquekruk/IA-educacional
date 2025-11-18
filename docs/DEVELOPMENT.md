# Guia de Desenvolvimento

## Estrutura do Projeto

```
teste/
├── backend/                 # FastAPI Backend
│   ├── core/               # Configurações centrais
│   ├── models/             # Models SQLAlchemy
│   ├── schemas/            # Schemas Pydantic
│   ├── services/           # Microsserviços
│   ├── workers/            # Celery workers
│   ├── tests/              # Testes
│   └── main.py             # Aplicação principal
├── frontend-professor/     # Frontend NextJS Professor
├── frontend-aluno/        # Frontend NextJS Aluno
├── gateway/               # Nginx configs
├── infra/                 # Docker e infraestrutura
├── monitoring/            # Prometheus/Grafana
└── docs/                  # Documentação
```

## Backend Development

### Adicionando um Novo Endpoint

1. **Criar Schema Pydantic** em `schemas/`:

```python
# schemas/exemplo.py
from pydantic import BaseModel

class ExemploCreate(BaseModel):
    nome: str
    descricao: str

class ExemploResponse(ExemploCreate):
    id: int
    created_at: datetime
```

2. **Criar Model SQLAlchemy** em `models/`:

```python
# models/exemplo.py
from sqlalchemy import Column, Integer, String, DateTime
from core.database import Base

class Exemplo(Base):
    __tablename__ = "exemplos"

    id = Column(Integer, primary_key=True)
    nome = Column(String(255), nullable=False)
    descricao = Column(String(500))
    created_at = Column(DateTime, server_default=func.now())
```

3. **Criar Router** em `services/exemplo/`:

```python
# services/exemplo/router.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from core.database import get_db

router = APIRouter()

@router.post("/", response_model=ExemploResponse)
async def create_exemplo(
    data: ExemploCreate,
    db: AsyncSession = Depends(get_db)
):
    # Implementação
    pass
```

4. **Registrar no main.py**:

```python
from services.exemplo.router import router as exemplo_router
app.include_router(exemplo_router, prefix="/api/exemplos", tags=["Exemplos"])
```

### Rodando Testes

```bash
# Todos os testes
pytest

# Com coverage
pytest --cov=.

# Testes específicos
pytest tests/test_auth.py

# Watch mode
pytest-watch
```

### Migrations

```bash
# Criar nova migration
alembic revision --autogenerate -m "Descrição da alteração"

# Aplicar migrations
alembic upgrade head

# Reverter última migration
alembic downgrade -1

# Ver histórico
alembic history
```

### Background Jobs

Criar nova task em `workers/tasks/`:

```python
# workers/tasks/exemplo.py
from workers.celery_app import celery_app

@celery_app.task(bind=True, max_retries=3)
def process_example(self, data):
    try:
        # Processamento
        return {"success": True}
    except Exception as e:
        raise self.retry(exc=e, countdown=2 ** self.request.retries)
```

## Frontend Development

### Estrutura NextJS

```
frontend-professor/
├── app/                # App Router (Next.js 14)
│   ├── page.tsx       # Home page
│   ├── layout.tsx     # Layout global
│   ├── login/         # Páginas de login
│   └── dashboard/     # Dashboard
├── components/        # Componentes React
├── lib/              # Utilitários
│   ├── api.ts        # Cliente API
│   └── store.ts      # Zustand store
└── public/           # Assets estáticos
```

### Adicionando Nova Página

```typescript
// app/nova-pagina/page.tsx
'use client';

import { useState } from 'react';

export default function NovaPagina() {
  const [data, setData] = useState(null);

  return (
    <div className="p-8">
      <h1 className="text-3xl font-bold">Nova Página</h1>
      {/* Conteúdo */}
    </div>
  );
}
```

### Fazendo Chamadas API

```typescript
import { studentsAPI } from '@/lib/api';

// Listar alunos
const response = await studentsAPI.list({ page: 1, page_size: 20 });

// Criar aluno
const newStudent = await studentsAPI.create({
  full_name: "João Silva",
  email: "joao@example.com",
  // ...
});
```

## Code Style

### Python (Backend)

Seguimos PEP 8:

```bash
# Lint
flake8 .

# Format
black .

# Sort imports
isort .
```

### TypeScript (Frontend)

Seguimos ESLint + Prettier:

```bash
# Lint
npm run lint

# Format
npm run format
```

## Git Workflow

1. **Branch naming:**
   - `feature/nome-da-feature`
   - `bugfix/descricao-do-bug`
   - `hotfix/descricao-urgente`

2. **Commits:**
   - Use mensagens descritivas
   - Prefira commits pequenos e focados
   - Formato: `tipo: descrição`
   - Tipos: feat, fix, docs, style, refactor, test, chore

3. **Pull Requests:**
   - Crie PR para `develop`
   - Aguarde review
   - Ensure CI passa
   - Merge após aprovação

## Debugging

### Backend

```python
# Adicionar breakpoint
import pdb; pdb.set_trace()

# Ou usar debugpy (VS Code)
import debugpy
debugpy.listen(5678)
debugpy.wait_for_client()
```

### Frontend

```typescript
// Console log
console.log('Debug:', data);

// React DevTools
// Instalar extensão do navegador
```

## Performance

### Backend

- Use async/await para I/O
- Cache com Redis quando apropriado
- Índices no banco de dados
- Paginação em listagens

### Frontend

- Use `useMemo` e `useCallback`
- Lazy loading de componentes
- Otimização de imagens
- Code splitting

## Segurança

- Nunca commitar secrets (.env)
- Validar todos os inputs
- Sanitizar outputs
- Rate limiting em endpoints sensíveis
- HTTPS em produção
- Tokens JWT com expiration curta

## Recursos

- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [Next.js Docs](https://nextjs.org/docs)
- [SQLAlchemy Docs](https://docs.sqlalchemy.org/)
- [Celery Docs](https://docs.celeryq.dev/)
