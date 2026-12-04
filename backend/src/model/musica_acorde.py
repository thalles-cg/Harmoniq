from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.database import Base

class MusicaAcorde(Base):
  __tablename__ = "musica_acorde"

  musica_id: Mapped[int] = mapped_column(ForeignKey("musica.id"), primary_key=True)
  posicao: Mapped[int] = mapped_column(Integer, primary_key=True)
  acorde_id: Mapped[int] = mapped_column(ForeignKey("acorde.id"))
  nota_baixo_id: Mapped[int | None] = mapped_column(ForeignKey("nota.id"), nullable=True)

  acorde: Mapped["Acorde"] = relationship(back_populates="musicas")
  musica: Mapped["Musica"] = relationship(back_populates="acordes")
  nota_baixo: Mapped["Nota | None"] = relationship(foreign_keys=[nota_baixo_id])