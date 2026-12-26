import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

NAMING = {"uq": "%(table_name)s_%(column_0_name)s_key"}


def upgrade() -> None:
    with op.batch_alter_table("symptoms") as batch:
        batch.add_column(sa.Column("wikidata_id", sa.String(20)))
        batch.add_column(sa.Column("hpo_id", sa.String(20)))
        batch.create_unique_constraint("symptoms_wikidata_id_key", ["wikidata_id"])
        batch.create_unique_constraint("symptoms_hpo_id_key", ["hpo_id"])

    op.add_column("illnesses", sa.Column("source", sa.String(20)))
    op.add_column("illnesses", sa.Column("source_id", sa.String(200)))
    op.add_column("illnesses", sa.Column("licence", sa.String(40)))
    op.execute("UPDATE illnesses SET source = 'seed', source_id = name, licence = 'internal'")
    with op.batch_alter_table("illnesses", naming_convention=NAMING) as batch:
        batch.alter_column("source", existing_type=sa.String(20), nullable=False)
        batch.alter_column("source_id", existing_type=sa.String(200), nullable=False)
        batch.alter_column("licence", existing_type=sa.String(40), nullable=False)
        batch.drop_constraint("illnesses_name_key", type_="unique")
        batch.create_unique_constraint("uq_illness_source", ["source", "source_id"])

    op.add_column("illness_symptoms", sa.Column("frequency", sa.String(12)))
    op.add_column("illness_symptoms", sa.Column("source", sa.String(20)))
    op.add_column("illness_symptoms", sa.Column("source_id", sa.String(200)))
    op.add_column("illness_symptoms", sa.Column("source_revision", sa.String(40)))
    op.add_column("illness_symptoms", sa.Column("licence", sa.String(40)))
    op.execute("UPDATE illness_symptoms SET source = 'seed', licence = 'internal'")
    with op.batch_alter_table("illness_symptoms") as batch:
        batch.alter_column("source", existing_type=sa.String(20), nullable=False)
        batch.alter_column("licence", existing_type=sa.String(40), nullable=False)
        batch.alter_column("weight", existing_type=sa.Float(), nullable=True)
        batch.create_check_constraint(
            "ck_frequency_value",
            "frequency IN ('very_common', 'common', 'occasional', 'rare')",
        )


def downgrade() -> None:
    op.execute("DELETE FROM illness_symptoms WHERE weight IS NULL")
    with op.batch_alter_table("illness_symptoms") as batch:
        batch.drop_constraint("ck_frequency_value", type_="check")
        batch.alter_column("weight", existing_type=sa.Float(), nullable=False)
        for column in ("frequency", "source", "source_id", "source_revision", "licence"):
            batch.drop_column(column)

    with op.batch_alter_table("illnesses") as batch:
        batch.drop_constraint("uq_illness_source", type_="unique")
        batch.create_unique_constraint("illnesses_name_key", ["name"])
        for column in ("source", "source_id", "licence"):
            batch.drop_column(column)

    with op.batch_alter_table("symptoms") as batch:
        batch.drop_constraint("symptoms_wikidata_id_key", type_="unique")
        batch.drop_constraint("symptoms_hpo_id_key", type_="unique")
        batch.drop_column("wikidata_id")
        batch.drop_column("hpo_id")
