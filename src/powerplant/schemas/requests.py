from typing import Literal

from pydantic import BaseModel, Field, model_validator
from typing_extensions import Self


class Fuels(BaseModel):
    gas: float = Field(alias="gas(euro/MWh)")
    kerosine: float = Field(alias="kerosine(euro/MWh)")
    co2: float = Field(alias="co2(euro/ton)")
    wind: int = Field(alias="wind(%)", ge=0, le=100)


class Powerplant(BaseModel):
    name: str
    type: Literal["gasfired", "turbojet", "windturbine"]
    efficiency: float = Field(ge=0, le=1)
    pmin: int = Field(ge=0)
    pmax: int = Field(ge=0)

    @model_validator(mode="after")
    def check_power(self) -> Self:
        if self.pmin > self.pmax:
            raise ValueError("Minimum power cannot be greater than maximum power")
        return self


class ProductionPlanRequest(BaseModel):
    load: int
    fuels: Fuels
    powerplants: list[Powerplant]


if __name__ == "__main__":
    import sys
    from pathlib import Path

    filename = sys.argv[2] if len(sys.argv) > 2 else "payload1.json"

    ROOT = Path(__file__).parent.parent.parent.parent
    DATA_PATH = ROOT / "example_payloads" / filename
    with open(DATA_PATH) as f:
        data = f.read()
    print(ProductionPlanRequest.model_validate_json(data))
