from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.database import Base

class Usuario(Base):
  __tablename__ = "usuario"
  __table_args__ = (
    CheckConstraint(
      "papel IN ('USUARIO', 'ADMIN')",
      name="ck_usuario_papel",
    ),
  )

  id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
  nome: Mapped[str] = mapped_column(String(255))
  email: Mapped[str] = mapped_column(String(255), unique=True)
  senha_hash: Mapped[str] = mapped_column(String(255))
  papel: Mapped[str] = mapped_column(String(20), nullable=False, default="USUARIO", server_default="USUARIO")

  acordes: Mapped[list["UsuarioAcorde"]] = relationship(back_populates="usuario")
  favoritos: Mapped[list["Favorito"]] = relationship(back_populates="usuario")
  solicitacoes_musica: Mapped[list["SolicitacaoMusica"]] = relationship(back_populates="usuario")
  solicitacoes_acorde: Mapped[list["SolicitacaoAcorde"]] = relationship(back_populates="usuario")