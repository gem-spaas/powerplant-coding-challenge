# -*- coding: utf-8 -*-
import pytest

from enums import PlantType


def test_payload_strings_are_plant_types() -> None:
    assert PlantType("gasfired") is PlantType.GAS_FIRED
    assert PlantType("turbojet") is PlantType.TURBO_JET
    assert PlantType("windturbine") is PlantType.WIND_TURBINE


def test_unknown_string_is_not_a_plant_type() -> None:
    with pytest.raises(ValueError):
        PlantType("coal")
