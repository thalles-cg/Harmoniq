from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload, selectinload

from src.model.acorde import Acorde
from src.model.artista import Artista
from src.model.musica import Musica
from src.model.musica_artista import MusicaArtista
from src.model.musica_acorde import MusicaAcorde
from src.model.nota import Nota
from src.model.solicitacao_acorde import SolicitacaoAcorde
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
            SolicitacaoMusicaAcorde.solicitacao_acorde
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

    # Identifica as solicitações de acorde utilizadas na contribuição.
    solicitacao_acorde_ids = {
        item.solicitacao_acorde_id
        for item in dados.acordes
        if item.solicitacao_acorde_id is not None
    }

    # Busca as solicitações de acorde informadas.
    solicitacoes_acorde = {}

    if solicitacao_acorde_ids:
        resultados = (
            db.query(SolicitacaoAcorde)
            .filter(SolicitacaoAcorde.id.in_(solicitacao_acorde_ids))
            .all()
        )

        solicitacoes_acorde = {
            solicitacao.id: solicitacao
            for solicitacao in resultados
        }

        if len(solicitacoes_acorde) != len(solicitacao_acorde_ids):
            raise ValueError(
                "Uma ou mais solicitações de acorde informadas não existem."
            )

    # Resolve cada ocorrência para o vínculo correto.
    # Solicitações aprovadas passam a utilizar o acorde definitivo.
    vinculos_acordes = []

    for item in dados.acordes:
        if item.acorde_id is not None:
            vinculos_acordes.append((item.acorde_id, None))
            continue

        solicitacao_acorde = solicitacoes_acorde[
            item.solicitacao_acorde_id
        ]

        if solicitacao_acorde.status == "REJEITADA":
            raise ValueError(
                f"A solicitação do acorde "
                f"{solicitacao_acorde.nome_cifra} foi rejeitada. "
                "Solicite novamente a inclusão desse acorde."
            )

        if solicitacao_acorde.status == "APROVADA":
            if solicitacao_acorde.acorde_id is None:
                raise ValueError(
                    "A solicitação aprovada não possui um acorde "
                    "vinculado ao catálogo."
                )

            vinculos_acordes.append(
                (solicitacao_acorde.acorde_id, None)
            )
            continue

        if solicitacao_acorde.status == "PENDENTE":
            vinculos_acordes.append(
                (None, solicitacao_acorde.id)
            )
            continue

        raise ValueError(
            "A solicitação de acorde possui um status inválido."
        )

    # Valida os acordes definitivos utilizados.
    acorde_ids = {
        acorde_id
        for acorde_id, _ in vinculos_acordes
        if acorde_id is not None
    }

    if acorde_ids:
        acordes_existentes = (
            db.query(Acorde.id)
            .filter(Acorde.id.in_(acorde_ids))
            .all()
        )

        if len(acordes_existentes) != len(acorde_ids):
            raise ValueError("Um ou mais acordes informados não existem.")

    # Valida as notas de baixo.
    nota_baixo_ids = {
        item.nota_baixo_id
        for item in dados.acordes
        if item.nota_baixo_id is not None
    }

    if nota_baixo_ids:
        notas_existentes = (
            db.query(Nota.id)
            .filter(Nota.id.in_(nota_baixo_ids))
            .all()
        )

        if len(notas_existentes) != len(nota_baixo_ids):
            raise ValueError(
                "Uma ou mais notas de baixo informadas não existem."
            )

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

        for posicao, (item, vinculo) in enumerate(
            zip(dados.acordes, vinculos_acordes)
        ):
            acorde_id, solicitacao_acorde_id = vinculo

            db.add(
                SolicitacaoMusicaAcorde(
                    solicitacao_musica_id=solicitacao.id,
                    posicao=posicao,
                    acorde_id=acorde_id,
                    solicitacao_acorde_id=solicitacao_acorde_id,
                    nota_baixo_id=item.nota_baixo_id,
                )
            )

        solicitacao_id = solicitacao.id

        db.commit()

        return buscar_solicitacao_por_id(db, solicitacao_id)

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
            raise LookupError("Solicitação de música não encontrada.")

        if solicitacao.status != "PENDENTE":
            raise ValueError(
                "Apenas solicitações pendentes podem ser aprovadas."
            )

        if not solicitacao.acordes:
            raise ValueError(
                "A solicitação não possui acordes associados."
            )

        # Resolve os acordes vinculados diretamente ou por solicitações.
        acordes_resolvidos = []

        for ocorrencia in solicitacao.acordes:
            if ocorrencia.acorde_id is not None:
                acorde_id = ocorrencia.acorde_id

            elif ocorrencia.solicitacao_acorde is not None:
                solicitacao_acorde = ocorrencia.solicitacao_acorde

                if solicitacao_acorde.status == "REJEITADA":
                    raise ValueError(
                        f"A solicitação do acorde "
                        f"{solicitacao_acorde.nome_cifra} foi rejeitada."
                    )

                if (
                    solicitacao_acorde.status != "APROVADA"
                    or solicitacao_acorde.acorde_id is None
                ):
                    raise ValueError(
                        f"O acorde {solicitacao_acorde.nome_cifra} "
                        "ainda não foi aprovado e cadastrado."
                    )

                acorde_id = solicitacao_acorde.acorde_id

            else:
                raise ValueError(
                    "Uma ocorrência não possui vínculo com um acorde."
                )

            acordes_resolvidos.append(
                (ocorrencia, acorde_id)
            )

        acorde_ids = {
            acorde_id
            for _, acorde_id in acordes_resolvidos
        }

        acordes_catalogo = (
            db.query(Acorde)
            .filter(Acorde.id.in_(acorde_ids))
            .all()
        )

        acordes_por_id = {
            acorde.id: acorde
            for acorde in acordes_catalogo
        }

        if len(acordes_por_id) != len(acorde_ids):
            raise ValueError(
                "Um ou mais acordes vinculados não existem no catálogo."
            )

        # Gera a progressão relativa a partir dos acordes canônicos.
        nomes_acordes = [
            acordes_por_id[acorde_id].nome_cifra
            for _, acorde_id in acordes_resolvidos
        ]

        progressao = gerar_progressao_relativa(
            db,
            nomes_acordes,
            solicitacao.tom,
        )

        # Busca ou cria o artista.
        artista = (
            db.query(Artista)
            .filter(
                func.lower(Artista.nome)
                == solicitacao.artista_nome.strip().lower()
            )
            .first()
        )

        if artista is None:
            artista = Artista(
                nome=solicitacao.artista_nome.strip()
            )
            db.add(artista)
            db.flush()

        # Cria a música.
        musica = Musica(
            titulo=solicitacao.titulo,
            letra=solicitacao.letra,
            tom=solicitacao.tom,
            progressao_relativa=progressao,
        )

        db.add(musica)
        db.flush()

        db.add(
            MusicaArtista(
                musica_id=musica.id,
                artista_id=artista.id,
            )
        )

        # Transfere as ocorrências para a música aprovada.
        for ocorrencia, acorde_id in acordes_resolvidos:
            db.add(
                MusicaAcorde(
                    musica_id=musica.id,
                    acorde_id=acorde_id,
                    posicao=ocorrencia.posicao,
                    nota_baixo_id=ocorrencia.nota_baixo_id,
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
            raise LookupError("Solicitação de música não encontrada.")

        if solicitacao.status != "PENDENTE":
            raise ValueError(
                "Apenas solicitações pendentes podem ser rejeitadas."
            )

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