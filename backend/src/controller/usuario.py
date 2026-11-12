from fastapi import HTTPException
from sqlalchemy.orm import Session
from src.schema.usuario import UsuarioCreate
from src.service import usuario as service

def criar(db: Session, dados: UsuarioCreate):
  return service.criar_usuario(db, dados)

def buscar_por_id(db: Session, usuario_id: int):
  return service.buscar_por_id(db, usuario_id)

def listar_acordes(db: Session, usuario_id: int):
  return service.listar_acordes(db, usuario_id)

def adicionar_acorde(db: Session, usuario_id: int, acorde_id: int):
  acorde = service.adicionar_acorde(db, usuario_id, acorde_id)

  if acorde is None:
    raise HTTPException(
      status_code=404,
      detail="Acorde não encontrado"
    )

  return acorde

def remover_acorde(db: Session, usuario_id: int, acorde_id: int):
  resultado = service.remover_acorde(db, usuario_id, acorde_id)

  if not resultado:
    raise HTTPException(
      status_code=404,
      detail="Acorde não encontrado na lista do usuário"
    )
