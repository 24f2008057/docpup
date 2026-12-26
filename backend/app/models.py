from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, SmallInteger, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Symptom(Base):
    __tablename__ = "symptoms"
    __table_args__ = (CheckConstraint("severity BETWEEN 1 AND 4", name="ck_symptom_severity"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    severity: Mapped[int] = mapped_column(SmallInteger, default=1)

    illness_links: Mapped[list["IllnessSymptom"]] = relationship(back_populates="symptom")


class Illness(Base):
    __tablename__ = "illnesses"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")
    is_reviewed: Mapped[bool] = mapped_column(default=False)

    symptom_links: Mapped[list["IllnessSymptom"]] = relationship(
        back_populates="illness", cascade="all, delete-orphan"
    )


class IllnessSymptom(Base):
    __tablename__ = "illness_symptoms"
    __table_args__ = (CheckConstraint("weight BETWEEN 0 AND 1", name="ck_weight_range"),)

    illness_id: Mapped[int] = mapped_column(ForeignKey("illnesses.id"), primary_key=True)
    symptom_id: Mapped[int] = mapped_column(ForeignKey("symptoms.id"), primary_key=True)
    weight: Mapped[float] = mapped_column(Float)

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
    )

    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id"), primary_key=True)
    symptom_id: Mapped[int] = mapped_column(ForeignKey("symptoms.id"), primary_key=True)
    answer: Mapped[str] = mapped_column(String(6))
    # True for symptoms the patient picked up front, False for ones the app asked about
    from_patient: Mapped[bool] = mapped_column(default=False)

    assessment: Mapped[Assessment] = relationship(back_populates="answers")