"""atualiza solicitacao de acorde para qualidade id

Revision ID: 93b7f98c0c08
Revises: 3d8de86f698e
Create Date: 2026-11-13 00:52:24.910719

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '93b7f98c0c08'
down_revision: Union[str, Sequence[str], None] = '3d8de86f698e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "solicitacao_acorde",
        sa.Column("qualidade_id", sa.Integer(), nullable=False),
    )

    op.create_foreign_key(
        "fk_solicitacao_acorde_qualidade_id",
        "solicitacao_acorde",
        "qualidade_acorde",
        ["qualidade_id"],
        ["id"],
    )

    op.drop_column("solicitacao_acorde", "qualidade")


def downgrade() -> None:
    op.add_column(
        "solicitacao_acorde",
        sa.Column("qualidade", sa.VARCHAR(length=50), nullable=False),
    )

    op.drop_constraint(
        "fk_solicitacao_acorde_qualidade_id",
        "solicitacao_acorde",
        type_="foreignkey",
    )

    op.drop_column("solicitacao_acorde", "qualidade_id")
