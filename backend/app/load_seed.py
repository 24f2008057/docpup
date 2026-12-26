import json
from pathlib import Path

from sqlalchemy import select

from .database import SessionLocal
from .models import Illness, IllnessSymptom, Symptom

SEED_FILE = Path(__file__).resolve().parent.parent / "data" / "seed_illnesses.json"
SOURCE = "seed"
LICENCE = "internal"


def load() -> None:
    data = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    with SessionLocal() as db:
        symptoms = {}
        for item in data["symptoms"]:
            symptom = db.scalar(select(Symptom).where(Symptom.name == item["name"]))
            if symptom is None:
                symptom = Symptom(name=item["name"])
                db.add(symptom)
            symptom.severity = item["severity"]
            symptoms[item["name"]] = symptom

        for item in data["illnesses"]:
            unknown = set(item["symptoms"]) - set(symptoms)
            if unknown:
                raise ValueError(f"{item['name']} uses undefined symptoms: {sorted(unknown)}")

            illness = db.scalar(
                select(Illness).where(
                    Illness.source == SOURCE, Illness.source_id == item["name"]
                )
            )
            if illness is None:
                illness = Illness(source=SOURCE, source_id=item["name"])
                db.add(illness)
            illness.name = item["name"]
            illness.licence = LICENCE
            illness.description = item.get("description", "")
            with db.no_autoflush:
                illness.symptom_links = [
                    IllnessSymptom(
                        symptom=symptoms[name],
                        weight=weight,
                        source=SOURCE,
                        licence=LICENCE,
                    )
                    for name, weight in item["symptoms"].items()
                ]

        db.commit()
        print(
            f"Loaded {len(data['symptoms'])} symptoms and {len(data['illnesses'])} illnesses."
        )


if __name__ == "__main__":
    load()