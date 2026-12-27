import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("assessment_answers") as batch:
        batch.add_column(sa.Column("duration", sa.String(10)))
        batch.add_column(sa.Column("intensity", sa.String(10)))
        batch.create_check_constraint(
            "ck_duration_value", "duration IN ('today', '1_3_days', '4_7_days', 'over_week')"
        )
        batch.create_check_constraint(
            "ck_intensity_value", "intensity IN ('mild', 'moderate', 'severe')"
        )


def downgrade() -> None:
    with op.batch_alter_table("assessment_answers") as batch:
        batch.drop_constraint("ck_intensity_value", type_="check")
        batch.drop_constraint("ck_duration_value", type_="check")
        batch.drop_column("intensity")
        batch.drop_column("duration")