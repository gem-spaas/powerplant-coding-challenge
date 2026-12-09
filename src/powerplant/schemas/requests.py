from pydantic import BaseModel, Field


class Fuels(BaseModel):
    gas: float = Field(alias="gas(euro/MWh)")
    kerosine: float = Field(alias="kerosine(euro/MWh)")
    co2: float = Field(alias="co2(euro/ton)")
    wind: int = Field(alias="wind(%)", ge=0, le=100)


class Powerplant(BaseModel):
    name: str
    type: str
    efficiency: float = Field(ge=0, le=1)
    pmin: int
    pmax: int


class PayloadRequest(BaseModel):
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
    print(PayloadRequest.model_validate_json(data))