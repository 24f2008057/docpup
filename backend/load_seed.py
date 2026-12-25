import json
from pathlib import Path

from sqlalchemy import select

from .database import SessionLocal, engine
from .models import Base, Illness, IllnessSymptom, Symptom

SEED_FILE = Path(__file__).resolve().parent.parent / "data" / "seed_illnesses.json"


def load() -> None:
    data = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    Base.metadata.create_all(engine)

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

            illness = db.scalar(select(Illness).where(Illness.name == item["name"]))
            if illness is None:
                illness = Illness(name=item["name"])
                db.add(illness)
            illness.description = item.get("description", "")
            # Rebuilding the links keeps re-runs identical to the file;
            # no_autoflush stops half-built links from being flushed early
            with db.no_autoflush:
                illness.symptom_links = [
                    IllnessSymptom(symptom=symptoms[name], weight=weight)
                    for name, weight in item["symptoms"].items()
                ]

        db.commit()
        print(
            f"Loaded {len(data['symptoms'])} symptoms and {len(data['illnesses'])} illnesses."
        )


if __name__ == "__main__":
    load()