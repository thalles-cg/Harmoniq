"""adiciona tabela de qualidades de acordes

Revision ID: 3d8de86f698e
Revises: 9555107700ac
"""

import json
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "3d8de86f698e"
down_revision: Union[str, Sequence[str], None] = "9555107700ac"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "qualidade_acorde",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("codigo", sa.String(50), nullable=False),
        sa.Column("nome", sa.String(100), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column("intervalos", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("codigo"),
    )

    op.add_column(
        "acorde",
        sa.Column("qualidade_id", sa.Integer(), nullable=True),
    )

    op.create_foreign_key(
        "fk_acorde_qualidade_id_qualidade_acorde",
        "acorde",
        "qualidade_acorde",
        ["qualidade_id"],
        ["id"],
    )

    qualidades = [
        ("maj", "Maior", "Tríade maior", [0, 4, 7]),
        ("min", "Menor", "Tríade menor", [0, 3, 7]),
        ("7", "Sétima dominante", "Tríade maior com sétima menor", [0, 4, 7, 10]),
        ("9", "Nona dominante", "Acorde dominante com nona", [0, 4, 7, 10, 14]),
        ("aug", "Aumentado", "Tríade aumentada", [0, 4, 8]),
        ("dim", "Diminuto", "Tríade diminuta", [0, 3, 6]),
        ("dim7", "Diminuto com sétima", "Acorde diminuto com sétima diminuta", [0, 3, 6, 9]),
        ("hdim7", "Meio-diminuto", "Acorde meio-diminuto", [0, 3, 6, 10]),
        ("maj6", "Maior com sexta", "Tríade maior com sexta maior", [0, 4, 7, 9]),
        ("maj7", "Maior com sétima", "Tríade maior com sétima maior", [0, 4, 7, 11]),
        ("min6", "Menor com sexta", "Tríade menor com sexta maior", [0, 3, 7, 9]),
        ("min7", "Menor com sétima", "Tríade menor com sétima menor", [0, 3, 7, 10]),
        ("min9", "Menor com nona", "Acorde menor com sétima menor e nona", [0, 3, 7, 10, 14]),
        ("minmaj7", "Menor com sétima maior", "Tríade menor com sétima maior", [0, 3, 7, 11]),
        ("power", "Power chord", "Acorde formado pela fundamental e quinta justa", [0, 7]),
        ("sus2", "Suspenso com segunda", "Acorde suspenso com segunda maior", [0, 2, 7]),
        ("sus4", "Suspenso com quarta", "Acorde suspenso com quarta justa", [0, 5, 7]),
    ]

    for codigo, nome, descricao, intervalos in qualidades:
        op.execute(
            sa.text("""
                INSERT INTO qualidade_acorde (
                    codigo,
                    nome,
                    descricao,
                    intervalos
                )
                VALUES (
                    :codigo,
                    :nome,
                    :descricao,
                    CAST(:intervalos AS JSON)
                )
            """).bindparams(
                codigo=codigo,
                nome=nome,
                descricao=descricao,
                intervalos=json.dumps(intervalos),
            )
        )

    op.execute(
        sa.text("""
            UPDATE acorde
            SET qualidade_id = qualidade_acorde.id
            FROM qualidade_acorde
            WHERE acorde.qualidade = qualidade_acorde.codigo
        """)
    )

    op.alter_column(
        "acorde",
        "qualidade_id",
        existing_type=sa.Integer(),
        nullable=False,
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_acorde_qualidade_id_qualidade_acorde",
        "acorde",
        type_="foreignkey",
    )

    op.drop_column("acorde", "qualidade_id")
    op.drop_table("qualidade_acorde")