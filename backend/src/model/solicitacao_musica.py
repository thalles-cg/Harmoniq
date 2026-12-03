from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class SolicitacaoMusica(Base):
    __tablename__ = "solicitacao_musica"

    __table_args__ = (
        CheckConstraint(
            "status IN ('PENDENTE', 'APROVADA', 'REJEITADA')",
            name="ck_solicitacao_musica_status",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuario.id"),
        nullable=False,
    )

    titulo: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    artista_nome: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    letra: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    tom: Mapped[str | None] = mapped_column(
        String(3),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDENTE",
        server_default="PENDENTE",
    )

    motivo_rejeicao: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    data_envio: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    data_avaliacao: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    usuario: Mapped["Usuario"] = relationship(
        back_populates="solicitacoes_musica",
    )

    acordes: Mapped[list["SolicitacaoMusicaAcorde"]] = relationship(
        back_populates="solicitacao",
        cascade="all, delete-orphan",
        order_by="SolicitacaoMusicaAcorde.posicao",
    )
