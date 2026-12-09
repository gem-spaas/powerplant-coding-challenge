import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from powerplant.server import app

client = TestClient(app)

EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "example_payloads"


@pytest.mark.parametrize(
    "payload_file, response_file", [("payload3.json", "response3.json")]
)
def test_powerplant(payload_file: str, response_file: str):
    payload = json.loads((EXAMPLES_DIR / payload_file).read_text())
    expected_response = json.loads((EXAMPLES_DIR / response_file).read_text())
    response = client.post(
        "/productionplan",
        json=payload,
    )
    assert response.status_code == 200
    assert response.json() == expected_response


def test_powerplant_invalid_payload():
    response = client.post(
        "/productionplan",
        json={"invalid": "payload"},
    )
    assert response.status_code == 422


def test_powerplant_invalid_plan():
    payload = json.loads((EXAMPLES_DIR / "payload3.json").read_text())
    for plant in payload["powerplants"]:
        plant["pmin"] = 0
        plant["pmax"] = 10

    response = client.post(
        "/productionplan",
        json=payload,
    )
    assert response.status_code == 400
    assert response.json() == {
        "detail": "Not enough power available to meet the required load"
    }


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
