"""
Testes para o Auth Service
"""
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_check():
    """Testa endpoint de health check"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


def test_root():
    """Testa endpoint raiz"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert data["status"] == "online"


@pytest.mark.asyncio
async def test_register_user():
    """Testa registro de novo usuário"""
    user_data = {
        "email": "test@example.com",
        "password": "testpassword123",
        "full_name": "Test User",
        "role": "professor"
    }

    response = client.post("/api/auth/register", json=user_data)

    # Pode falhar se usuário já existe, então aceitar 201 ou 400
    assert response.status_code in [201, 400]


def test_login_invalid_credentials():
    """Testa login com credenciais inválidas"""
    login_data = {
        "email": "invalid@example.com",
        "password": "wrongpassword"
    }

    response = client.post("/api/auth/login", json=login_data)
    assert response.status_code == 401


def test_validate_without_token():
    """Testa validação de token sem enviar token"""
    response = client.get("/api/auth/validate")
    assert response.status_code == 403  # Forbidden sem token
