from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SymptomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    severity: int


class SymptomDetail(BaseModel):
    symptom_id: int
    duration: Literal["today", "1_3_days", "4_7_days", "over_week"] | None = None
    intensity: Literal["mild", "moderate", "severe"] | None = None


class AssessmentCreate(BaseModel):
    symptom_ids: list[int] = Field(min_length=1, max_length=50)
    details: list[SymptomDetail] = Field(default_factory=list, max_length=50)


class AnswerIn(BaseModel):
    symptom_id: int
    answer: Literal["yes", "no", "unsure"]


class QuestionOut(BaseModel):
    symptom_id: int
    text: str


class ProgressOut(BaseModel):
    answered: int
    max: int


class AssessmentState(BaseModel):
    assessment_id: int
    status: Literal["asking", "done"]
    emergency: bool
    question: QuestionOut | None
    progress: ProgressOut


class LikelyOut(BaseModel):
    name: str


class ResultOut(BaseModel):
    urgency: Literal["self_care", "few_days", "same_day", "emergency"]
    reviewed: bool
    likely: list[LikelyOut]