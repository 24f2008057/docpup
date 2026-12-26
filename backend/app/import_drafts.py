import csv
from pathlib import Path

from sqlalchemy import select

from .database import SessionLocal
from .models import Illness, IllnessSymptom, Symptom
from .triage import LEVELS

DATA = Path(__file__).resolve().parent.parent / "data"
DRAFTS_FILE = DATA / "drafts.csv"
URGENCY_FILE = DATA / "illness_urgency.csv"
SEVERITY_FILE = DATA / "symptom_severity.csv"
SEVERITIES = ("mild", "moderate", "serious", "emergency")
SOURCE = "wikipedia"
WEIGHTS = {"very_common": 0.9, "common": 0.6, "occasional": 0.2, "rare": 0.05}
NEW_SEVERITY = 3
COLUMNS = {"illness", "symptom", "page_title", "revision", "licence", "frequency"}


def read_reviewed(path: Path) -> dict[str, dict[str, dict]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise SystemExit(f"{path.name} is missing columns: {', '.join(sorted(missing))}")
        rows = list(reader)

    illnesses, errors = {}, []
    for line, row in enumerate(rows, start=2):
        frequency = "_".join((row["frequency"] or "").lower().split())
        if frequency in ("", "not_a_symptom"):
            continue
        name = row["illness"].strip()
        symptom = row["symptom"].strip().casefold()
        if frequency not in WEIGHTS:
            errors.append(f"line {line}: unknown frequency '{row['frequency']}'")
        elif not name or not symptom:
            errors.append(f"line {line}: illness or symptom is empty")
        elif symptom in illnesses.get(name, {}):
            errors.append(f"line {line}: '{symptom}' is listed twice for {name}")
        else:
            illnesses.setdefault(name, {})[symptom] = {**row, "frequency": frequency}

    if errors:
        raise SystemExit("Nothing was imported.\n" + "\n".join(errors))
    return illnesses


def read_urgency(path: Path) -> dict[str, int]:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not {"illness", "min_urgency"} <= set(reader.fieldnames or []):
            raise SystemExit(f"{path.name} needs the columns illness and min_urgency")
        rows = list(reader)

    floors, errors = {}, []
    for line, row in enumerate(rows, start=2):
        level = "_".join((row["min_urgency"] or "").lower().split())
        if not level:
            continue
        name = (row["illness"] or "").strip()
        if level not in LEVELS:
            errors.append(f"{path.name} line {line}: unknown urgency '{row['min_urgency']}'")
        elif name in floors:
            errors.append(f"{path.name} line {line}: {name} is listed twice")
        else:
            floors[name] = LEVELS.index(level) + 1

    if errors:
        raise SystemExit("Nothing was imported.\n" + "\n".join(errors))
    return floors


def read_severity(path: Path) -> dict[str, int]:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))

    levels = {}
    for line, row in enumerate(rows, start=2):
        level = (row.get("severity") or "").strip().lower()
        if not level:
            continue
        if level not in SEVERITIES:
            raise SystemExit(f"Nothing was imported.\n{path.name} line {line}: unknown severity '{level}'")
        levels[row["symptom"].strip().casefold()] = SEVERITIES.index(level) + 1
    return levels


def signature(links) -> set[tuple]:
    return {(link.symptom.name, link.frequency, link.weight) for link in links}


def import_drafts(
    path: Path = DRAFTS_FILE,
    urgency_path: Path = URGENCY_FILE,
    severity_path: Path = SEVERITY_FILE,
) -> None:
    levels = read_severity(severity_path)
    reviewed = read_reviewed(path)
    floors = read_urgency(urgency_path)
    with SessionLocal() as db:
        symptoms = {s.name.casefold(): s for s in db.scalars(select(Symptom))}
        existing = {
            i.source_id: i
            for i in db.scalars(select(Illness).where(Illness.source == SOURCE))
        }
        other_names = {
            name.casefold()
            for name in db.scalars(select(Illness.name).where(Illness.source != SOURCE))
        }
        new_symptoms = []

        for name, rows in reviewed.items():
            links = []
            for symptom_name, row in rows.items():
                if symptom_name not in symptoms:
                    symptoms[symptom_name] = Symptom(name=symptom_name, severity=NEW_SEVERITY)
                    db.add(symptoms[symptom_name])
                    new_symptoms.append(symptom_name)
                links.append((symptoms[symptom_name], row))

            illness = existing.get(name)
            if illness is None:
                illness = Illness(
                    name=name, source=SOURCE, source_id=name, licence=links[0][1]["licence"]
                )
                db.add(illness)

            before = (illness.min_urgency, signature(illness.symptom_links))
            illness.min_urgency = floors.get(name)
            old = {link.symptom: link for link in illness.symptom_links}
            updated = []
            for symptom, row in links:
                link = old.get(symptom) or IllnessSymptom(symptom=symptom)
                link.frequency = row["frequency"]
                link.weight = WEIGHTS[row["frequency"]]
                link.source = "doctor" if row.get("found_in") == "doctor" else SOURCE
                link.source_id = row["page_title"]
                link.source_revision = row["revision"]
                link.licence = row["licence"]
                updated.append(link)
            illness.symptom_links = updated
            illness.licence = next(
                (link.licence for link in updated if link.source == SOURCE), updated[0].licence
            )
            if (illness.min_urgency, signature(updated)) != before:
                illness.is_reviewed = False

        removed = [illness for name, illness in existing.items() if name not in reviewed]
        for illness in removed:
            db.delete(illness)

        for symptom_name, level in levels.items():
            if symptom_name in symptoms:
                symptoms[symptom_name].severity = level

        db.commit()

    total = sum(len(rows) for rows in reviewed.values())
    print(f"Imported {len(reviewed)} illnesses and {total} symptom links. Removed {len(removed)} illnesses.")
    unused = sorted(set(floors) - set(reviewed))
    if unused:
        print(f"Urgency ignored, no reviewed symptoms: {', '.join(unused)}")
    unset = sorted(set(reviewed) - set(floors))
    if unset:
        print(f"No minimum urgency set: {', '.join(unset)}")
    clashes = sorted(n for n in reviewed if n.casefold() in other_names)
    if clashes:
        print(f"Also present from another source: {', '.join(clashes)}")
    unrated = sorted(set(new_symptoms) - set(levels))
    if unrated:
        print(f"New symptoms set to severity {NEW_SEVERITY}, for a doctor to check:")
        for symptom_name in unrated:
            print(f"  {symptom_name}")


if __name__ == "__main__":
    import_drafts()
