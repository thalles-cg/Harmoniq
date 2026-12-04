from sqlalchemy import CheckConstraint, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

class SolicitacaoMusicaAcorde(Base):
    __tablename__ = "solicitacao_musica_acorde"

    __table_args__ = (
        CheckConstraint(
            """
            (
                acorde_id IS NOT NULL
                AND solicitacao_acorde_id IS NULL
            )
            OR
            (
                acorde_id IS NULL
                AND solicitacao_acorde_id IS NOT NULL
            )
            """,
            name="ck_solicitacao_musica_acorde_vinculo",
        ),
    )

    solicitacao_musica_id: Mapped[int] = mapped_column(
        ForeignKey("solicitacao_musica.id"),
        primary_key=True,
    )

    posicao: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    acorde_id: Mapped[int | None] = mapped_column(
        ForeignKey("acorde.id"),
        nullable=True,
    )

    solicitacao_acorde_id: Mapped[int | None] = mapped_column(
        ForeignKey("solicitacao_acorde.id"),
        nullable=True,
    )

    nota_baixo_id: Mapped[int | None] = mapped_column(
        ForeignKey("nota.id"),
        nullable=True,
    )

    solicitacao: Mapped["SolicitacaoMusica"] = relationship(
        back_populates="acordes",
    )

    acorde: Mapped["Acorde | None"] = relationship(
        foreign_keys=[acorde_id],
    )

    solicitacao_acorde: Mapped["SolicitacaoAcorde | None"] = relationship(
        foreign_keys=[solicitacao_acorde_id],
    )

    nota_baixo: Mapped["Nota | None"] = relationship(
        foreign_keys=[nota_baixo_id],
    )