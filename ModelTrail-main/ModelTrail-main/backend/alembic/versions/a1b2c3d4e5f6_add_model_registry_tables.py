"""add model registry tables

Revision ID: a1b2c3d4e5f6
Revises: 93a9e4bc2fe5
Create Date: 2026-08-22 14:15:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'a1b2c3d4e5f6'
down_revision = '93a9e4bc2fe5'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'registered_models',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.String(length=1000), nullable=True),
        sa.Column('task_type', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_registered_models_id'), 'registered_models', ['id'], unique=False)
    op.create_index(op.f('ix_registered_models_name'), 'registered_models', ['name'], unique=True)

    op.create_table(
        'model_versions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('registered_model_id', sa.UUID(), nullable=False),
        sa.Column('experiment_id', sa.UUID(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('stage', sa.String(length=50), nullable=False),
        sa.Column('description', sa.String(length=1000), nullable=True),
        sa.Column('mlflow_run_id', sa.String(length=255), nullable=True),
        sa.Column('metrics_summary', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['registered_model_id'], ['registered_models.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['experiment_id'], ['experiments.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_model_versions_id'), 'model_versions', ['id'], unique=False)
    op.create_index(op.f('ix_model_versions_registered_model_id'), 'model_versions', ['registered_model_id'], unique=False)
    op.create_index(op.f('ix_model_versions_experiment_id'), 'model_versions', ['experiment_id'], unique=False)
    op.create_index(op.f('ix_model_versions_stage'), 'model_versions', ['stage'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_model_versions_stage'), table_name='model_versions')
    op.drop_index(op.f('ix_model_versions_experiment_id'), table_name='model_versions')
    op.drop_index(op.f('ix_model_versions_registered_model_id'), table_name='model_versions')
    op.drop_index(op.f('ix_model_versions_id'), table_name='model_versions')
    op.drop_table('model_versions')

    op.drop_index(op.f('ix_registered_models_name'), table_name='registered_models')
    op.drop_index(op.f('ix_registered_models_id'), table_name='registered_models')
    op.drop_table('registered_models')
