from collections.abc import Generator
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from src.database import SessionLocal
from src.model.usuario import Usuario
from src.service import token as token_service

def get_db() -> Generator[Session, None, None]:
  db = SessionLocal()

  try:
    yield db
  finally:
    db.close()

security = HTTPBearer()

def obter_usuario_id(credenciais: HTTPAuthorizationCredentials = Depends(security)) -> int:
  token = credenciais.credentials

  try:
    payload = jwt.decode(
      token,
      token_service.JWT_SECRET_KEY,
      algorithms=[token_service.JWT_ALGORITHM],
    )

    usuario_id = payload.get("sub")

    if usuario_id is None:
      raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido",
      )

    return int(usuario_id)

  except (jwt.InvalidTokenError, ValueError):
    raise HTTPException(
      status_code=status.HTTP_401_UNAUTHORIZED,
      detail="Token inválido ou expirado",
    )

def obter_admin(usuario_id: int = Depends(obter_usuario_id), db: Session = Depends(get_db)) -> Usuario:
  usuario = db.scalar(
    select(Usuario).where(Usuario.id == usuario_id)
  )

  if usuario is None:
    raise HTTPException(
      status_code=status.HTTP_401_UNAUTHORIZED,
      detail="Usuário não encontrado",
    )

  if usuario.papel != "ADMIN":
    raise HTTPException(
      status_code=status.HTTP_403_FORBIDDEN,
      detail="Acesso permitido somente para administradores",
    )

  return usuario
