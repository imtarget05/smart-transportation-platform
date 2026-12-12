from alembic import op
import sqlalchemy as sa

revision = "0003_trip_lifecycle"
down_revision = "0002_audit_events"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("trips", sa.Column("status", sa.String(), nullable=False, server_default="scheduled"))


def downgrade():
    op.drop_column("trips", "status")
