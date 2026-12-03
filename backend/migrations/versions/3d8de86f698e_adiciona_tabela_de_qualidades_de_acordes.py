
"""adiciona tabela de qualidades de acordes

Revision ID: 3d8de86f698e
Revises: 9555107700ac
"""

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

    qualidades = sa.table(
        "qualidade_acorde",
        sa.column("codigo", sa.String),
        sa.column("nome", sa.String),
        sa.column("descricao", sa.Text),
        sa.column("intervalos", sa.JSON),
    )

    op.bulk_insert(
        qualidades,
        [
            {
                "codigo": "maj",
                "nome": "Maior",
                "descricao": "Tríade maior",
                "intervalos": [0, 4, 7],
            },
            {
                "codigo": "min",
                "nome": "Menor",
                "descricao": "Tríade menor",
                "intervalos": [0, 3, 7],
            },
            {
                "codigo": "7",
                "nome": "Sétima dominante",
                "descricao": "Tríade maior com sétima menor",
                "intervalos": [0, 4, 7, 10],
            },
            {
                "codigo": "9",
                "nome": "Nona dominante",
                "descricao": "Acorde dominante com nona",
                "intervalos": [0, 4, 7, 10, 14],
            },
            {
                "codigo": "aug",
                "nome": "Aumentado",
                "descricao": "Tríade aumentada",
                "intervalos": [0, 4, 8],
            },
            {
                "codigo": "dim",
                "nome": "Diminuto",
                "descricao": "Tríade diminuta",
                "intervalos": [0, 3, 6],
            },
            {
                "codigo": "dim7",
                "nome": "Diminuto com sétima",
                "descricao": "Acorde diminuto com sétima diminuta",
                "intervalos": [0, 3, 6, 9],
            },
            {
                "codigo": "hdim7",
                "nome": "Meio-diminuto",
                "descricao": "Acorde meio-diminuto",
                "intervalos": [0, 3, 6, 10],
            },
            {
                "codigo": "maj6",
                "nome": "Maior com sexta",
                "descricao": "Tríade maior com sexta maior",
                "intervalos": [0, 4, 7, 9],
            },
            {
                "codigo": "maj7",
                "nome": "Maior com sétima",
                "descricao": "Tríade maior com sétima maior",
                "intervalos": [0, 4, 7, 11],
            },
            {
                "codigo": "min6",
                "nome": "Menor com sexta",
                "descricao": "Tríade menor com sexta maior",
                "intervalos": [0, 3, 7, 9],
            },
            {
                "codigo": "min7",
                "nome": "Menor com sétima",
                "descricao": "Tríade menor com sétima menor",
                "intervalos": [0, 3, 7, 10],
            },
            {
                "codigo": "min9",
                "nome": "Menor com nona",
                "descricao": "Acorde menor com sétima menor e nona",
                "intervalos": [0, 3, 7, 10, 14],
            },
            {
                "codigo": "minmaj7",
                "nome": "Menor com sétima maior",
                "descricao": "Tríade menor com sétima maior",
                "intervalos": [0, 3, 7, 11],
            },
            {
                "codigo": "power",
                "nome": "Power chord",
                "descricao": "Acorde formado pela fundamental e quinta justa",
                "intervalos": [0, 7],
            },
            {
                "codigo": "sus2",
                "nome": "Suspenso com segunda",
                "descricao": "Acorde suspenso com segunda maior",
                "intervalos": [0, 2, 7],
            },
            {
                "codigo": "sus4",
                "nome": "Suspenso com quarta",
                "descricao": "Acorde suspenso com quarta justa",
                "intervalos": [0, 5, 7],
            },
        ],
    )

    # Relaciona os acordes existentes às respectivas qualidades.
    op.execute(
        sa.text("""
            UPDATE acorde
            SET qualidade_id = qualidade_acorde.id
            FROM qualidade_acorde
            WHERE acorde.qualidade = qualidade_acorde.codigo
        """)
    )

    # Garante que todos os acordes tenham uma qualidade associada.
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
