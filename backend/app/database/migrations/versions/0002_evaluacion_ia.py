"""campos de la evaluación con IA

Revision ID: 0002
Revises: 0001
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("evaluaciones", sa.Column("instrucciones", sa.Text(), nullable=True))
    op.add_column("evaluaciones", sa.Column("error", sa.String(length=300), nullable=True))
    op.add_column("resultados_criterios", sa.Column("nombre_criterio", sa.String(length=200), nullable=True))
    op.add_column("resultados_criterios", sa.Column("ponderacion", sa.Float(), nullable=True))
    op.add_column("resultados_criterios", sa.Column("puntuacion_maxima", sa.Float(), nullable=True))


def downgrade() -> None:
    op.drop_column("resultados_criterios", "puntuacion_maxima")
    op.drop_column("resultados_criterios", "ponderacion")
    op.drop_column("resultados_criterios", "nombre_criterio")
    op.drop_column("evaluaciones", "error")
    op.drop_column("evaluaciones", "instrucciones")
