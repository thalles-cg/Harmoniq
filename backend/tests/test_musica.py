import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.database import Base
from src.model import (
    Acorde,
    Album,
    Artista,
    Favorito,
    Genero,
    Musica,
    MusicaAcorde,
    MusicaArtista,
    MusicaGenero,
    MusicaInterrupcao,
    Nota,
    QualidadeAcorde,
    Usuario,
)
from src.schema.musica import MusicaCreate, MusicaUpdate
from src.service.musica import (
    atualizar_musica,
    buscar_musica,
    criar_musica,
    excluir_musica,
    listar_musicas,
)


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
def album(db):
    registro = Album(titulo="Álbum Teste")

    db.add(registro)
    db.commit()
    db.refresh(registro)

    return registro


@pytest.fixture
def musica(db):
    registro = Musica(
        titulo="Música de Teste",
        letra="Letra de teste",
        progressao_relativa="I V VI IV",
    )

    db.add(registro)
    db.commit()
    db.refresh(registro)

    return registro


# --------------------------------------------------
# Criação de músicas
# --------------------------------------------------


def test_criar_musica_sem_album(db):
    dados = MusicaCreate(
        titulo="Música de Teste",
        letra="Letra de teste",
        progressao_relativa="I V VI IV",
    )

    resultado = criar_musica(db, dados)

    assert resultado.id is not None
    assert resultado.titulo == "Música de Teste"
    assert resultado.letra == "Letra de teste"
    assert resultado.progressao_relativa == "I V VI IV"
    assert resultado.album_id is None


def test_criar_musica_com_album(db, album):
    dados = MusicaCreate(
        titulo="Música de Teste",
        letra="Letra de teste",
        album_id=album.id,
        progressao_relativa="I V VI IV",
    )

    resultado = criar_musica(db, dados)

    assert resultado.id is not None
    assert resultado.album_id == album.id
    assert resultado.album.titulo == "Álbum Teste"


def test_impedir_criacao_com_album_inexistente(db):
    dados = MusicaCreate(
        titulo="Música de Teste",
        album_id=999,
    )

    resultado = criar_musica(db, dados)

    assert resultado is None
    assert db.query(Musica).count() == 0


# --------------------------------------------------
# Listagem de músicas
# --------------------------------------------------


def test_listar_musicas_retorna_todas(db):
    primeira = Musica(titulo="Primeira Música")
    segunda = Musica(titulo="Segunda Música")

    db.add_all([primeira, segunda])
    db.commit()

    resultado = listar_musicas(db)

    assert len(resultado) == 2
    assert {musica.titulo for musica in resultado} == {
        "Primeira Música",
        "Segunda Música",
    }


def test_listar_musicas_sem_registros_retorna_lista_vazia(db):
    resultado = listar_musicas(db)

    assert resultado == []


# --------------------------------------------------
# Busca de músicas
# --------------------------------------------------


def test_buscar_musica_existente(db, musica):
    resultado = buscar_musica(db, musica.id)

    assert resultado is not None
    assert resultado.id == musica.id
    assert resultado.titulo == musica.titulo


def test_buscar_musica_inexistente_retorna_none(db):
    resultado = buscar_musica(db, 999)

    assert resultado is None


# --------------------------------------------------
# Atualização de músicas
# --------------------------------------------------


def test_atualizar_todos_os_campos_da_musica(db, musica, album):
    dados = MusicaUpdate(
        titulo="Título Atualizado",
        letra="Nova letra",
        album_id=album.id,
        progressao_relativa="I IV V",
    )

    resultado = atualizar_musica(db, musica.id, dados)

    assert resultado is not None
    assert resultado.titulo == "Título Atualizado"
    assert resultado.letra == "Nova letra"
    assert resultado.album_id == album.id
    assert resultado.progressao_relativa == "I IV V"


