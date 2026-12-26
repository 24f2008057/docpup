import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    existing = set(sa.inspect(op.get_bind()).get_table_names())

    if "symptoms" not in existing:
        op.create_table(
            "symptoms",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(120), nullable=False, unique=True),
            sa.Column("severity", sa.SmallInteger(), nullable=False),
            sa.CheckConstraint("severity BETWEEN 1 AND 4", name="ck_symptom_severity"),
        )
    if "illnesses" not in existing:
        op.create_table(
            "illnesses",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(160), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("is_reviewed", sa.Boolean(), nullable=False),
            sa.UniqueConstraint("name", name="illnesses_name_key"),
        )
    if "illness_symptoms" not in existing:
        op.create_table(
            "illness_symptoms",
            sa.Column("illness_id", sa.Integer(), sa.ForeignKey("illnesses.id"), primary_key=True),
            sa.Column("symptom_id", sa.Integer(), sa.ForeignKey("symptoms.id"), primary_key=True),
            sa.Column("weight", sa.Float(), nullable=False),
            sa.CheckConstraint("weight BETWEEN 0 AND 1", name="ck_weight_range"),
        )
    if "assessments" not in existing:
        op.create_table(
            "assessments",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("status", sa.String(10), nullable=False),
        )
    if "assessment_answers" not in existing:
        op.create_table(
            "assessment_answers",
            sa.Column("assessment_id", sa.Integer(), sa.ForeignKey("assessments.id"), primary_key=True),
            sa.Column("symptom_id", sa.Integer(), sa.ForeignKey("symptoms.id"), primary_key=True),
            sa.Column("answer", sa.String(6), nullable=False),
            sa.Column("from_patient", sa.Boolean(), nullable=False),
            sa.CheckConstraint("answer IN ('yes', 'no', 'unsure')", name="ck_answer_value"),
        )


def downgrade() -> None:
    for table in (
        "assessment_answers",
        "assessments",
        "illness_symptoms",
        "illnesses",
        "symptoms",
    ):
        op.drop_table(table)
