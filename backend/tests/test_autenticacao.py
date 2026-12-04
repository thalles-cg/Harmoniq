from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from src.database import dependencies
from src.service import autenticacao, token


# Autenticação

def test_autenticar_usuario_com_senha_correta(monkeypatch):
    usuario = SimpleNamespace(
        id=1,
        email="usuario@teste.com",
        senha_hash="hash_senha",
    )

    class FakeSession:
        def scalar(self, consulta):
            return usuario

    monkeypatch.setattr(
        autenticacao.password_hash,
        "verify",
        lambda senha, senha_hash: senha == "123456" and senha_hash == "hash_senha",
    )

    resultado = autenticacao.autenticar_usuario(
        FakeSession(),
        "usuario@teste.com",
        "123456",
    )

    assert resultado is usuario


def test_autenticar_usuario_com_email_inexistente():
    class FakeSession:
        def scalar(self, consulta):
            return None

    resultado = autenticacao.autenticar_usuario(
        FakeSession(),
        "inexistente@teste.com",
        "123456",
    )

    assert resultado is None


def test_autenticar_usuario_com_senha_incorreta(monkeypatch):
    usuario = SimpleNamespace(
        id=1,
        email="usuario@teste.com",
        senha_hash="hash_senha",
    )

    class FakeSession:
        def scalar(self, consulta):
            return usuario

    monkeypatch.setattr(
        autenticacao.password_hash,
        "verify",
        lambda senha, senha_hash: False,
    )

    resultado = autenticacao.autenticar_usuario(
        FakeSession(),
        "usuario@teste.com",
        "senha_incorreta",
    )

    assert resultado is None


# JWT

def test_criar_token_contem_identificador_e_expiracao(monkeypatch):
    monkeypatch.setattr(token, "JWT_SECRET_KEY", "chave_secreta_de_teste_com_mais_de_32_bytes")
    monkeypatch.setattr(token, "JWT_ALGORITHM", "HS256")
    monkeypatch.setattr(token, "JWT_ACCESS_TOKEN_EXPIRE_MINUTES", 60)

    resultado = token.criar_token_acesso(123)

    payload = jwt.decode(
        resultado,
        "chave_secreta_de_teste_com_mais_de_32_bytes",
        algorithms=["HS256"],
    )

    assert payload["sub"] == "123"
    assert "exp" in payload


def test_obter_usuario_id_com_token_valido(monkeypatch):
    monkeypatch.setattr(token, "JWT_SECRET_KEY", "chave_secreta_de_teste_com_mais_de_32_bytes")
    monkeypatch.setattr(token, "JWT_ALGORITHM", "HS256")

    token_jwt = jwt.encode(
        {
            "sub": "123",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
        },
        "chave_secreta_de_teste_com_mais_de_32_bytes",
        algorithm="HS256",
    )

    credenciais = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token_jwt,
    )

    resultado = dependencies.obter_usuario_id(credenciais)

    assert resultado == 123


def test_obter_usuario_id_rejeita_token_invalido(monkeypatch):
    monkeypatch.setattr(token, "JWT_SECRET_KEY", "chave_secreta_de_teste_com_mais_de_32_bytes")
    monkeypatch.setattr(token, "JWT_ALGORITHM", "HS256")

    credenciais = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials="token_invalido",
    )

    with pytest.raises(HTTPException) as erro:
        dependencies.obter_usuario_id(credenciais)

    assert erro.value.status_code == 401


def test_obter_usuario_id_rejeita_token_expirado(monkeypatch):
    monkeypatch.setattr(token, "JWT_SECRET_KEY", "chave_secreta_de_teste_com_mais_de_32_bytes")
    monkeypatch.setattr(token, "JWT_ALGORITHM", "HS256")

    token_jwt = jwt.encode(
        {
            "sub": "123",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=10),
        },
        "chave_secreta_de_teste_com_mais_de_32_bytes",
        algorithm="HS256",
    )

    credenciais = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token_jwt,
    )

    with pytest.raises(HTTPException) as erro:
        dependencies.obter_usuario_id(credenciais)

    assert erro.value.status_code == 401


def test_obter_usuario_id_rejeita_token_sem_sub(monkeypatch):
    monkeypatch.setattr(token, "JWT_SECRET_KEY", "chave_secreta_de_teste_com_mais_de_32_bytes")
    monkeypatch.setattr(token, "JWT_ALGORITHM", "HS256")

    token_jwt = jwt.encode(
        {
            "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
        },
        "chave_secreta_de_teste_com_mais_de_32_bytes",
        algorithm="HS256",
    )

    credenciais = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token_jwt,
    )

    with pytest.raises(HTTPException) as erro:
        dependencies.obter_usuario_id(credenciais)

    assert erro.value.status_code == 401


# Autorização administrativa

class FakeSession:
    def __init__(self, usuario):
        self.usuario = usuario

    def scalar(self, consulta):
        return self.usuario


def test_obter_admin_permite_usuario_administrador():
    admin = SimpleNamespace(
        id=1,
        papel="ADMIN",
    )

    resultado = dependencies.obter_admin(
        usuario_id=1,
        db=FakeSession(admin),
    )

    assert resultado is admin


def test_obter_admin_rejeita_usuario_comum():
    usuario = SimpleNamespace(
        id=2,
        papel="USUARIO",
    )

    with pytest.raises(HTTPException) as erro:
        dependencies.obter_admin(
            usuario_id=2,
            db=FakeSession(usuario),
        )

    assert erro.value.status_code == 403


def test_obter_admin_rejeita_usuario_inexistente():
    with pytest.raises(HTTPException) as erro:
        dependencies.obter_admin(
            usuario_id=999,
            db=FakeSession(None),
        )

    assert erro.value.status_code == 401