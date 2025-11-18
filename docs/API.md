# Documentação da API

## Base URL

```
http://localhost:8000/api
```

## Autenticação

A API usa JWT (JSON Web Tokens) para autenticação.

### Headers

```
Authorization: Bearer <token>
```

## Endpoints

### Auth

#### POST /auth/register
Registra um novo usuário

**Body:**
```json
{
  "email": "usuario@example.com",
  "password": "senha123",
  "full_name": "Nome Completo",
  "role": "professor"  // ou "aluno"
}
```

**Response:** `201 Created`
```json
{
  "id": 1,
  "email": "usuario@example.com",
  "full_name": "Nome Completo",
  "role": "professor",
  "is_active": true,
  "created_at": "2024-01-01T00:00:00Z"
}
```

#### POST /auth/login
Realiza login

**Body:**
```json
{
  "email": "usuario@example.com",
  "password": "senha123"
}
```

**Response:** `200 OK`
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer"
}
```

#### GET /auth/me
Retorna dados do usuário autenticado

**Headers:** `Authorization: Bearer <token>`

**Response:** `200 OK`
```json
{
  "id": 1,
  "email": "usuario@example.com",
  "full_name": "Nome Completo",
  "role": "professor"
}
```

### Students

#### GET /students
Lista alunos com paginação

**Query Parameters:**
- `page` (int): Página (default: 1)
- `page_size` (int): Itens por página (default: 20, max: 100)
- `class_name` (string): Filtrar por turma
- `search` (string): Buscar por nome/email

**Response:** `200 OK`
```json
{
  "items": [
    {
      "id": 1,
      "full_name": "João Silva",
      "email": "joao@example.com",
      "enrollment_number": "2024001",
      "class_name": "Turma A",
      "created_at": "2024-01-01T00:00:00Z"
    }
  ],
  "total": 100,
  "page": 1,
  "page_size": 20,
  "total_pages": 5
}
```

#### POST /students
Cria novo aluno

**Body:**
```json
{
  "full_name": "João Silva",
  "email": "joao@example.com",
  "enrollment_number": "2024001",
  "class_name": "Turma A",
  "grade_level": "9º ano",
  "phone": "(11) 99999-9999",
  "birth_date": "2010-01-01"
}
```

**Response:** `201 Created`

#### PUT /students/{id}
Atualiza aluno

#### DELETE /students/{id}
Deleta aluno

### Assessments

#### GET /assessments
Lista avaliações

#### POST /assessments
Cria avaliação

**Body:**
```json
{
  "title": "Prova de Matemática",
  "description": "Conteúdo: Álgebra",
  "assessment_type": "prova",
  "max_score": 10.0,
  "weight": 1.0,
  "class_name": "Turma A",
  "due_date": "2024-12-31T23:59:59Z"
}
```

#### POST /assessments/{id}/grade
Lança nota de um aluno

**Body:**
```json
{
  "student_id": 1,
  "score": 8.5,
  "feedback": "Bom desempenho!"
}
```

#### GET /assessments/{id}/statistics
Retorna estatísticas da avaliação

**Response:**
```json
{
  "assessment_id": 1,
  "total_students": 30,
  "graded_count": 25,
  "pending_count": 5,
  "average_score": 7.5,
  "median_score": 8.0,
  "min_score": 4.0,
  "max_score": 10.0,
  "std_deviation": 1.5
}
```

### Privacy

#### GET /privacy/consent
Lista consentimentos LGPD

#### POST /privacy/consent
Registra consentimento

**Body:**
```json
{
  "student_id": 1,
  "consent_type": "data_processing",
  "purpose": "Processamento de dados acadêmicos",
  "description": "Consentimento para uso de IA",
  "expires_at": "2025-12-31T23:59:59Z"
}
```

#### POST /privacy/consent/{id}/revoke
Revoga consentimento

### Chat

#### POST /chat/message
Envia mensagem e recebe resposta da IA

**Body:**
```json
{
  "content": "Como posso melhorar o desempenho dos alunos?",
  "conversation_id": 1  // opcional
}
```

**Response:**
```json
{
  "message": {
    "id": 123,
    "content": "Resposta da IA...",
    "role": "assistant",
    "created_at": "2024-01-01T00:00:00Z"
  },
  "conversation": {
    "id": 1,
    "title": "Como posso melhorar...",
    "created_at": "2024-01-01T00:00:00Z"
  },
  "context_used": [
    {
      "content": "Contexto relevante...",
      "similarity": 0.85
    }
  ]
}
```

#### GET /chat/history/{conversation_id}
Retorna histórico da conversa

#### POST /chat/upload
Upload de documento

**Form Data:**
- `file`: Arquivo (max 10MB)
- `conversation_id`: ID da conversa (opcional)

## Códigos de Status

- `200 OK`: Sucesso
- `201 Created`: Recurso criado
- `204 No Content`: Sucesso sem conteúdo
- `400 Bad Request`: Erro de validação
- `401 Unauthorized`: Não autenticado
- `403 Forbidden`: Sem permissão
- `404 Not Found`: Recurso não encontrado
- `422 Unprocessable Entity`: Erro de validação
- `500 Internal Server Error`: Erro do servidor

## Rate Limiting

- API geral: 100 req/s
- Auth endpoints: 10 req/s
- Implementado no Nginx

## Documentação Interativa

Acesse `http://localhost:8000/docs` para documentação interativa (Swagger UI).
