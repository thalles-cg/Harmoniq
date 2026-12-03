from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

class SolicitacaoMusicaAcorde(Base):
    __tablename__ = "solicitacao_musica_acorde"

    solicitacao_musica_id: Mapped[int] = mapped_column(
        ForeignKey("solicitacao_musica.id"),
        primary_key=True,
    )

    posicao: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    acorde_id: Mapped[int] = mapped_column(
        ForeignKey("acorde.id"),
        nullable=False,
    )

    nota_baixo_id: Mapped[int | None] = mapped_column(
        ForeignKey("nota.id"),
        nullable=True,
    )

    solicitacao: Mapped["SolicitacaoMusica"] = relationship(
        back_populates="acordes",
    )

    acorde: Mapped["Acorde"] = relationship()

    nota_baixo: Mapped["Nota | None"] = relationship(
        foreign_keys=[nota_baixo_id],
    )