def test_atualizar_apenas_titulo_preserva_demais_campos(db, musica):
    dados = MusicaUpdate(
        titulo="Novo Título",
    )

    resultado = atualizar_musica(db, musica.id, dados)

    assert resultado.titulo == "Novo Título"
    assert resultado.letra == "Letra de teste"
    assert resultado.progressao_relativa == "I V VI IV"
    assert resultado.album_id is None


def test_impedir_atualizacao_com_album_inexistente(db, musica):
    dados = MusicaUpdate(
        titulo="Título que não deve ser aplicado",
        album_id=999,
    )

    resultado = atualizar_musica(db, musica.id, dados)

    assert resultado is None

    musica_atualizada = buscar_musica(db, musica.id)

    assert musica_atualizada.titulo == "Música de Teste"
    assert musica_atualizada.album_id is None


def test_atualizar_musica_inexistente_retorna_none(db):
    dados = MusicaUpdate(
        titulo="Novo Título",
    )

    resultado = atualizar_musica(db, 999, dados)

    assert resultado is None
    assert db.query(Musica).count() == 0


# --------------------------------------------------
# Exclusão de músicas
# --------------------------------------------------


def test_excluir_musica_remove_relacionamentos_sem_excluir_registros_compartilhados(
    db,
):
    nota = Nota(nome="C", pitch_class=0)

    qualidade = QualidadeAcorde(
        codigo="maj",
        sufixo="",
        nome="Acorde maior",
        descricao="Tríade maior.",
        intervalos=[0, 4, 7],
    )

    usuario = Usuario(
        nome="Usuário de Teste",
        email="teste@harmoniq.com",
        senha_hash="hash_teste",
        papel="USUARIO",
    )

    artista = Artista(nome="Artista Teste")
    genero = Genero(nome="Rock")
    album = Album(titulo="Álbum Teste")

    db.add_all([
        nota,
        qualidade,
        usuario,
        artista,
        genero,
        album,
    ])
    db.flush()

    acorde = Acorde(
        nome_cifra="C",
        nome_extenso="Dó maior",
        nota_fundamental_id=nota.id,
        qualidade_id=qualidade.id,
    )

    db.add(acorde)
    db.flush()

    musica = Musica(
        titulo="Música de Teste",
        letra="Letra de teste",
        album_id=album.id,
        progressao_relativa="I",
    )

    db.add(musica)
    db.flush()

    db.add_all([
        MusicaArtista(
            musica_id=musica.id,
            artista_id=artista.id,
        ),
        MusicaGenero(
            musica_id=musica.id,
            genero_id=genero.id,
        ),
        MusicaAcorde(
            musica_id=musica.id,
            posicao=0,
            acorde_id=acorde.id,
        ),
        MusicaInterrupcao(
            musica_id=musica.id,
            posicao=1,
        ),
        Favorito(
            musica_id=musica.id,
            usuario_id=usuario.id,
        ),
    ])

    db.commit()

    musica_id = musica.id

    resultado = excluir_musica(db, musica_id)

    assert resultado is True

    # A música e seus relacionamentos devem ser excluídos.
    assert db.query(Musica).filter_by(id=musica_id).count() == 0
    assert db.query(MusicaArtista).count() == 0
    assert db.query(MusicaGenero).count() == 0
    assert db.query(MusicaAcorde).count() == 0
    assert db.query(MusicaInterrupcao).count() == 0
    assert db.query(Favorito).count() == 0

    # Os registros compartilhados devem permanecer.
    assert db.query(Album).filter_by(id=album.id).count() == 1
    assert db.query(Artista).filter_by(id=artista.id).count() == 1
    assert db.query(Genero).filter_by(id=genero.id).count() == 1
    assert db.query(Acorde).filter_by(id=acorde.id).count() == 1
    assert db.query(Nota).filter_by(id=nota.id).count() == 1
    assert db.query(QualidadeAcorde).filter_by(id=qualidade.id).count() == 1
    assert db.query(Usuario).filter_by(id=usuario.id).count() == 1


def test_excluir_musica_inexistente_retorna_false(db):
    resultado = excluir_musica(db, 999)

    assert resultado is False
    assert db.query(Musica).count() == 0
