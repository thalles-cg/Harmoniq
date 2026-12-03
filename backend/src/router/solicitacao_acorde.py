from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from src.controller import solicitacao_acorde as controller
from src.database.dependencies import (
    get_db,
    obter_usuario_id,
    obter_admin,
)
from src.schema.solicitacao_acorde import (
    SolicitacaoAcordeCreate,
    SolicitacaoAcordeResponse,
    SolicitacaoAcordeAprovacao,
    SolicitacaoAcordeRejeicao,
)


router = APIRouter(
    prefix="/solicitacoes-acordes",
    tags=["Solicitações de Acordes"],
)


@router.post(
    "/",
    response_model=SolicitacaoAcordeResponse,
    status_code=status.HTTP_201_CREATED,
)
def criar_solicitacao(
    dados: SolicitacaoAcordeCreate,
    db: Session = Depends(get_db),
    usuario_id: int = Depends(obter_usuario_id),
):
    return controller.criar(db, usuario_id, dados)


@router.get(
    "/minhas",
    response_model=list[SolicitacaoAcordeResponse],
)
def listar_minhas_solicitacoes(
    db: Session = Depends(get_db),
    usuario_id: int = Depends(obter_usuario_id),
):
    return controller.listar_minhas(db, usuario_id)


@router.get(
    "/admin",
    response_model=list[SolicitacaoAcordeResponse],
)
def listar_todas_solicitacoes(
    db: Session = Depends(get_db),
    admin=Depends(obter_admin),
):
    return controller.listar_todas(db)


@router.post(
    "/{solicitacao_id}/aprovar",
    response_model=SolicitacaoAcordeResponse,
)
def aprovar_solicitacao(
    solicitacao_id: int,
    dados: SolicitacaoAcordeAprovacao,
    db: Session = Depends(get_db),
    admin=Depends(obter_admin),
):
    return controller.aprovar(
        db,
        solicitacao_id,
        dados,
    )


@router.post(
    "/{solicitacao_id}/rejeitar",
    response_model=SolicitacaoAcordeResponse,
)
def rejeitar_solicitacao(
    solicitacao_id: int,
    dados: SolicitacaoAcordeRejeicao,
    db: Session = Depends(get_db),
    admin=Depends(obter_admin),
):
    return controller.rejeitar(
        db,
        solicitacao_id,
        dados,
    )


@router.get(
    "/{solicitacao_id}",
    response_model=SolicitacaoAcordeResponse,
)
def buscar_solicitacao(
    solicitacao_id: int,
    db: Session = Depends(get_db),
    admin=Depends(obter_admin),
):
    return controller.buscar_por_id(db, solicitacao_id)
