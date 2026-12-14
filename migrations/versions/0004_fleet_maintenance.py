from alembic import op
import sqlalchemy as sa


revision = "0004_fleet_maintenance"
down_revision = "0003_trip_lifecycle"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "vehicles",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("fleet_number", sa.String(), nullable=False, unique=True),
        sa.Column("make_model", sa.String(), nullable=False),
        sa.Column("registration", sa.String(), nullable=False, unique=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_table(
        "vehicle_inspections",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("vehicle_id", sa.String(), sa.ForeignKey("vehicles.id"), nullable=False),
        sa.Column("inspector_id", sa.String(), nullable=False),
        sa.Column("odometer_km", sa.Integer(), nullable=False),
        sa.Column("checklist", sa.JSON(), nullable=False),
        sa.Column("notes", sa.String(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_vehicle_inspections_vehicle_id", "vehicle_inspections", ["vehicle_id"])
    op.create_index("ix_vehicle_inspections_inspector_id", "vehicle_inspections", ["inspector_id"])
    op.create_table(
        "vehicle_defects",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("inspection_id", sa.String(), sa.ForeignKey("vehicle_inspections.id"), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("severity", sa.String(), nullable=False),
    )
    op.create_index("ix_vehicle_defects_inspection_id", "vehicle_defects", ["inspection_id"])
    op.create_table(
        "work_orders",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("vehicle_id", sa.String(), sa.ForeignKey("vehicles.id"), nullable=False),
        sa.Column("defect_id", sa.String(), sa.ForeignKey("vehicle_defects.id"), nullable=False, unique=True),
        sa.Column("status", sa.String(), nullable=False, server_default="open"),
        sa.Column("assigned_to", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('open', 'in_progress', 'completed')"),
    )
    op.create_index("ix_work_orders_vehicle_id", "work_orders", ["vehicle_id"])


def downgrade():
    op.drop_index("ix_work_orders_vehicle_id", table_name="work_orders")
    op.drop_table("work_orders")
    op.drop_index("ix_vehicle_defects_inspection_id", table_name="vehicle_defects")
    op.drop_table("vehicle_defects")
    op.drop_index("ix_vehicle_inspections_inspector_id", table_name="vehicle_inspections")
    op.drop_index("ix_vehicle_inspections_vehicle_id", table_name="vehicle_inspections")
    op.drop_table("vehicle_inspections")
    op.drop_table("vehicles")
