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

class SolicitacaoAcorde(Base):
    __tablename__ = "solicitacao_acorde"

    __table_args__ = (
        CheckConstraint(
            "status IN ('PENDENTE', 'APROVADA', 'REJEITADA')",
            name="ck_solicitacao_acorde_status",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"), nullable=False)
    nome_cifra: Mapped[str] = mapped_column(String(50), nullable=False)

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDENTE",
        server_default="PENDENTE",
    )

    motivo_rejeicao: Mapped[str | None] = mapped_column(Text,nullable=True)
    acorde_id: Mapped[int | None] = mapped_column(
        ForeignKey("acorde.id"),
        nullable=True,
        unique=True,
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
        "Usuario",
        back_populates="solicitacoes_acorde",
    )


