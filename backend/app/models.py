from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Symptom(Base):
    __tablename__ = "symptoms"
    __table_args__ = (CheckConstraint("severity BETWEEN 1 AND 4", name="ck_symptom_severity"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    severity: Mapped[int] = mapped_column(SmallInteger, default=1)
    wikidata_id: Mapped[str | None] = mapped_column(String(20), unique=True)
    hpo_id: Mapped[str | None] = mapped_column(String(20), unique=True)

    illness_links: Mapped[list["IllnessSymptom"]] = relationship(back_populates="symptom")


class Illness(Base):
    __tablename__ = "illnesses"
    __table_args__ = (
        UniqueConstraint("source", "source_id", name="uq_illness_source"),
        CheckConstraint("min_urgency BETWEEN 1 AND 4", name="ck_min_urgency"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    is_reviewed: Mapped[bool] = mapped_column(default=False)
    min_urgency: Mapped[int | None] = mapped_column(SmallInteger)
    source: Mapped[str] = mapped_column(String(20))
    source_id: Mapped[str] = mapped_column(String(200))
    licence: Mapped[str] = mapped_column(String(40))

    symptom_links: Mapped[list["IllnessSymptom"]] = relationship(
        back_populates="illness", cascade="all, delete-orphan"
    )


class IllnessSymptom(Base):
    __tablename__ = "illness_symptoms"
    __table_args__ = (
        CheckConstraint("weight BETWEEN 0 AND 1", name="ck_weight_range"),
        CheckConstraint(
            "frequency IN ('very_common', 'common', 'occasional', 'rare')",
            name="ck_frequency_value",
        ),
    )

    illness_id: Mapped[int] = mapped_column(ForeignKey("illnesses.id"), primary_key=True)
    symptom_id: Mapped[int] = mapped_column(ForeignKey("symptoms.id"), primary_key=True)
    weight: Mapped[float | None] = mapped_column(Float)
    frequency: Mapped[str | None] = mapped_column(String(12))
    source: Mapped[str] = mapped_column(String(20))
    source_id: Mapped[str | None] = mapped_column(String(200))
    source_revision: Mapped[str | None] = mapped_column(String(40))
    licence: Mapped[str] = mapped_column(String(40))

    illness: Mapped[Illness] = relationship(back_populates="symptom_links")
    symptom: Mapped[Symptom] = relationship(back_populates="illness_links")


class Assessment(Base):
    __tablename__ = "assessments"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    status: Mapped[str] = mapped_column(String(10), default="asking")

    answers: Mapped[list["AssessmentAnswer"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )


class AssessmentAnswer(Base):
    __tablename__ = "assessment_answers"
    __table_args__ = (
        CheckConstraint("answer IN ('yes', 'no', 'unsure')", name="ck_answer_value"),
        CheckConstraint(
            "duration IN ('today', '1_3_days', '4_7_days', 'over_week')", name="ck_duration_value"
        ),
        CheckConstraint("intensity IN ('mild', 'moderate', 'severe')", name="ck_intensity_value"),
    )

    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id"), primary_key=True)
    symptom_id: Mapped[int] = mapped_column(ForeignKey("symptoms.id"), primary_key=True)
    answer: Mapped[str] = mapped_column(String(6))
    from_patient: Mapped[bool] = mapped_column(default=False)
    duration: Mapped[str | None] = mapped_column(String(10))
    intensity: Mapped[str | None] = mapped_column(String(10))

    assessment: Mapped[Assessment] = relationship(back_populates="answers")


class AssessmentResult(Base):
    __tablename__ = "assessment_results"

    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    urgency: Mapped[str] = mapped_column(String(10))
    reviewed: Mapped[bool] = mapped_column()
    rules_version: Mapped[str] = mapped_column(String(12))
    basis: Mapped[dict] = mapped_column(JSON)
