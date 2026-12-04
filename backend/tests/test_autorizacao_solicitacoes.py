import jwt
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.database import Base, dependencies
from src.index import app
from src.model.usuario import Usuario
from src.model.nota import Nota
from src.model.acorde import Acorde
from src.model.acorde_nota import AcordeNota
from src.model.qualidade_acorde import QualidadeAcorde
from src.model.artista import Artista
from src.model.album import Album
from src.model.musica import Musica
from src.model.musica_acorde import MusicaAcorde
from src.model.musica_artista import MusicaArtista
from src.model.musica_interrupcao import MusicaInterrupcao
from src.model.genero import Genero
from src.model.musica_genero import MusicaGenero
from src.model.favorito import Favorito
from src.model.solicitacao_acorde import SolicitacaoAcorde
from src.model.solicitacao_musica import SolicitacaoMusica
from src.model.solicitacao_musica_acorde import SolicitacaoMusicaAcorde


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)

    Session = sessionmaker(bind=engine, autoflush=False)
    session = Session()

    yield session

    session.close()
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def usuario_comum(db):
    usuario = Usuario(
        nome="Usuário Teste",
        email="usuario@teste.com",
        senha_hash="hash_teste",
        papel="USUARIO",
    )

    db.add(usuario)
    db.commit()
    db.refresh(usuario)

    return usuario


@pytest.fixture
def client(db):
    def obter_db_teste():
        yield db

    app.dependency_overrides[dependencies.get_db] = obter_db_teste

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def token_usuario(monkeypatch, usuario_comum):
    chave = "chave_secreta_de_teste_com_mais_de_32_bytes"

    monkeypatch.setattr(
        dependencies.token_service,
        "JWT_SECRET_KEY",
        chave,
    )
    monkeypatch.setattr(
        dependencies.token_service,
        "JWT_ALGORITHM",
        "HS256",
    )

    return jwt.encode(
        {"sub": str(usuario_comum.id)},
        chave,
        algorithm="HS256",
    )


@pytest.mark.parametrize(
    ("endpoint", "dados"),
    [
        (
            "/solicitacoes-musicas/1/aprovar",
            None,
        ),
        (
            "/solicitacoes-musicas/1/rejeitar",
            {"motivo": "Solicitação inválida."},
        ),
        (
            "/solicitacoes-acordes/1/aprovar",
            {
                "codigo": "teste",
                "sufixo": "teste",
                "nome": "Qualidade de teste",
                "descricao": "Descrição de teste.",
                "intervalos": [0, 4, 7],
            },
        ),
        (
            "/solicitacoes-acordes/1/rejeitar",
            {"motivo": "Solicitação inválida."},
        ),
    ],
)
def test_usuario_comum_nao_pode_avaliar_solicitacoes(
    client,
    token_usuario,
    endpoint,
    dados,
):
    resposta = client.post(
        endpoint,
        json=dados,
        headers={
            "Authorization": f"Bearer {token_usuario}",
        },
    )

    assert resposta.status_code == 403
    assert resposta.json()["detail"] == (
        "Acesso permitido somente para administradores"
    )