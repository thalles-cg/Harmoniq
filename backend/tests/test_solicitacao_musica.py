import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.database import Base
from src.model import (
    Acorde,
    Artista,
    Musica,
    MusicaAcorde,
    MusicaArtista,
    Nota,
    QualidadeAcorde,
    SolicitacaoAcorde,
    SolicitacaoMusica,
    SolicitacaoMusicaAcorde,
    Usuario,
)
from src.model.album import Album
from src.schema.solicitacao_musica import (
    SolicitacaoMusicaAcordeCreate,
    SolicitacaoMusicaCreate,
)
from src.service.solicitacao_musica import (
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
        SolicitacaoAcorde.__table__,
        SolicitacaoMusica.__table__,
        SolicitacaoMusicaAcorde.__table__,
        Album.__table__,
        Musica.__table__,
        Artista.__table__,
        MusicaArtista.__table__,
        MusicaAcorde.__table__,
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


@pytest.fixture
def acordes(db, notas):
    qualidade = QualidadeAcorde(
        codigo="maj",
        sufixo="",
        nome="Acorde maior",
        descricao="Tríade maior.",
        intervalos=[0, 4, 7],
    )

    db.add(qualidade)
    db.flush()

    acorde_c = Acorde(
        nome_cifra="C",
        nome_extenso="Dó maior",
        nota_fundamental_id=notas[0].id,
        qualidade_id=qualidade.id,
    )

    acorde_g = Acorde(
        nome_cifra="G",
        nome_extenso="Sol maior",
        nota_fundamental_id=notas[7].id,
        qualidade_id=qualidade.id,
    )

    db.add_all([acorde_c, acorde_g])
    db.commit()

    return acorde_c, acorde_g


def criar_dados_solicitacao(acordes, tom="C"):
    return SolicitacaoMusicaCreate(
        titulo="Música de Teste",
        artista_nome="Artista Teste",
        letra="Letra da música de teste.",
        tom=tom,
        acordes=acordes,
    )


def criar_solicitacao_acorde(db, usuario, nome_cifra="F"):
    solicitacao = SolicitacaoAcorde(
        usuario_id=usuario.id,
        nome_cifra=nome_cifra,
        status="PENDENTE",
    )

    db.add(solicitacao)
    db.commit()
    db.refresh(solicitacao)

    return solicitacao


# --------------------------------------------------
# Criação de solicitações
# --------------------------------------------------

def test_criar_solicitacao_com_acordes_cadastrados(
    db,
    usuario,
    acordes,
):
    acorde_c, acorde_g = acordes

    dados = criar_dados_solicitacao([
        SolicitacaoMusicaAcordeCreate(acorde_id=acorde_c.id),
        SolicitacaoMusicaAcordeCreate(acorde_id=acorde_g.id),
    ])

    resultado = criar_solicitacao(db, usuario.id, dados)

    assert resultado.id is not None
    assert resultado.titulo == "Música de Teste"
    assert resultado.status == "PENDENTE"
    assert resultado.usuario_id == usuario.id
    assert len(resultado.acordes) == 2

    assert resultado.acordes[0].acorde_id == acorde_c.id
    assert resultado.acordes[0].posicao == 0

    assert resultado.acordes[1].acorde_id == acorde_g.id
    assert resultado.acordes[1].posicao == 1


def test_criar_solicitacao_com_acorde_pendente(
    db,
    usuario,
    acordes,
):
    acorde_c, _ = acordes

    solicitacao_acorde = criar_solicitacao_acorde(
        db,
        usuario,
        "F",
    )

    dados = criar_dados_solicitacao([
        SolicitacaoMusicaAcordeCreate(acorde_id=acorde_c.id),
        SolicitacaoMusicaAcordeCreate(
            solicitacao_acorde_id=solicitacao_acorde.id,
        ),
    ])

    resultado = criar_solicitacao(db, usuario.id, dados)

    assert len(resultado.acordes) == 2

    assert resultado.acordes[0].acorde_id == acorde_c.id
    assert resultado.acordes[0].solicitacao_acorde_id is None

    assert resultado.acordes[1].acorde_id is None
    assert (
        resultado.acordes[1].solicitacao_acorde_id
        == solicitacao_acorde.id
    )


def test_criar_solicitacao_com_acorde_ja_aprovado(
    db,
    usuario,
    acordes,
):
    _, acorde_g = acordes

    solicitacao_acorde = criar_solicitacao_acorde(
        db,
        usuario,
        "G",
    )

    solicitacao_acorde.status = "APROVADA"
    solicitacao_acorde.acorde_id = acorde_g.id
    db.commit()

    dados = criar_dados_solicitacao([
        SolicitacaoMusicaAcordeCreate(
            solicitacao_acorde_id=solicitacao_acorde.id,
        ),
    ])

    resultado = criar_solicitacao(db, usuario.id, dados)

    assert resultado.acordes[0].acorde_id == acorde_g.id
    assert resultado.acordes[0].solicitacao_acorde_id is None


def test_impedir_criacao_com_solicitacao_de_acorde_rejeitada(
    db,
    usuario,
):
    solicitacao_acorde = criar_solicitacao_acorde(
        db,
        usuario,
        "F",
    )

    solicitacao_acorde.status = "REJEITADA"
    db.commit()

    dados = criar_dados_solicitacao([
        SolicitacaoMusicaAcordeCreate(
            solicitacao_acorde_id=solicitacao_acorde.id,
        ),
    ])

    with pytest.raises(ValueError, match="rejeitada"):
        criar_solicitacao(db, usuario.id, dados)

    assert db.query(SolicitacaoMusica).count() == 0


def test_impedir_criacao_com_acorde_inexistente(
    db,
    usuario,
):
    dados = criar_dados_solicitacao([
        SolicitacaoMusicaAcordeCreate(acorde_id=999),
    ])

    with pytest.raises(ValueError, match="não existem"):
        criar_solicitacao(db, usuario.id, dados)

    assert db.query(SolicitacaoMusica).count() == 0


def test_impedir_criacao_com_nota_de_baixo_inexistente(
    db,
    usuario,
    acordes,
):
    acorde_c, _ = acordes

    dados = criar_dados_solicitacao([
        SolicitacaoMusicaAcordeCreate(
            acorde_id=acorde_c.id,
            nota_baixo_id=999,
        ),
    ])

    with pytest.raises(ValueError, match="notas de baixo"):
        criar_solicitacao(db, usuario.id, dados)

    assert db.query(SolicitacaoMusica).count() == 0


# --------------------------------------------------
# Aprovação de solicitações
# --------------------------------------------------

def test_impedir_aprovacao_com_acorde_ainda_pendente(
    db,
    usuario,
    acordes,
):
    acorde_c, _ = acordes

    solicitacao_acorde = criar_solicitacao_acorde(
        db,
        usuario,
        "F",
    )

    dados = criar_dados_solicitacao([
        SolicitacaoMusicaAcordeCreate(acorde_id=acorde_c.id),
        SolicitacaoMusicaAcordeCreate(
            solicitacao_acorde_id=solicitacao_acorde.id,
        ),
    ])

    solicitacao = criar_solicitacao(db, usuario.id, dados)

    with pytest.raises(ValueError, match="ainda não foi aprovado"):
        aprovar_solicitacao(db, solicitacao.id)

    assert db.query(Musica).count() == 0

    db.refresh(solicitacao)
    assert solicitacao.status == "PENDENTE"


def test_aprovar_solicitacao_transfere_acordes_para_catalogo(
    db,
    usuario,
    notas,
    acordes,
    monkeypatch,
):
    acorde_c, acorde_g = acordes

    dados = criar_dados_solicitacao([
        SolicitacaoMusicaAcordeCreate(
            acorde_id=acorde_c.id,
            nota_baixo_id=notas[0].id,
        ),
        SolicitacaoMusicaAcordeCreate(
            acorde_id=acorde_g.id,
            nota_baixo_id=notas[7].id,
        ),
    ])

    solicitacao = criar_solicitacao(db, usuario.id, dados)

    progressao_recebida = {}

    def gerar_progressao_fake(db, nomes_acordes, tom):
        progressao_recebida["acordes"] = nomes_acordes
        progressao_recebida["tom"] = tom
        return "I V"

    monkeypatch.setattr(
        "src.service.solicitacao_musica.gerar_progressao_relativa",
        gerar_progressao_fake,
    )

    resultado = aprovar_solicitacao(db, solicitacao.id)

    musica = db.query(Musica).one()
    associacoes = (
        db.query(MusicaAcorde)
        .filter_by(musica_id=musica.id)
        .order_by(MusicaAcorde.posicao)
        .all()
    )

    assert resultado.status == "APROVADA"
    assert resultado.data_avaliacao is not None

    assert musica.titulo == "Música de Teste"
    assert musica.letra == "Letra da música de teste."
    assert musica.tom == "C"
    assert musica.progressao_relativa == "I V"

    assert progressao_recebida["acordes"] == ["C", "G"]
    assert progressao_recebida["tom"] == "C"

    assert len(associacoes) == 2

    assert associacoes[0].posicao == 0
    assert associacoes[0].acorde_id == acorde_c.id
    assert associacoes[0].nota_baixo_id == notas[0].id

    assert associacoes[1].posicao == 1
    assert associacoes[1].acorde_id == acorde_g.id
    assert associacoes[1].nota_baixo_id == notas[7].id

    assert db.query(MusicaArtista).count() == 1
    assert db.query(Artista).count() == 1

    assert db.query(SolicitacaoMusicaAcorde).count() == 2


def test_reverter_aprovacao_quando_falhar_criacao_dos_acordes(
    db,
    usuario,
    acordes,
    monkeypatch,
):
    acorde_c, _ = acordes

    dados = criar_dados_solicitacao([
        SolicitacaoMusicaAcordeCreate(acorde_id=acorde_c.id),
    ])

    solicitacao = criar_solicitacao(db, usuario.id, dados)

    monkeypatch.setattr(
        "src.service.solicitacao_musica.gerar_progressao_relativa",
        lambda db, acordes, tom: "I",
    )

    adicionar_original = db.add

    def adicionar_com_falha(objeto):
        if isinstance(objeto, MusicaAcorde):
            raise RuntimeError("Falha simulada ao criar acorde da música.")

        adicionar_original(objeto)

    monkeypatch.setattr(db, "add", adicionar_com_falha)

    with pytest.raises(
        RuntimeError,
        match="Falha simulada",
    ):
        aprovar_solicitacao(db, solicitacao.id)

    solicitacao_atualizada = db.query(SolicitacaoMusica).filter_by(
        id=solicitacao.id
    ).one()

    assert solicitacao_atualizada.status == "PENDENTE"

    assert db.query(Artista).count() == 0
    assert db.query(Musica).count() == 0
    assert db.query(MusicaArtista).count() == 0
    assert db.query(MusicaAcorde).count() == 0

    # A ocorrência original da solicitação deve ser preservada.
    assert db.query(SolicitacaoMusicaAcorde).count() == 1


def test_reutilizar_artista_existente_na_aprovacao(
    db,
    usuario,
    acordes,
    monkeypatch,
):
    acorde_c, _ = acordes

    artista = Artista(nome="artista teste")
    db.add(artista)
    db.commit()

    dados = criar_dados_solicitacao([
        SolicitacaoMusicaAcordeCreate(acorde_id=acorde_c.id),
    ])

    solicitacao = criar_solicitacao(db, usuario.id, dados)

    monkeypatch.setattr(
        "src.service.solicitacao_musica.gerar_progressao_relativa",
        lambda db, acordes, tom: None,
    )

    aprovar_solicitacao(db, solicitacao.id)

    assert db.query(Artista).count() == 1
    assert db.query(MusicaArtista).one().artista_id == artista.id


# --------------------------------------------------
# Rejeição de solicitações
# --------------------------------------------------

def test_rejeitar_solicitacao_com_motivo_valido(
    db,
    usuario,
    acordes,
):
    acorde_c, _ = acordes

    dados = criar_dados_solicitacao([
        SolicitacaoMusicaAcordeCreate(acorde_id=acorde_c.id),
    ])

    solicitacao = criar_solicitacao(db, usuario.id, dados)

    resultado = rejeitar_solicitacao(
        db,
        solicitacao.id,
        "Informações da música inconsistentes.",
    )

    assert resultado.status == "REJEITADA"
    assert (
        resultado.motivo_rejeicao
        == "Informações da música inconsistentes."
    )
    assert resultado.data_avaliacao is not None


def test_impedir_rejeicao_sem_motivo(
    db,
    usuario,
    acordes,
):
    acorde_c, _ = acordes

    dados = criar_dados_solicitacao([
        SolicitacaoMusicaAcordeCreate(acorde_id=acorde_c.id),
    ])

    solicitacao = criar_solicitacao(db, usuario.id, dados)

    with pytest.raises(ValueError, match="motivo"):
        rejeitar_solicitacao(db, solicitacao.id, "   ")

    db.refresh(solicitacao)

    assert solicitacao.status == "PENDENTE"


def test_impedir_reavaliacao_de_solicitacao_rejeitada(
    db,
    usuario,
    acordes,
):
    acorde_c, _ = acordes

    dados = criar_dados_solicitacao([
        SolicitacaoMusicaAcordeCreate(acorde_id=acorde_c.id),
    ])

    solicitacao = criar_solicitacao(db, usuario.id, dados)

    rejeitar_solicitacao(
        db,
        solicitacao.id,
        "Dados incorretos.",
    )

    with pytest.raises(ValueError):
        rejeitar_solicitacao(
            db,
            solicitacao.id,
            "Outro motivo.",
        )

    db.refresh(solicitacao)

    assert solicitacao.status == "REJEITADA"
    assert solicitacao.motivo_rejeicao == "Dados incorretos."