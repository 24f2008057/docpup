from pydantic import BaseModel, ConfigDict


class SymptomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    severity: int