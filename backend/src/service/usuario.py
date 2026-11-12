from sqlalchemy.orm import Session
from pwdlib import PasswordHash
from src.model.usuario import Usuario
from src.model import Acorde, UsuarioAcorde
from src.schema.usuario import UsuarioCreate

password_hash = PasswordHash.recommended()

def criar_usuario(db: Session, dados: UsuarioCreate) -> Usuario:
  senha_hash = password_hash.hash(dados.senha)

  usuario = Usuario(
    nome=dados.nome,
    email=dados.email,
    senha_hash=senha_hash
  )

  db.add(usuario)
  db.commit()
  db.refresh(usuario)

  return usuario

def buscar_por_id(db: Session, usuario_id: int) -> Usuario | None:
  return db.get(Usuario, usuario_id)

def listar_acordes(db: Session, usuario_id: int):
  return (
    db.query(Acorde)
    .join(UsuarioAcorde, UsuarioAcorde.acorde_id == Acorde.id)
    .filter(UsuarioAcorde.usuario_id == usuario_id)
    .order_by(Acorde.nome_cifra)
    .all()
  )

def adicionar_acorde(db: Session, usuario_id: int, acorde_id: int):
  acorde = db.get(Acorde, acorde_id)

  if acorde is None:
    return None

  existente = db.get(UsuarioAcorde, (usuario_id, acorde_id))

  if existente:
    return acorde

  associacao = UsuarioAcorde(
    usuario_id=usuario_id,
    acorde_id=acorde_id
  )

  db.add(associacao)
  db.commit()

  return acorde

def remover_acorde(db: Session, usuario_id: int, acorde_id: int) -> bool:
  associacao = (
    db.query(UsuarioAcorde)
    .filter(
      UsuarioAcorde.usuario_id == usuario_id,
      UsuarioAcorde.acorde_id == acorde_id
    )
    .first()
  )

  if associacao is None:
    return False

  db.delete(associacao)
  db.commit()

  return True
