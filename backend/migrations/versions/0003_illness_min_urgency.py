import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("illnesses") as batch:
        batch.add_column(sa.Column("min_urgency", sa.SmallInteger()))
        batch.create_check_constraint("ck_min_urgency", "min_urgency BETWEEN 1 AND 4")


def downgrade() -> None:
    with op.batch_alter_table("illnesses") as batch:
        batch.drop_constraint("ck_min_urgency", type_="check")
        batch.drop_column("min_urgency")
