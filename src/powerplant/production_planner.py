from .schemas.domain import GasPlant, KerosinePlant, ProducedPowerDomain, WindPlant
from .schemas.requests import Fuels, Powerplant, ProductionPlanRequest
from .schemas.responses import ProducedPower, ProductionPlanResponse


class ProductionPlanner:
    pass

    def _get_domain_powerplants(
        self, fuels: Fuels, powerplants: list[Powerplant]
    ) -> list[GasPlant | KerosinePlant | WindPlant]:
        powerplants_list = []
        for plant in powerplants:
            if plant.type == "gasfired":
                powerplants_list.append(
                    GasPlant(
                        name=plant.name,
                        efficiency=plant.efficiency,
                        pmin=plant.pmin,
                        pmax=plant.pmax,
                        gas_cost=fuels.gas,
                        co2_cost=fuels.co2,
                    )
                )
            elif plant.type == "turbojet":
                powerplants_list.append(
                    KerosinePlant(
                        name=plant.name,
                        efficiency=plant.efficiency,
                        pmin=plant.pmin,
                        pmax=plant.pmax,
                        kerosine_cost=fuels.kerosine,
                    )
                )
            elif plant.type == "windturbine":
                powerplants_list.append(
                    WindPlant(
                        name=plant.name,
                        efficiency=plant.efficiency,
                        pmin=plant.pmin,
                        pmax=plant.pmax,
                        wind_factor=fuels.wind,
                    )
                )
        return powerplants_list

    def _get_merit_order(
        self, powerplants: list[GasPlant | KerosinePlant | WindPlant]
    ) -> list[GasPlant | KerosinePlant | WindPlant]:
        return sorted(
            powerplants,
            key=lambda p: (p.production_cost, -p.available_power),
        )

    def calculate_plan(
        self, production_plan_request: ProductionPlanRequest
    ) -> ProductionPlanResponse:
        energy_required = float(production_plan_request.load)

        powerplants = self._get_domain_powerplants(
            production_plan_request.fuels, production_plan_request.powerplants
        )
        powerplants = self._get_merit_order(powerplants)

        produced_plan: list[ProducedPowerDomain] = []
        for plant, next_plant in zip(powerplants, powerplants[1:] + [None]):
            if energy_required <= 0:
                produced_plan.append(ProducedPowerDomain(plant.name, 0.0))
                continue

            power = min(energy_required, plant.available_power)

            if power <= 0 or power < plant.pmin:
                produced_plan.append(ProducedPowerDomain(plant.name, 0.0))
                continue

            if next_plant is not None:
                remaining = energy_required - power

                if 0 < remaining < next_plant.pmin:
                    adjusted_power = energy_required - next_plant.pmin

                    if adjusted_power >= plant.pmin:
                        power = adjusted_power

            power = round(power, 1)
            produced_plan.append(ProducedPowerDomain(plant.name, power))
            energy_required -= power

        if energy_required > 0:
            raise ValueError("Not enough power available to meet the required load")

        return [
            ProducedPower(name=plant.name, p=plant.power) for plant in produced_plan
        ]
