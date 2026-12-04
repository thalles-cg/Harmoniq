"""adicionar vinculos de solicitacoes de acordes

Revision ID: 72d569c7efbe
Revises: 5145c3e067cf
Create Date: 2026-12-03 15:25:02.985065

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "72d569c7efbe"
down_revision: Union[str, Sequence[str], None] = "5145c3e067cf"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Solicitação de acorde aprovada:
    # identifica o acorde do catálogo correspondente à solicitação.
    op.add_column(
        "solicitacao_acorde",
        sa.Column("acorde_id", sa.Integer(), nullable=True),
    )

    op.create_unique_constraint(
        "uq_solicitacao_acorde_acorde_id",
        "solicitacao_acorde",
        ["acorde_id"],
    )

    op.create_foreign_key(
        "fk_solicitacao_acorde_acorde_id",
        "solicitacao_acorde",
        "acorde",
        ["acorde_id"],
        ["id"],
    )

    # Ocorrência de acorde em uma solicitação de música:
    # pode apontar para um acorde existente ou uma solicitação de acorde.
    op.add_column(
        "solicitacao_musica_acorde",
        sa.Column("solicitacao_acorde_id", sa.Integer(), nullable=True),
    )

    op.alter_column(
        "solicitacao_musica_acorde",
        "acorde_id",
        existing_type=sa.INTEGER(),
        nullable=True,
    )

    op.create_foreign_key(
        "fk_solicitacao_musica_acorde_solicitacao_acorde_id",
        "solicitacao_musica_acorde",
        "solicitacao_acorde",
        ["solicitacao_acorde_id"],
        ["id"],
    )

    # Garante que exatamente um dos dois vínculos seja informado.
    op.create_check_constraint(
        "ck_solicitacao_musica_acorde_vinculo",
        "solicitacao_musica_acorde",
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
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_solicitacao_musica_acorde_vinculo",
        "solicitacao_musica_acorde",
        type_="check",
    )

    op.drop_constraint(
        "fk_solicitacao_musica_acorde_solicitacao_acorde_id",
        "solicitacao_musica_acorde",
        type_="foreignkey",
    )

    op.alter_column(
        "solicitacao_musica_acorde",
        "acorde_id",
        existing_type=sa.INTEGER(),
        nullable=False,
    )

    op.drop_column(
        "solicitacao_musica_acorde",
        "solicitacao_acorde_id",
    )

    op.drop_constraint(
        "fk_solicitacao_acorde_acorde_id",
        "solicitacao_acorde",
        type_="foreignkey",
    )

    op.drop_constraint(
        "uq_solicitacao_acorde_acorde_id",
        "solicitacao_acorde",
        type_="unique",
    )

    op.drop_column(
        "solicitacao_acorde",
        "acorde_id",
    )