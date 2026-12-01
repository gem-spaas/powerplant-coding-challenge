# -*- coding: utf-8 -*-
import json

from models import GasFired


def test_payload3_matches_the_example(client, payload3, response3) -> None:
    response = client.post(url="/productionplan", json=payload3)
    assert response.status_code == 200
    assert response.json() == response3


def test_invalid_json_returns_the_parse_error(client) -> None:
    response = client.post(
        url="/productionplan",
        content=b"{",
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 400
    assert response.json()["error"]


def test_invalid_payload_returns_the_validation_error(client) -> None:
    response = client.post(url="/productionplan", json={"load": 1})
    assert response.status_code == 422
    assert response.json()["error"]


def test_get_is_not_allowed(client) -> None:
    response = client.get(url="/productionplan")
    assert response.status_code == 405
    assert response.headers["allow"] == "POST"


def test_health(client) -> None:
    response = client.get(url="/health")
    assert response.status_code == 200
    assert response.text == "ok"


def test_nan_and_infinity_are_rejected(client, fuels) -> None:
    prices = fuels.model_copy(update={"gas": 1, "kerosine": 1, "co2": 1})
    encoded = json.dumps(obj=prices.model_dump(by_alias=True)).encode()
    for raw in (b'{"load": NaN', b'{"load": Infinity'):
        body = raw + b', "fuels": ' + encoded + b', "powerplants": []}'
        response = client.post(
            url="/productionplan",
            content=body,
            headers={"content-type": "application/json"},
        )
        assert response.status_code == 422
        assert "load" in json.dumps(obj=response.json()["error"])


def test_unmet_load_returns_422_and_is_logged(client, fuels, powerplant_log) -> None:
    payload = {
        "load": 120,
        "fuels": fuels.model_copy(update={"gas": 10}).model_dump(by_alias=True),
        "powerplants": [
            GasFired(name="only", efficiency=0.5, pmin=80, pmax=100).model_dump(mode="json", by_alias=True),
            GasFired(name="next", efficiency=0.4, pmin=50, pmax=100).model_dump(mode="json", by_alias=True),
        ],
    }
    response = client.post(url="/productionplan", json=payload)
    assert response.status_code == 422
    assert response.json()["error"] == "could not meet the load, 20.0 MW left"
    assert "could not meet the load, 20.0 MW left" in powerplant_log.read_text(encoding="utf-8")
