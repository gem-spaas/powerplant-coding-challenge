# -*- coding: utf-8 -*-
from abc import ABC, abstractmethod
from typing import Annotated, ClassVar, Literal

from pydantic import BaseModel, Field, PrivateAttr, RootModel, model_validator

from enums import PlantType

CO2_TONS_PER_FUEL_MWH = (
    0.3  # NOTE: 0.3 t CO2 per MWh of fuel burned (gas and kerosine).
)


class Fuels(BaseModel):
    """Prices are euro per MWh of fuel, not per MWh of electricity."""

    gas: float = Field(alias="gas(euro/MWh)", ge=0, allow_inf_nan=False)
    kerosine: float = Field(alias="kerosine(euro/MWh)", ge=0, allow_inf_nan=False)
    co2: float = Field(
        alias="co2(euro/ton)",
        ge=0,
        allow_inf_nan=False,
        description="Euro per ton of CO2, charged on fuel burned.",
    )
    wind: float = Field(alias="wind(%)", ge=0, le=100, allow_inf_nan=False)


class PowerPlant(BaseModel, ABC):
    name: str
    efficiency: float = Field(
        gt=0,
        allow_inf_nan=False,
        description="MWh of electricity from one MWh of fuel. Fuel cost per electrical MWh is price / efficiency.",
    )
    # Payload limits. `pmin` and `pmax` below are the limits once the plant is on.
    nameplate_pmin: float = Field(alias="pmin", ge=0, allow_inf_nan=False)
    nameplate_pmax: float = Field(alias="pmax", ge=0, allow_inf_nan=False)
    # Copied from the request's fuels. Wind properties read it; the others ignore it.
    _wind_percent: float = PrivateAttr(default=0.0)
    # Power the search assigns while this plant is on. Off stays at 0.
    _p: float = PrivateAttr(default=0.0)

    @model_validator(mode="after")
    def pmax_covers_pmin(self) -> PowerPlant:
        if self.nameplate_pmax < self.nameplate_pmin:
            raise ValueError("pmax must be greater than or equal to pmin")
        return self

    # 0. Make pmin and pmax computed properties to simplify the algorithm: for
    # non-wind plants, it's the same value. But for wind plants, pmin is the
    # original pmax times the wind percent, and pmax is the original pmax times
    # the wind percent. That way we can use `plant.pmin` and `plant.max` far
    # easily, without having to treat wind differently.
    @property
    def pmin(self) -> float:
        return self.nameplate_pmin

    @property
    def pmax(self) -> float:
        return self.nameplate_pmax

    @property
    def p(self) -> float:
        return self._p

    @p.setter
    def p(self, power: float) -> None:
        self._p = power

    co2_tons_per_fuel_mwh: ClassVar[float] = (
        0.0  # NOTE: See https://pydantic.dev/docs/validation/dev/concepts/models/#class-variables
    )

    @property
    def co2_tons_per_mwh(self) -> float:
        """Tons of CO2 per electrical MWh."""
        return self.co2_tons_per_fuel_mwh / self.efficiency

    @abstractmethod
    def fuel_cost(self, fuels: Fuels) -> float:
        """Euro per electrical MWh from the fuel itself."""

    def marginal_cost(self, fuels: Fuels) -> float:
        """Euro per electrical MWh.

        fuel_cost (euro/MWh) + co2_tons_per_mwh (t/MWh) * fuels.co2 (euro/t)
        """
        return self.fuel_cost(fuels=fuels) + self.co2_tons_per_mwh * fuels.co2


class GasFired(PowerPlant):
    type: Literal[PlantType.GAS_FIRED] = PlantType.GAS_FIRED
    co2_tons_per_fuel_mwh: ClassVar[float] = (
        CO2_TONS_PER_FUEL_MWH  # NOTE: See https://pydantic.dev/docs/validation/dev/concepts/models/#class-variables
    )

    def fuel_cost(self, fuels: Fuels) -> float:
        return fuels.gas / self.efficiency


class TurboJet(PowerPlant):
    type: Literal[PlantType.TURBO_JET] = PlantType.TURBO_JET
    co2_tons_per_fuel_mwh: ClassVar[float] = (
        CO2_TONS_PER_FUEL_MWH  # NOTE: See https://pydantic.dev/docs/validation/dev/concepts/models/#class-variables
    )

    def fuel_cost(self, fuels: Fuels) -> float:
        return fuels.kerosine / self.efficiency


class WindTurbine(PowerPlant):
    type: Literal[PlantType.WIND_TURBINE] = PlantType.WIND_TURBINE

    def fuel_cost(self, fuels: Fuels) -> float:
        return 0.0

    # 0. For wind plants, pmin is the original pmax times the wind percent,
    # and pmax is the original pmax times the wind percent.
    @property
    def pmin(self) -> float:
        """On means this block. The nameplate pmin is not the wind output."""
        return self.nameplate_pmax * self._wind_percent / 100

    @property
    def pmax(self) -> float:
        return self.nameplate_pmax * self._wind_percent / 100


Plant = Annotated[
    GasFired | TurboJet | WindTurbine,
    Field(discriminator="type"),
]


class Power(BaseModel):
    """Power delivered by one plant."""

    name: str
    p: float


class ProductionPlanRequest(BaseModel):
    load: float = Field(gt=0, allow_inf_nan=False)
    fuels: Fuels
    powerplants: list[Plant]

    @model_validator(mode="after")
    def share_the_wind(self) -> ProductionPlanRequest:
        for plant in self.powerplants:
            plant._wind_percent = self.fuels.wind
        return self


class ProductionPlanResponse(RootModel):
    """The example response is a JSON array. `root` is that array."""

    root: list[Power]
