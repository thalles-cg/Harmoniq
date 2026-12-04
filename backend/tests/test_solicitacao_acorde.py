import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.database import Base
from src.model import (
    Acorde,
    AcordeNota,
    Nota,
    QualidadeAcorde,
    SolicitacaoAcorde,
    Usuario,
)
from src.schema.solicitacao_acorde import SolicitacaoAcordeAprovacao
from src.service.solicitacao_acorde import (
    aprovar_solicitacao,
    criar_solicitacao,
    rejeitar_solicitacao,
)


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    tabelas = [
        Usuario.__table__,
        Nota.__table__,
        QualidadeAcorde.__table__,
        Acorde.__table__,
        AcordeNota.__table__,
        SolicitacaoAcorde.__table__,
    ]

    Base.metadata.create_all(engine, tables=tabelas)

    Session = sessionmaker(bind=engine, autoflush=False)
    session = Session()

    yield session

    session.close()
    Base.metadata.drop_all(engine, tables=tabelas)
    engine.dispose()


@pytest.fixture
def usuario(db):
    usuario = Usuario(
        nome="Usuário de Teste",
        email="teste@harmoniq.com",
        senha_hash="hash_teste",
        papel="USUARIO",
    )

    db.add(usuario)
    db.commit()
    db.refresh(usuario)

    return usuario


@pytest.fixture
def notas(db):
    nomes = [
        "C", "C#", "D", "D#", "E", "F",
        "F#", "G", "G#", "A", "A#", "B",
    ]

    registros = []

    for pitch_class, nome in enumerate(nomes):
        nota = Nota(
            nome=nome,
            pitch_class=pitch_class,
        )
        db.add(nota)
        registros.append(nota)

    db.commit()

    return registros


def criar_dados_aprovacao():
    return SolicitacaoAcordeAprovacao(
        codigo="add9",
        sufixo="add9",
        nome="Acorde com nona adicionada",
        descricao="Acorde maior com nona adicionada.",
        intervalos=[0, 4, 7, 14],
    )


# --------------------------------------------------
# Criação de solicitações
# --------------------------------------------------

def test_criar_solicitacao_com_usuario_inexistente(db):
    from types import SimpleNamespace

    dados = SimpleNamespace(nome_cifra="Cadd9")

    with pytest.raises(LookupError, match="Usuário não encontrado"):
        criar_solicitacao(db, 999, dados)


def test_criar_solicitacao_com_cifra_valida(db, usuario):
    from types import SimpleNamespace

    dados = SimpleNamespace(nome_cifra="Cadd9")

    solicitacao = criar_solicitacao(db, usuario.id, dados)

    assert solicitacao.id is not None
    assert solicitacao.nome_cifra == "Cadd9"
    assert solicitacao.status == "PENDENTE"
    assert solicitacao.usuario_id == usuario.id


def test_impedir_solicitacao_pendente_duplicada(db, usuario):
    from types import SimpleNamespace

    dados = SimpleNamespace(nome_cifra="Cadd9")

    criar_solicitacao(db, usuario.id, dados)

    with pytest.raises(
        ValueError,
        match="Já existe uma solicitação pendente",
    ):
        criar_solicitacao(db, usuario.id, dados)


# --------------------------------------------------
# Rejeição de solicitações
# --------------------------------------------------

def test_rejeitar_solicitacao_com_motivo_valido(db, usuario):
    solicitacao = SolicitacaoAcorde(
        usuario_id=usuario.id,
        nome_cifra="Cadd9",
        status="PENDENTE",
    )

    db.add(solicitacao)
    db.commit()

    resultado = rejeitar_solicitacao(
        db,
        solicitacao.id,
        "Intervalos informados incorretamente.",
    )

    assert resultado.status == "REJEITADA"
    assert resultado.motivo_rejeicao == "Intervalos informados incorretamente."
    assert resultado.data_avaliacao is not None


def test_impedir_rejeicao_sem_motivo(db, usuario):
    solicitacao = SolicitacaoAcorde(
        usuario_id=usuario.id,
        nome_cifra="Cadd9",
        status="PENDENTE",
    )

    db.add(solicitacao)
    db.commit()

    with pytest.raises(ValueError, match="motivo"):
        rejeitar_solicitacao(db, solicitacao.id, "   ")

    db.refresh(solicitacao)

    assert solicitacao.status == "PENDENTE"


# --------------------------------------------------
# Aprovação de solicitações
# --------------------------------------------------

def test_aprovar_solicitacao_cria_12_acordes_e_associacoes(
    db,
    usuario,
    notas,
):
    solicitacao = SolicitacaoAcorde(
        usuario_id=usuario.id,
        nome_cifra="Cadd9",
        status="PENDENTE",
    )

    db.add(solicitacao)
    db.commit()

    resultado = aprovar_solicitacao(
        db,
        solicitacao.id,
        criar_dados_aprovacao(),
    )

    acordes = db.query(Acorde).all()
    qualidade = db.query(QualidadeAcorde).one()
    associacoes = db.query(AcordeNota).all()

    assert resultado.status == "APROVADA"
    assert resultado.acorde_id is not None

    assert qualidade.codigo == "add9"
    assert qualidade.sufixo == "add9"
    assert qualidade.intervalos == [0, 4, 7, 14]

    assert len(acordes) == 12
    assert len(associacoes) == 48

    acorde_solicitado = db.query(Acorde).filter_by(
        id=resultado.acorde_id
    ).one()

    assert acorde_solicitado.nome_cifra == "Cadd9"


