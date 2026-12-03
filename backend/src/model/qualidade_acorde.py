from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.database import Base

class QualidadeAcorde(Base):
    __tablename__ = "qualidade_acorde"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    codigo: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    sufixo: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)

    intervalos: Mapped[list[int]] = mapped_column(JSON, nullable=False)

    acordes: Mapped[list["Acorde"]] = relationship(
        back_populates="qualidade_acorde"
    )
