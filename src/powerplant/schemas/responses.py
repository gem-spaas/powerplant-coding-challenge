from pydantic import BaseModel, Field, model_validator
from typing_extensions import Self


class ProducedPower(BaseModel):
    name: str
    p: float = Field(ge=0)

    @model_validator(mode="after")
    def check_power(self) -> Self:
        if round(self.p * 10) != self.p * 10:
            raise ValueError("Power must be a multiple of 0.1")
        return self


ProductionPlanResponse = list[ProducedPower]
