import hashlib
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import AssessmentAnswer, AssessmentResult, Illness, IllnessSymptom, Symptom
from .scoring import posteriors
from .triage import can_assess, detail_floors, likely_illnesses, urgency

# Changes whenever the code that decides questions or advice changes
RULES_VERSION = hashlib.sha256(
    b"".join(
        (Path(__file__).parent / name).read_bytes().replace(b"\r\n", b"\n")
        for name in ("scoring.py", "triage.py", "audit.py")
    )
).hexdigest()[:12]


def build_result(db: Session, assessment_id: int) -> AssessmentResult:
    symptoms = {s.id: s for s in db.scalars(select(Symptom))}
    severities = {i: s.severity for i, s in symptoms.items()}
    links: dict[int, dict[int, float]] = {}
    for link in db.scalars(select(IllnessSymptom).where(IllnessSymptom.weight.is_not(None))):
        links.setdefault(link.illness_id, {})[link.symptom_id] = link.weight

    rows = db.scalars(
        select(AssessmentAnswer)
        .where(AssessmentAnswer.assessment_id == assessment_id)
        .order_by(AssessmentAnswer.symptom_id)
    ).all()
    answers = {a.symptom_id: a.answer for a in rows}

    post = posteriors(links, answers)
    ids = likely_illnesses(links, post, answers)
    illnesses = {i.id: i for i in db.scalars(select(Illness).where(Illness.id.in_(ids)))}
    assessed = can_assess(links, ids, answers)
    floors = [illnesses[i].min_urgency for i in ids]
    floors += detail_floors((a.duration, a.intensity) for a in rows)

    # Names and values are copied, so later data changes cannot rewrite history
    basis = {
        "answers": [
            {
                "symptom": symptoms[a.symptom_id].name,
                "severity": severities[a.symptom_id],
                "answer": a.answer,
                "from_patient": a.from_patient,
                "duration": a.duration,
                "intensity": a.intensity,
            }
            for a in rows
        ],
        "illnesses": [
            {
                "name": illnesses[i].name,
                "source": illnesses[i].source,
                "share": round(post[i], 4),
                "shown": assessed,
                "reviewed": illnesses[i].is_reviewed,
                "min_urgency": illnesses[i].min_urgency,
                "weights": {symptoms[s].name: w for s, w in links[i].items()},
            }
            for i in ids
        ],
    }
    return AssessmentResult(
        assessment_id=assessment_id,
        urgency=urgency(severities, answers, assessed, floors),
        reviewed=assessed and all(illnesses[i].is_reviewed for i in ids),
        rules_version=RULES_VERSION,
        basis=basis,
    )
