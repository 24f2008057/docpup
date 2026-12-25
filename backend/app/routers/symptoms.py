from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import get_db
from ..models import Symptom
from ..schemas import SymptomOut

router = APIRouter(prefix="/api/symptoms", tags=["symptoms"])


@router.get("", response_model=list[SymptomOut])
def search_symptoms(
    q: str = Query("", max_length=80),
    limit: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    stmt = select(Symptom).order_by(Symptom.name).limit(limit)
    term = q.strip()
    if term:
        stmt = stmt.where(Symptom.name.ilike(f"%{term}%"))
    return db.scalars(stmt).all()