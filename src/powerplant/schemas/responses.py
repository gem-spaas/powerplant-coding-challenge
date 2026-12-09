from pydantic import BaseModel, Field


class ProducedPower(BaseModel):
    name: str
    p: float = Field(ge=0)


ProductionPlanResponse = list[ProducedPower]
