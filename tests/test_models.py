# -*- coding: utf-8 -*-
import pytest
from pydantic import ValidationError

from models import ProductionPlanRequest


def test_unknown_plant_type_is_rejected(payload3) -> None:
    payload3["powerplants"][0]["type"] = "coal"
    with pytest.raises(ValidationError) as exc_info:
        ProductionPlanRequest.model_validate(obj=payload3)
    assert "coal" in str(exc_info.value)


def test_pmax_below_pmin_is_rejected(payload3) -> None:
    payload3["powerplants"][0]["pmin"] = 100
    payload3["powerplants"][0]["pmax"] = 50
    with pytest.raises(ValidationError) as exc_info:
        ProductionPlanRequest.model_validate(obj=payload3)
    assert "pmax" in str(exc_info.value)
