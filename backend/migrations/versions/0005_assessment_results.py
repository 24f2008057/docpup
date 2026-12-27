import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "assessment_results",
        sa.Column(
            "assessment_id", sa.Integer(), sa.ForeignKey("assessments.id"), primary_key=True
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("urgency", sa.String(10), nullable=False),
        sa.Column("reviewed", sa.Boolean(), nullable=False),
        sa.Column("rules_version", sa.String(12), nullable=False),
        sa.Column("basis", sa.JSON(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("assessment_results")
