from pydantic import BaseModel, Field


class Powerplant(BaseModel):
    name: str
    p: float = Field(ge=0)


Response = list[Powerplant]
