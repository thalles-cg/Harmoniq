from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.model.solicitacao_musica import SolicitacaoMusica
from src.schema.solicitacao_musica import SolicitacaoMusicaCreate
from src.service.solicitacao_musica import (
    aprovar_solicitacao,
    buscar_solicitacao,
    buscar_solicitacao_por_id,
    criar_solicitacao,
    listar_solicitacoes_usuario,
    listar_todas_solicitacoes,
    rejeitar_solicitacao,
)


def criar(
    db: Session,
    usuario_id: int,
    dados: SolicitacaoMusicaCreate,
) -> SolicitacaoMusica:
    try:
        return criar_solicitacao(db, usuario_id, dados)

    except LookupError as erro:
        raise HTTPException(status_code=404, detail=str(erro))

    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))


def listar_minhas(
    db: Session,
    usuario_id: int,
) -> list[SolicitacaoMusica]:
    return listar_solicitacoes_usuario(db, usuario_id)


def listar_todas(
    db: Session,
) -> list[SolicitacaoMusica]:
    return listar_todas_solicitacoes(db)


def buscar_minhas(
    db: Session,
    solicitacao_id: int,
    usuario_id: int,
) -> SolicitacaoMusica:
    solicitacao = buscar_solicitacao(
        db,
        solicitacao_id,
        usuario_id,
    )

    if solicitacao is None:
        raise HTTPException(
            status_code=404,
            detail="Solicitação não encontrada.",
        )

    return solicitacao


def buscar_por_id(
    db: Session,
    solicitacao_id: int,
) -> SolicitacaoMusica:
    solicitacao = buscar_solicitacao_por_id(
        db,
        solicitacao_id,
    )

    if solicitacao is None:
        raise HTTPException(
            status_code=404,
            detail="Solicitação não encontrada.",
        )

    return solicitacao


def aprovar(
    db: Session,
    solicitacao_id: int,
) -> SolicitacaoMusica:
    try:
        return aprovar_solicitacao(db, solicitacao_id)

    except LookupError as erro:
        raise HTTPException(status_code=404, detail=str(erro))

    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))


def rejeitar(
    db: Session,
    solicitacao_id: int,
    motivo: str,
) -> SolicitacaoMusica:
    try:
        return rejeitar_solicitacao(
            db,
            solicitacao_id,
            motivo,
        )

    except LookupError as erro:
        raise HTTPException(status_code=404, detail=str(erro))

    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))
