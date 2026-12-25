from sqlalchemy import CheckConstraint, Float, ForeignKey, SmallInteger, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Symptom(Base):
    __tablename__ = "symptoms"
    __table_args__ = (CheckConstraint("severity BETWEEN 1 AND 4", name="ck_symptom_severity"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    # 1 mild, 2 moderate, 3 serious, 4 emergency (red flag)
    severity: Mapped[int] = mapped_column(SmallInteger, default=1)

    illness_links: Mapped[list["IllnessSymptom"]] = relationship(back_populates="symptom")


class Illness(Base):
    __tablename__ = "illnesses"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")
    # Only doctor-reviewed illnesses should be used for real patients
    is_reviewed: Mapped[bool] = mapped_column(default=False)

    symptom_links: Mapped[list["IllnessSymptom"]] = relationship(
        back_populates="illness", cascade="all, delete-orphan"
    )


class IllnessSymptom(Base):
    __tablename__ = "illness_symptoms"
    __table_args__ = (CheckConstraint("weight BETWEEN 0 AND 1", name="ck_weight_range"),)

    illness_id: Mapped[int] = mapped_column(ForeignKey("illnesses.id"), primary_key=True)
    symptom_id: Mapped[int] = mapped_column(ForeignKey("symptoms.id"), primary_key=True)
    # Chance that a patient with this illness has this symptom; the scoring step uses it
    weight: Mapped[float] = mapped_column(Float)

    illness: Mapped[Illness] = relationship(back_populates="symptom_links")
    symptom: Mapped[Symptom] = relationship(back_populates="illness_links")