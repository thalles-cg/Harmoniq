from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from src.controller import solicitacao_musica as controller
from src.database.dependencies import get_db, obter_usuario_id, obter_admin
from src.schema.solicitacao_musica import (
    SolicitacaoMusicaCreate,
    SolicitacaoMusicaResponse,
)


class SolicitacaoMusicaRejeicao(BaseModel):
    motivo: str = Field(min_length=1, max_length=1000)


router = APIRouter(
    prefix="/solicitacoes-musicas",
    tags=["Solicitações de Músicas"],
)


@router.post(
    "/",
    response_model=SolicitacaoMusicaResponse,
    status_code=status.HTTP_201_CREATED,
)
def criar_solicitacao(
    dados: SolicitacaoMusicaCreate,
    db: Session = Depends(get_db),
    usuario_id: int = Depends(obter_usuario_id),
):
    return controller.criar(db, usuario_id, dados)


@router.get(
    "/minhas",
    response_model=list[SolicitacaoMusicaResponse],
)
def listar_minhas_solicitacoes(
    db: Session = Depends(get_db),
    usuario_id: int = Depends(obter_usuario_id),
):
    return controller.listar_minhas(db, usuario_id)


@router.get(
    "/admin",
    response_model=list[SolicitacaoMusicaResponse],
)
def listar_todas_solicitacoes(
    db: Session = Depends(get_db),
    admin=Depends(obter_admin),
):
    return controller.listar_todas(db)


@router.post(
    "/{solicitacao_id}/aprovar",
    response_model=SolicitacaoMusicaResponse,
)
def aprovar_solicitacao(
    solicitacao_id: int,
    db: Session = Depends(get_db),
    admin=Depends(obter_admin),
):
    return controller.aprovar(db, solicitacao_id)


@router.post(
    "/{solicitacao_id}/rejeitar",
    response_model=SolicitacaoMusicaResponse,
)
def rejeitar_solicitacao(
    solicitacao_id: int,
    dados: SolicitacaoMusicaRejeicao,
    db: Session = Depends(get_db),
    admin=Depends(obter_admin),
):
    return controller.rejeitar(
        db,
        solicitacao_id,
        dados.motivo,
    )


@router.get(
    "/{solicitacao_id}",
    response_model=SolicitacaoMusicaResponse,
)
def buscar_solicitacao(
    solicitacao_id: int,
    db: Session = Depends(get_db),
    admin=Depends(obter_admin),
):
    return controller.buscar_por_id(db, solicitacao_id)
