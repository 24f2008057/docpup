from dataclasses import dataclass

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..deps import get_db
from ..models import Assessment, AssessmentAnswer, Illness, IllnessSymptom, Symptom
from ..schemas import (
    AnswerIn,
    AssessmentCreate,
    AssessmentState,
    LikelyOut,
    ProgressOut,
    QuestionOut,
    ResultOut,
)
from ..scoring import MAX_QUESTIONS, RED_FLAG_SEVERITY, next_symptom, posteriors
from ..triage import can_assess, detail_floors, likely_illnesses, urgency

router = APIRouter(prefix="/api/assessments", tags=["assessments"])


@dataclass
class Snapshot:
    next_id: int | None
    emergency: bool
    asked: int
    names: dict[int, str]


def _load(db: Session, assessment_id: int):
    rows = db.execute(select(Symptom.id, Symptom.name, Symptom.severity)).all()

    links: dict[int, dict[int, float]] = {}
    for link in db.scalars(select(IllnessSymptom).where(IllnessSymptom.weight.is_not(None))):
        links.setdefault(link.illness_id, {})[link.symptom_id] = link.weight

    answers_rows = db.scalars(
        select(AssessmentAnswer).where(AssessmentAnswer.assessment_id == assessment_id)
    ).all()
    return rows, links, answers_rows


def _snapshot(db: Session, assessment_id: int) -> Snapshot:
    rows, links, answers_rows = _load(db, assessment_id)
    names = {r.id: r.name for r in rows}
    severities = {r.id: r.severity for r in rows}
    answers = {a.symptom_id: a.answer for a in answers_rows}
    asked = sum(1 for a in answers_rows if not a.from_patient)

    emergency = any(
        a == "yes" and severities[s] >= RED_FLAG_SEVERITY for s, a in answers.items()
    )
    return Snapshot(next_symptom(links, severities, answers, asked), emergency, asked, names)


def _state(db: Session, assessment: Assessment, snap: Snapshot) -> AssessmentState:
    progress = ProgressOut(answered=snap.asked, max=MAX_QUESTIONS)
    if snap.next_id is None:
        assessment.status = "done"
        db.commit()
        return AssessmentState(
            assessment_id=assessment.id,
            status="done",
            emergency=snap.emergency,
            question=None,
            progress=progress,
        )
    question = QuestionOut(
        symptom_id=snap.next_id, text=f"Do you have {snap.names[snap.next_id]}?"
    )
    return AssessmentState(
        assessment_id=assessment.id,
        status="asking",
        emergency=snap.emergency,
        question=question,
        progress=progress,
    )


@router.post("", response_model=AssessmentState, status_code=201)
def create_assessment(body: AssessmentCreate, db: Session = Depends(get_db)):
    ids = set(body.symptom_ids)
    known = set(db.scalars(select(Symptom.id).where(Symptom.id.in_(ids))))
    if known != ids:
        raise HTTPException(status_code=422, detail="Unknown symptom id")

    details = {d.symptom_id: d for d in body.details}
    if len(details) != len(body.details) or not details.keys() <= ids:
        raise HTTPException(status_code=422, detail="Details must match the selected symptoms")

    assessment = Assessment()
    assessment.answers = [
        AssessmentAnswer(
            symptom_id=i,
            answer="yes",
            from_patient=True,
            duration=details[i].duration if i in details else None,
            intensity=details[i].intensity if i in details else None,
        )
        for i in ids
    ]
    db.add(assessment)
    db.commit()
    return _state(db, assessment, _snapshot(db, assessment.id))


@router.post("/{assessment_id}/answers", response_model=AssessmentState)
def submit_answer(assessment_id: int, body: AnswerIn, db: Session = Depends(get_db)):
    assessment = db.get(Assessment, assessment_id)
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    if assessment.status == "done":
        raise HTTPException(status_code=409, detail="Assessment already finished")

    if _snapshot(db, assessment_id).next_id != body.symptom_id:
        raise HTTPException(status_code=409, detail="That is not the current question")

    db.add(
        AssessmentAnswer(
            assessment_id=assessment_id,
            symptom_id=body.symptom_id,
            answer=body.answer,
            from_patient=False,
        )
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Question already answered")
    return _state(db, assessment, _snapshot(db, assessment_id))


@router.get("/{assessment_id}/result", response_model=ResultOut)
def get_result(assessment_id: int, db: Session = Depends(get_db)):
    assessment = db.get(Assessment, assessment_id)
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    if assessment.status != "done":
        raise HTTPException(status_code=409, detail="Assessment is not finished")

    rows, links, answers_rows = _load(db, assessment_id)
    severities = {r.id: r.severity for r in rows}
    answers = {a.symptom_id: a.answer for a in answers_rows}

    ids = likely_illnesses(links, posteriors(links, answers), answers)
    illnesses = {i.id: i for i in db.scalars(select(Illness).where(Illness.id.in_(ids)))}
    assessed = can_assess(links, ids, answers)
    floors = [illnesses[i].min_urgency for i in ids]
    floors += detail_floors((a.duration, a.intensity) for a in answers_rows)
    return ResultOut(
        urgency=urgency(severities, answers, assessed, floors),
        reviewed=assessed and all(illnesses[i].is_reviewed for i in ids),
        likely=[LikelyOut(name=illnesses[i].name) for i in ids if assessed],
    )