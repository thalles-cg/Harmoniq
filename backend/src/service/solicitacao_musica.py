from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload, selectinload

from src.model.acorde import Acorde
from src.model.artista import Artista
from src.model.musica import Musica
from src.model.musica_artista import MusicaArtista
from src.model.musica_acorde import MusicaAcorde
from src.model.nota import Nota
from src.model.solicitacao_musica import SolicitacaoMusica
from src.model.solicitacao_musica_acorde import SolicitacaoMusicaAcorde
from src.model.usuario import Usuario
from src.schema.solicitacao_musica import SolicitacaoMusicaCreate
from src.service.progressao_graus import gerar_progressao_relativa


def _opcoes_solicitacao():
    return (
        joinedload(SolicitacaoMusica.usuario),
        selectinload(SolicitacaoMusica.acordes).joinedload(
            SolicitacaoMusicaAcorde.acorde
        ),
        selectinload(SolicitacaoMusica.acordes).joinedload(
            SolicitacaoMusicaAcorde.nota_baixo
        ),
    )


def criar_solicitacao(
    db: Session,
    usuario_id: int,
    dados: SolicitacaoMusicaCreate,
) -> SolicitacaoMusica:
    usuario = db.query(Usuario).filter(Usuario.id == usuario_id).first()

    if usuario is None:
        raise LookupError("Usuário não encontrado.")

    if not dados.acordes:
        raise ValueError("Informe pelo menos um acorde.")

    acorde_ids = {
        item.acorde_id
        for item in dados.acordes
    }

    nota_baixo_ids = {
        item.nota_baixo_id
        for item in dados.acordes
        if item.nota_baixo_id is not None
    }

    acordes_existentes = (
        db.query(Acorde.id)
        .filter(Acorde.id.in_(acorde_ids))
        .all()
    )

    if len(acordes_existentes) != len(acorde_ids):
        raise ValueError("Um ou mais acordes informados não existem.")

    if nota_baixo_ids:
        notas_existentes = (
            db.query(Nota.id)
            .filter(Nota.id.in_(nota_baixo_ids))
            .all()
        )

        if len(notas_existentes) != len(nota_baixo_ids):
            raise ValueError("Uma ou mais notas de baixo informadas não existem.")

    try:
        solicitacao = SolicitacaoMusica(
            usuario_id=usuario_id,
            titulo=dados.titulo,
            artista_nome=dados.artista_nome,
            letra=dados.letra,
            tom=dados.tom,
            status="PENDENTE",
        )

        db.add(solicitacao)
        db.flush()

        for posicao, item in enumerate(dados.acordes):
            db.add(
                SolicitacaoMusicaAcorde(
                    solicitacao_musica_id=solicitacao.id,
                    posicao=posicao,
                    acorde_id=item.acorde_id,
                    nota_baixo_id=item.nota_baixo_id,
                )
            )

        db.commit()

        return buscar_solicitacao_por_id(db, solicitacao.id)

    except Exception:
        db.rollback()
        raise


def listar_solicitacoes_usuario(
    db: Session,
    usuario_id: int,
) -> list[SolicitacaoMusica]:
    return (
        db.query(SolicitacaoMusica)
        .options(*_opcoes_solicitacao())
        .filter(SolicitacaoMusica.usuario_id == usuario_id)
        .order_by(SolicitacaoMusica.data_envio.desc())
        .all()
    )


def listar_todas_solicitacoes(
    db: Session,
) -> list[SolicitacaoMusica]:
    return (
        db.query(SolicitacaoMusica)
        .options(*_opcoes_solicitacao())
        .order_by(SolicitacaoMusica.data_envio.desc())
        .all()
    )


def buscar_solicitacao(
    db: Session,
    solicitacao_id: int,
    usuario_id: int,
) -> SolicitacaoMusica | None:
    return (
        db.query(SolicitacaoMusica)
        .options(*_opcoes_solicitacao())
        .filter(
            SolicitacaoMusica.id == solicitacao_id,
            SolicitacaoMusica.usuario_id == usuario_id,
        )
        .first()
    )


def buscar_solicitacao_por_id(
    db: Session,
    solicitacao_id: int,
) -> SolicitacaoMusica | None:
    return (
        db.query(SolicitacaoMusica)
        .options(*_opcoes_solicitacao())
        .filter(SolicitacaoMusica.id == solicitacao_id)
        .first()
    )


def aprovar_solicitacao(
    db: Session,
    solicitacao_id: int,
) -> SolicitacaoMusica:
    try:
        solicitacao = (
            db.query(SolicitacaoMusica)
            .options(*_opcoes_solicitacao())
            .filter(SolicitacaoMusica.id == solicitacao_id)
            .with_for_update(of=SolicitacaoMusica)
            .first()
        )

        if solicitacao is None:
            raise LookupError("Solicitação não encontrada.")

        if solicitacao.status != "PENDENTE":
            raise ValueError("Somente solicitações pendentes podem ser aprovadas.")

        if not solicitacao.acordes:
            raise ValueError("A solicitação não possui acordes.")

        nomes_acordes = [
            item.acorde.nome_cifra
            for item in solicitacao.acordes
        ]

        nome_artista = solicitacao.artista_nome.strip()

        artista = (
            db.query(Artista)
            .filter(func.lower(Artista.nome) == nome_artista.lower())
            .first()
        )

        if artista is None:
            artista = Artista(nome=nome_artista)
            db.add(artista)
            db.flush()

        progressao_relativa = gerar_progressao_relativa(
            db,
            nomes_acordes,
            solicitacao.tom,
        )

        musica = Musica(
            titulo=solicitacao.titulo,
            letra=solicitacao.letra,
            tom=solicitacao.tom,
            progressao_relativa=progressao_relativa,
        )

        db.add(musica)
        db.flush()

        db.add(
            MusicaArtista(
                musica_id=musica.id,
                artista_id=artista.id,
            )
        )

        for item in solicitacao.acordes:
            db.add(
                MusicaAcorde(
                    musica_id=musica.id,
                    posicao=item.posicao,
                    acorde_id=item.acorde_id,
                    nota_baixo_id=item.nota_baixo_id,
                )
            )

        solicitacao.status = "APROVADA"
        solicitacao.motivo_rejeicao = None
        solicitacao.data_avaliacao = func.now()

        db.commit()

        return buscar_solicitacao_por_id(db, solicitacao_id)

    except Exception:
        db.rollback()
        raise


def rejeitar_solicitacao(
    db: Session,
    solicitacao_id: int,
    motivo: str,
) -> SolicitacaoMusica:
    try:
        solicitacao = (
            db.query(SolicitacaoMusica)
            .filter(SolicitacaoMusica.id == solicitacao_id)
            .with_for_update()
            .first()
        )

        if solicitacao is None:
            raise LookupError("Solicitação não encontrada.")

        if solicitacao.status != "PENDENTE":
            raise ValueError("Somente solicitações pendentes podem ser rejeitadas.")

        motivo = motivo.strip()

        if not motivo:
            raise ValueError("Informe o motivo da rejeição.")

        solicitacao.status = "REJEITADA"
        solicitacao.motivo_rejeicao = motivo
        solicitacao.data_avaliacao = func.now()

        db.commit()

        return buscar_solicitacao_por_id(db, solicitacao_id)

    except Exception:
        db.rollback()
        raise