import json
from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from powerplant.schemas import PayloadRequest, Response

EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "example_payloads"


@pytest.mark.parametrize("path", sorted(EXAMPLES_DIR.glob("payload*.json")))
def test_payload_request_schema(path: Path):
    PayloadRequest.model_validate_json(path.read_text())


def test_payload_request_schema_invalid_wind():
    payload = json.loads((EXAMPLES_DIR / "payload3.json").read_text())
    payload["fuels"]["wind(%)"] = 120
    with pytest.raises(ValidationError):
        PayloadRequest.model_validate(payload)


def test_payload_request_schema_invalid_efficiency():
    payload = json.loads((EXAMPLES_DIR / "payload3.json").read_text())
    payload["powerplants"][0]["efficiency"] = 1.5
    with pytest.raises(ValidationError):
        PayloadRequest.model_validate(payload)


@pytest.mark.parametrize("path", sorted(EXAMPLES_DIR.glob("response*.json")))
def test_response_schema(path: Path):
    TypeAdapter(Response).validate_json(path.read_text())


def test_response_schema_invalid():
    response = json.loads((EXAMPLES_DIR / "response3.json").read_text())
    response[0]["p"] = -10
    with pytest.raises(ValidationError):
        TypeAdapter(Response).validate_python(response)
