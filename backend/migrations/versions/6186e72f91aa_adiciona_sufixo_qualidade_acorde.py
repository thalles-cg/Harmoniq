
"""adiciona sufixo qualidade acorde

Revision ID: 6186e72f91aa
Revises: 36957f2b9c2f
Create Date: 2026-11-13 04:17:55.263122
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "6186e72f91aa"
down_revision: Union[str, Sequence[str], None] = "36957f2b9c2f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "qualidade_acorde",
        sa.Column("sufixo", sa.String(length=20), nullable=True),
    )

    op.execute("""
        UPDATE qualidade_acorde
        SET sufixo = CASE codigo
            WHEN 'min' THEN 'm'
            WHEN 'maj' THEN ''
            WHEN 'dim' THEN 'dim'
            WHEN 'aug' THEN 'aug'
            WHEN 'min6' THEN 'm6'
            WHEN 'maj6' THEN '6'
            WHEN 'min7' THEN 'm7'
            WHEN 'minmaj7' THEN 'm(maj7)'
            WHEN 'maj7' THEN 'maj7'
            WHEN '7' THEN '7'
            WHEN 'dim7' THEN 'dim7'
            WHEN 'hdim7' THEN 'm7(b5)'
            WHEN 'sus2' THEN 'sus2'
            WHEN 'sus4' THEN 'sus4'
            WHEN 'power' THEN '5'
            WHEN '9' THEN '9'
            WHEN 'min9' THEN 'm9'
            ELSE NULL
        END
    """)

    # Impede a migration de prosseguir se houver alguma qualidade
    # que não esteja contemplada no mapeamento acima.
    conn = op.get_bind()
    pendentes = conn.execute(
        sa.text("""
            SELECT codigo
            FROM qualidade_acorde
            WHERE sufixo IS NULL
        """)
    ).fetchall()

    if pendentes:
        codigos = ", ".join(str(registro[0]) for registro in pendentes)
        raise RuntimeError(
            f"Existem qualidades sem sufixo definido: {codigos}"
        )

    op.alter_column(
        "qualidade_acorde",
        "sufixo",
        existing_type=sa.String(length=20),
        nullable=False,
    )

    op.create_unique_constraint(
        "uq_qualidade_acorde_sufixo",
        "qualidade_acorde",
        ["sufixo"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_qualidade_acorde_sufixo",
        "qualidade_acorde",
        type_="unique",
    )

    op.drop_column("qualidade_acorde", "sufixo")
