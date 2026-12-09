import json
from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from powerplant.schemas import ProductionPlanRequest, ProductionPlanResponse

EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "example_payloads"


@pytest.mark.parametrize("path", sorted(EXAMPLES_DIR.glob("payload*.json")))
def test_payload_request_schema(path: Path):
    ProductionPlanRequest.model_validate_json(path.read_text())


def test_payload_request_schema_invalid_wind():
    payload = json.loads((EXAMPLES_DIR / "payload3.json").read_text())
    payload["fuels"]["wind(%)"] = 120
    with pytest.raises(ValidationError):
        ProductionPlanRequest.model_validate(payload)


def test_payload_request_schema_invalid_efficiency():
    payload = json.loads((EXAMPLES_DIR / "payload3.json").read_text())
    payload["powerplants"][0]["efficiency"] = 1.5
    with pytest.raises(ValidationError):
        ProductionPlanRequest.model_validate(payload)


@pytest.mark.parametrize(
    "power_plan",
    [
        {
            "name": "plan1",
            "type": "gasfired",
            "efficiency": 0.5,
            "pmin": -1,
            "pmax": 10,
        },
        {
            "name": "plan2",
            "type": "gasfired",
            "efficiency": 0.5,
            "pmin": 1,
            "pmax": -10,
        },
        {
            "name": "plan3",
            "type": "gasfired",
            "efficiency": 0.5,
            "pmin": 25,
            "pmax": 10,
        },
    ],
)
def test_payload_request_schema_invalid_power(power_plan):
    with pytest.raises(ValidationError):
        ProductionPlanRequest.model_validate(power_plan)


@pytest.mark.parametrize("path", sorted(EXAMPLES_DIR.glob("response*.json")))
def test_response_schema(path: Path):
    TypeAdapter(ProductionPlanResponse).validate_json(path.read_text())


def test_response_schema_invalid_power_sign():
    response = json.loads((EXAMPLES_DIR / "response3.json").read_text())
    response[0]["p"] = -10
    with pytest.raises(ValidationError):
        TypeAdapter(ProductionPlanResponse).validate_python(response)


def test_response_schema_invalid_power_multiple():
    response = json.loads((EXAMPLES_DIR / "response3.json").read_text())
    response[0]["p"] = 5.43
    with pytest.raises(ValidationError):
        TypeAdapter(ProductionPlanResponse).validate_python(response)
