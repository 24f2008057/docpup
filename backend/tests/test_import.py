import csv

import pytest
from sqlalchemy import select

from app.database import SessionLocal
from app.import_drafts import import_drafts
from app.models import Illness, Symptom

FIELDS = ["illness", "symptom", "page_title", "revision", "licence", "frequency"]


def write_drafts(path, *rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDS)
        writer.writerows([name, symptom, "Page", "1", "CC BY-SA 4.0", f] for name, symptom, f in rows)


def run(tmp_path, *rows):
    write_drafts(tmp_path / "d.csv", *rows)
    import_drafts(tmp_path / "d.csv", tmp_path / "none.csv")


def test_only_reviewed_rows_reach_patients(seeded, tmp_path):
    run(tmp_path, ("Angina", "jaw pain", "common"), ("Angina", "unchecked term", ""))
    with SessionLocal() as db:
        names = set(db.scalars(select(Symptom.name)))
        illness = db.scalar(select(Illness).where(Illness.name == "Angina"))
        assert "jaw pain" in names and "unchecked term" not in names
        assert illness.is_reviewed is False


def test_a_bad_value_imports_nothing(seeded, tmp_path):
    with pytest.raises(SystemExit):
        run(tmp_path, ("Angina", "jaw pain", "common"), ("Angina", "sweating", "often"))
    with SessionLocal() as db:
        assert db.scalar(select(Illness).where(Illness.name == "Angina")) is None
