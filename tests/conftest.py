# -*- coding: utf-8 -*-
import json
from pathlib import Path
from typing import Any

import pytest
from starlette.testclient import TestClient

from main import app
from models import Fuels

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "example_payloads"


@pytest.fixture
def payload1() -> dict[str, Any]:
    loaded = json.loads(s=(EXAMPLES / "payload1.json").read_text())
    if not isinstance(loaded, dict):
        raise TypeError("payload1.json")
    return loaded


@pytest.fixture
def payload2() -> dict[str, Any]:
    loaded = json.loads(s=(EXAMPLES / "payload2.json").read_text())
    if not isinstance(loaded, dict):
        raise TypeError("payload2.json")
    return loaded


@pytest.fixture
def payload3() -> dict[str, Any]:
    loaded = json.loads(s=(EXAMPLES / "payload3.json").read_text())
    if not isinstance(loaded, dict):
        raise TypeError("payload3.json")
    return loaded


@pytest.fixture
def response3() -> list[dict[str, Any]]:
    loaded = json.loads(s=(EXAMPLES / "response3.json").read_text())
    if not isinstance(loaded, list):
        raise TypeError("response3.json")
    return loaded


@pytest.fixture
def fuels() -> Fuels:
    return Fuels.model_validate(
        obj={
            "gas(euro/MWh)": 6,
            "kerosine(euro/MWh)": 50,
            "co2(euro/ton)": 0,
            "wind(%)": 0,
        }
    )


@pytest.fixture
def client():
    with TestClient(app=app) as test_client:
        yield test_client


@pytest.fixture
def powerplant_log() -> Path:
    return ROOT / "logs" / "powerplant.log"