def test_reverter_aprovacao_quando_falhar_criacao_das_associacoes(
    db,
    usuario,
    notas,
    monkeypatch,
):
    solicitacao = SolicitacaoAcorde(
        usuario_id=usuario.id,
        nome_cifra="Cadd9",
        status="PENDENTE",
    )

    db.add(solicitacao)
    db.commit()

    adicionar_original = db.add

    def adicionar_com_falha(objeto):
        if isinstance(objeto, AcordeNota):
            raise RuntimeError("Falha simulada ao criar associação.")

        adicionar_original(objeto)

    monkeypatch.setattr(db, "add", adicionar_com_falha)

    with pytest.raises(
        RuntimeError,
        match="Falha simulada",
    ):
        aprovar_solicitacao(
            db,
            solicitacao.id,
            criar_dados_aprovacao(),
        )

    solicitacao_atualizada = db.query(SolicitacaoAcorde).filter_by(
        id=solicitacao.id
    ).one()

    assert solicitacao_atualizada.status == "PENDENTE"
    assert solicitacao_atualizada.acorde_id is None

    assert db.query(QualidadeAcorde).count() == 0
    assert db.query(Acorde).count() == 0
    assert db.query(AcordeNota).count() == 0


def test_impedir_aprovacao_de_solicitacao_ja_avaliada(
    db,
    usuario,
    notas,
):
    solicitacao = SolicitacaoAcorde(
        usuario_id=usuario.id,
        nome_cifra="Cadd9",
        status="REJEITADA",
    )

    db.add(solicitacao)
    db.commit()

    with pytest.raises(ValueError, match="já foi avaliada"):
        aprovar_solicitacao(
            db,
            solicitacao.id,
            criar_dados_aprovacao(),
        )

    assert db.query(QualidadeAcorde).count() == 0
    assert db.query(Acorde).count() == 0


@pytest.mark.parametrize(
    "intervalos",
    [
        [1, 4, 7],
        [0, 4, 7, 12],
    ],
)
def test_impedir_aprovacao_com_intervalos_invalidos(
    db,
    usuario,
    notas,
    intervalos,
):
    solicitacao = SolicitacaoAcorde(
        usuario_id=usuario.id,
        nome_cifra="Cadd9",
        status="PENDENTE",
    )

    db.add(solicitacao)
    db.commit()

    dados = SolicitacaoAcordeAprovacao(
        codigo="add9",
        sufixo="add9",
        nome="Acorde com nona adicionada",
        descricao="Acorde maior com nona adicionada.",
        intervalos=intervalos,
    )

    with pytest.raises(ValueError):
        aprovar_solicitacao(db, solicitacao.id, dados)

    db.refresh(solicitacao)

    assert solicitacao.status == "PENDENTE"
    assert db.query(QualidadeAcorde).count() == 0
    assert db.query(Acorde).count() == 0


def test_impedir_aprovacao_de_acorde_ja_existente(
    db,
    usuario,
    notas,
):
    qualidade_existente = QualidadeAcorde(
        codigo="qualidade_existente",
        sufixo="x",
        nome="Qualidade existente",
        descricao="Qualidade utilizada no teste.",
        intervalos=[0, 4, 7],
    )

    db.add(qualidade_existente)
    db.flush()

    acorde_existente = Acorde(
        nome_cifra="Cadd9",
        nome_extenso="Dó Acorde existente",
        nota_fundamental_id=notas[0].id,
        qualidade_id=qualidade_existente.id,
    )

    solicitacao = SolicitacaoAcorde(
        usuario_id=usuario.id,
        nome_cifra="Cadd9",
        status="PENDENTE",
    )

    db.add_all([acorde_existente, solicitacao])
    db.commit()

    with pytest.raises(ValueError):
        aprovar_solicitacao(
            db,
            solicitacao.id,
            criar_dados_aprovacao(),
        )

    db.refresh(solicitacao)

    assert solicitacao.status == "PENDENTE"
    assert db.query(Acorde).count() == 1
    assert db.query(QualidadeAcorde).count() == 1


@pytest.mark.parametrize(
    "codigo_existente,sufixo_existente",
    [
        ("add9", "outro"),
        ("outro", "add9"),
    ],
)
def test_impedir_aprovacao_com_qualidade_duplicada(
    db,
    usuario,
    notas,
    codigo_existente,
    sufixo_existente,
):
    qualidade_existente = QualidadeAcorde(
        codigo=codigo_existente,
        sufixo=sufixo_existente,
        nome="Qualidade já cadastrada",
        descricao="Qualidade utilizada no teste.",
        intervalos=[0, 4, 7],
    )

    solicitacao = SolicitacaoAcorde(
        usuario_id=usuario.id,
        nome_cifra="Cadd9",
        status="PENDENTE",
    )

    db.add_all([qualidade_existente, solicitacao])
    db.commit()

    with pytest.raises(ValueError):
        aprovar_solicitacao(
            db,
            solicitacao.id,
            criar_dados_aprovacao(),
        )

    db.refresh(solicitacao)

    assert solicitacao.status == "PENDENTE"
    assert db.query(QualidadeAcorde).count() == 1
    assert db.query(Acorde).count() == 0