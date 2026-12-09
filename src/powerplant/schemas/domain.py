from abc import abstractmethod
from dataclasses import dataclass
from typing import ClassVar


@dataclass(repr=False)
class PowerplantDomain:
    name: str
    efficiency: float
    pmin: int
    pmax: int

    @property
    @abstractmethod
    def production_cost(self) -> float:
        pass

    @property
    def available_power(self) -> int:
        return self.pmax

    def __repr__(self):
        return f"{self.__class__.__name__}(name='{self.name}', efficiency={self.efficiency}, cost={self.production_cost:.2f}, pmin={self.pmin}, pmax={self.available_power})"


@dataclass(repr=False)
class GasPlant(PowerplantDomain):
    CO2_emission: ClassVar[float] = 0.3

    gas_cost: float
    co2_cost: float

    @property
    def production_cost(self):
        return self.gas_cost / self.efficiency + self.CO2_emission * self.co2_cost


@dataclass(repr=False)
class KerosinePlant(PowerplantDomain):
    kerosine_cost: float

    @property
    def production_cost(self):
        return self.kerosine_cost / self.efficiency


@dataclass(repr=False)
class WindPlant(PowerplantDomain):
    wind_factor: float

    @property
    def production_cost(self):
        return 0.0

    @property
    def available_power(self):
        return self.pmax * self.wind_factor / 100


@dataclass
class ProducedPowerDomain:
    name: str
    power: float
