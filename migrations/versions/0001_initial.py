from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("trips",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("origin", sa.String(), nullable=False),
        sa.Column("destination", sa.String(), nullable=False),
        sa.Column("departure_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("price_minor", sa.Integer(), nullable=False),
        sa.Column("seats", sa.Integer(), nullable=False),
        sa.CheckConstraint("price_minor > 0"), sa.CheckConstraint("seats > 0 AND seats <= 80"))
    op.create_table("seat_holds",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("trip_id", sa.String(), sa.ForeignKey("trips.id"), nullable=False),
        sa.Column("seat_number", sa.Integer(), nullable=False),
        sa.Column("customer_id", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('held', 'booked', 'expired', 'cancelled')"),
        sa.CheckConstraint("seat_number > 0"))
    op.create_index("ix_seat_holds_trip_id", "seat_holds", ["trip_id"])
    op.create_index("ix_trips_seat_active", "seat_holds", ["trip_id", "seat_number"], unique=True,
                    postgresql_where=sa.text("status IN ('held', 'booked')"))

def downgrade():
    op.drop_index("ix_trips_seat_active", table_name="seat_holds")
    op.drop_index("ix_seat_holds_trip_id", table_name="seat_holds")
    op.drop_table("seat_holds")
    op.drop_table("trips")
