from pathlib import Path

import pytest
from pydantic import TypeAdapter

from powerplant.production_planner import ProductionPlanner
from powerplant.schemas import ProductionPlanRequest, ProductionPlanResponse
from powerplant.schemas.domain import GasPlant, KerosinePlant, WindPlant

EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "example_payloads"


@pytest.fixture
def production_planner():
    return ProductionPlanner()


@pytest.mark.parametrize(
    "payload_file, response_file", [("payload3.json", "response3.json")]
)
def test_calculate_plan(production_planner, payload_file, response_file):
    payload = ProductionPlanRequest.model_validate_json(
        (EXAMPLES_DIR / payload_file).read_text()
    )
    expected_response = TypeAdapter(ProductionPlanResponse).validate_json(
        (EXAMPLES_DIR / response_file).read_text()
    )

    response = production_planner.calculate_plan(payload)
    assert response == (expected_response)


def test_calculate_plan_with_insufficient_power(production_planner):
    payload = ProductionPlanRequest.model_validate_json(
        (EXAMPLES_DIR / "payload3.json").read_text()
    )
    for plant in payload.powerplants:
        plant.pmin, plant.pmax = 0, 0

    with pytest.raises(
        ValueError, match="Not enough power available to meet the required load"
    ):
        production_planner.calculate_plan(payload)


def test_get_domain_powerplants(production_planner):
    payload = ProductionPlanRequest.model_validate_json(
        (EXAMPLES_DIR / "payload3.json").read_text()
    )
    domain_powerplants = production_planner._get_domain_powerplants(
        payload.fuels, payload.powerplants
    )

    assert all(
        type(plant) in (GasPlant, KerosinePlant, WindPlant)
        for plant in domain_powerplants
    )
    assert all(hasattr(plant, "production_cost") for plant in domain_powerplants)
    assert all(hasattr(plant, "available_power") for plant in domain_powerplants)


def test_merit_order(production_planner):
    payload = ProductionPlanRequest.model_validate_json(
        (EXAMPLES_DIR / "payload3.json").read_text()
    )
    domain_powerplants = production_planner._get_domain_powerplants(
        payload.fuels, payload.powerplants
    )
    merit_order = production_planner._get_merit_order(domain_powerplants)

    assert all(
        merit_order[i].production_cost <= merit_order[i + 1].production_cost
        for i in range(len(merit_order) - 1)
    )
