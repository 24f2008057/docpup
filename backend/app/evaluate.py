import argparse
import ast
import csv
import io
import json
import random
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from .scoring import next_symptom, posteriors

DATA = Path(__file__).resolve().parent.parent / "data"
URGENT = (1, 2)


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def read_json(path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def read_patients(path):
    if not zipfile.is_zipfile(path):
        return read_csv(path)
    with zipfile.ZipFile(path) as archive:
        with archive.open(archive.namelist()[0]) as raw:
            return list(csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig")))


def load_model(weight):
    conditions = read_json(DATA / "release_conditions.json").values()
    urgent = {c["cond-name-eng"] for c in conditions if c["severity"] in URGENT}
    links = {c["cond-name-eng"]: {} for c in conditions}
    ids = {}
    for row in read_csv(DATA / "drafts.csv"):
        symptom_id = ids.setdefault(row["symptom"], len(ids) + 1)
        links[row["illness"]][symptom_id] = weight
    links = {name: found for name, found in links.items() if found}
    return links, ids, urgent


def load_mapping(ids):
    mapping = defaultdict(set)
    for row in read_csv(DATA / "ddxplus_symptoms.csv"):
        if row["symptom"] in ids:
            mapping[row["code"], row["value"]].add(ids[row["symptom"]])
    return mapping


def symptoms_for(evidence, mapping):
    code, _, value = evidence.partition("_@_")
    if (code, ">0") in mapping:
        return mapping[code, ">0"] if value != "0" else set()
    return mapping.get((code, value), set())


def assess(links, severities, present, initial, cache):
    answers = {s: "yes" for s in initial}
    asked = 0
    while True:
        key = (asked, frozenset(answers.items()))
        if key not in cache:
            cache[key] = next_symptom(links, severities, answers, asked)
        symptom_id = cache[key]
        if symptom_id is None:
            return posteriors(links, answers), asked
        answers[symptom_id] = "yes" if symptom_id in present else "no"
        asked += 1


def share(part, whole):
    return f"{100 * part / whole:.1f}%" if whole else "n/a"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("patients", type=Path)
    parser.add_argument("--limit", type=int, default=0, help="random sample size, 0 runs every patient")
    parser.add_argument("--weight", type=float, default=0.5)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()

    links, ids, urgent = load_model(args.weight)
    mapping = load_mapping(ids)
    answerable = {s: 1 for found in mapping.values() for s in found}
    patients = read_patients(args.patients)
    rng = random.Random(args.seed)
    if 0 < args.limit < len(patients):
        patients = rng.sample(patients, args.limit)

    stats = defaultdict(Counter)
    wrong = defaultdict(Counter)
    cache = {}
    for number, patient in enumerate(patients, 1):
        truth = patient["PATHOLOGY"]
        present = set()
        for evidence in ast.literal_eval(patient["EVIDENCES"]):
            present |= symptoms_for(evidence, mapping)
        initial = symptoms_for(patient["INITIAL_EVIDENCE"], mapping)
        post, asked = assess(links, answerable, present, initial, cache)
        ranked = sorted(post, key=lambda name: (-post[name], rng.random()))
        rank = ranked.index(truth) + 1 if truth in ranked else len(ranked) + 1
        row = stats[truth]
        row["patients"] += 1
        row["top1"] += rank == 1
        row["top3"] += rank <= 3
        row["top5"] += rank <= 5
        row["questions"] += asked
        if rank > 1:
            wrong[truth][ranked[0]] += 1
        if number % 1000 == 0:
            print(f"{number}/{len(patients)}", end="\r", flush=True)

    total = Counter()
    severe = Counter()
    for name, row in stats.items():
        total.update(row)
        if name in urgent:
            severe.update(row)

    with open(DATA / "evaluation.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["illness", "urgent", "patients", "top1", "top3", "most_common_wrong_first"])
        for name, row in sorted(stats.items(), key=lambda item: item[1]["top3"] / item[1]["patients"]):
            writer.writerow([
                name,
                "yes" if name in urgent else "no",
                row["patients"],
                share(row["top1"], row["patients"]),
                share(row["top3"], row["patients"]),
                wrong[name].most_common(1)[0][0] if wrong[name] else "",
            ])

    count = total["patients"]
    print(f"\nPatients: {count}")
    for key, label in (("top1", "Top-1"), ("top3", "Top-3"), ("top5", "Top-5")):
        print(f"{label}: {share(total[key], count)}")
    print(f"Top-3 for urgent illnesses: {share(severe['top3'], severe['patients'])}")
    print(f"Average questions: {total['questions'] / count:.1f}")
    print(f"Per illness: {DATA / 'evaluation.csv'}")


if __name__ == "__main__":
    main()