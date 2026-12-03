from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.model.solicitacao_acorde import SolicitacaoAcorde
from src.schema.solicitacao_acorde import (
    SolicitacaoAcordeCreate,
    SolicitacaoAcordeAprovacao,
    SolicitacaoAcordeRejeicao,
)
from src.service.solicitacao_acorde import (
    aprovar_solicitacao,
    buscar_solicitacao,
    criar_solicitacao,
    listar_solicitacoes_usuario,
    listar_todas_solicitacoes,
    rejeitar_solicitacao,
)


def criar(
    db: Session,
    usuario_id: int,
    dados: SolicitacaoAcordeCreate,
) -> SolicitacaoAcorde:
    try:
        return criar_solicitacao(db, usuario_id, dados)
    except LookupError as erro:
        raise HTTPException(status_code=404, detail=str(erro))
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))


def listar_minhas(
    db: Session,
    usuario_id: int,
) -> list[SolicitacaoAcorde]:
    return listar_solicitacoes_usuario(db, usuario_id)


def listar_todas(
    db: Session,
) -> list[SolicitacaoAcorde]:
    return listar_todas_solicitacoes(db)


def buscar_minhas(
    db: Session,
    solicitacao_id: int,
    usuario_id: int,
) -> SolicitacaoAcorde:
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
) -> SolicitacaoAcorde:
    solicitacao = (
        db.query(SolicitacaoAcorde)
        .filter(SolicitacaoAcorde.id == solicitacao_id)
        .first()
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
    dados: SolicitacaoAcordeAprovacao,
) -> SolicitacaoAcorde:
    try:
        return aprovar_solicitacao(
            db,
            solicitacao_id,
            dados,
        )
    except LookupError as erro:
        raise HTTPException(status_code=404, detail=str(erro))
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))


def rejeitar(
    db: Session,
    solicitacao_id: int,
    dados: SolicitacaoAcordeRejeicao,
) -> SolicitacaoAcorde:
    try:
        return rejeitar_solicitacao(
            db,
            solicitacao_id,
            dados.motivo,
        )
    except LookupError as erro:
        raise HTTPException(status_code=404, detail=str(erro))
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))
