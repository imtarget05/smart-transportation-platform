from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector


revision = "0005_knowledge_and_data_mart"
down_revision = "0004_fleet_maintenance"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "maintenance_knowledge_docs",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("slug", sa.String(), nullable=False, unique=True),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("allowed_roles", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "maintenance_knowledge_chunks",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("document_id", sa.String(), sa.ForeignKey("maintenance_knowledge_docs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.String(), nullable=False),
        sa.Column("embedding", Vector(384), nullable=False),
        sa.Column("chunk_metadata", sa.JSON(), nullable=False),
        sa.UniqueConstraint("document_id", "chunk_index", name="uq_maintenance_knowledge_doc_chunk"),
    )
    op.create_index("ix_maintenance_knowledge_chunks_document_id", "maintenance_knowledge_chunks", ["document_id"])
    op.execute("""
        CREATE INDEX ix_maintenance_knowledge_chunks_embedding
        ON maintenance_knowledge_chunks USING hnsw (embedding vector_cosine_ops)
    """)
    op.execute("""
        CREATE INDEX ix_maintenance_knowledge_chunks_fts
        ON maintenance_knowledge_chunks USING gin (to_tsvector('simple', content))
    """)
    op.create_table(
        "maintenance_daily_facts",
        sa.Column("report_date", sa.Date(), primary_key=True),
        sa.Column("vehicle_id", sa.String(), sa.ForeignKey("vehicles.id"), primary_key=True),
        sa.Column("inspections_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("defects_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("critical_defects_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("work_orders_created", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("work_orders_completed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_maintenance_daily_facts_vehicle_id", "maintenance_daily_facts", ["vehicle_id"])


def downgrade():
    op.drop_index("ix_maintenance_daily_facts_vehicle_id", table_name="maintenance_daily_facts")
    op.drop_table("maintenance_daily_facts")
    op.drop_index("ix_maintenance_knowledge_chunks_fts", table_name="maintenance_knowledge_chunks")
    op.drop_index("ix_maintenance_knowledge_chunks_embedding", table_name="maintenance_knowledge_chunks")
    op.drop_index("ix_maintenance_knowledge_chunks_document_id", table_name="maintenance_knowledge_chunks")
    op.drop_table("maintenance_knowledge_chunks")
    op.drop_table("maintenance_knowledge_docs")
    op.execute("DROP EXTENSION IF EXISTS vector")
