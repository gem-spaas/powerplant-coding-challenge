# -*- coding: utf-8 -*-
"""Direct tests for compute_unit_commitment.

A committed plant produces between its on-bounds. Wind is off, or on at
pmax * wind%. The plan meets the load at the lowest fuel-plus-CO2 cost.
An impossible load raises ValueError.
"""

import pytest

from main import compute_unit_commitment
from models import GasFired, ProductionPlanRequest, TurboJet, WindTurbine


def test_payload3_matches_the_example(payload3, response3) -> None:
    # 60% wind is 90 + 21.6. The other 798.4 needs both big gas units.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest.model_validate(obj=payload3)
    ).model_dump()
    assert plan == response3
    assert sum(item["p"] for item in plan) == 910


def test_payload1_uses_wind_then_the_earlier_big_gas_plant(payload1) -> None:
    # 60% wind is 90 + 21.6. The other 368.4 fits in one big unit.
    # The two big units cost the same, so the earlier one runs.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest.model_validate(obj=payload1)
    ).model_dump()
    assert plan == [
        {"name": "windpark1", "p": 90.0},
        {"name": "windpark2", "p": 21.6},
        {"name": "gasfiredbig1", "p": 368.4},
        {"name": "gasfiredbig2", "p": 0.0},
        {"name": "gasfiredsomewhatsmaller", "p": 0.0},
        {"name": "tj1", "p": 0.0},
    ]


def test_payload2_leaves_wind_off_at_zero_percent(payload2) -> None:
    # Wind is 0%, so a wind park generates nothing. 480 MW needs a second
    # big unit at its minimum of 100. The earlier unit takes the other 380.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest.model_validate(obj=payload2)
    ).model_dump()
    assert plan == [
        {"name": "windpark1", "p": 0.0},
        {"name": "windpark2", "p": 0.0},
        {"name": "gasfiredbig1", "p": 380.0},
        {"name": "gasfiredbig2", "p": 100.0},
        {"name": "gasfiredsomewhatsmaller", "p": 0.0},
        {"name": "tj1", "p": 0.0},
    ]


def test_wind_block_that_equals_the_load_is_fully_used(fuels) -> None:
    # 25% of 4 MW is 1 MW. On means 1, not the nameplate and not zero.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=1,
            fuels=fuels.model_copy(update={"wind": 25}),
            powerplants=[WindTurbine(name="windpark", efficiency=1, pmin=0, pmax=4)],
        )
    )
    assert plan.model_dump() == [{"name": "windpark", "p": 1.0}]


def test_wind_covers_the_load_and_gas_stays_off(fuels) -> None:
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=50,
            fuels=fuels.model_copy(update={"wind": 100}),
            powerplants=[
                WindTurbine(name="windpark", efficiency=1, pmin=0, pmax=50),
                GasFired(name="gas", efficiency=0.5, pmin=0, pmax=100),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "windpark", "p": 50.0},
        {"name": "gas", "p": 0.0},
    ]


def test_wind_fraction_is_fixed_and_gas_takes_the_rest(fuels) -> None:
    # 60% of 36 MW is 21.6. The turbine cannot be turned up to 28.4.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=50,
            fuels=fuels.model_copy(update={"wind": 60}),
            powerplants=[
                WindTurbine(name="windpark", efficiency=1, pmin=0, pmax=36),
                GasFired(name="gas", efficiency=0.5, pmin=0, pmax=100),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "windpark", "p": 21.6},
        {"name": "gas", "p": 28.4},
    ]


def test_wind_stays_at_the_available_megawatts_when_the_load_is_higher(fuels) -> None:
    # 10% of 100 MW is 10. The other 90 is gas, not extra wind.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=100,
            fuels=fuels.model_copy(update={"wind": 10}),
            powerplants=[
                WindTurbine(name="windpark", efficiency=1, pmin=0, pmax=100),
                GasFired(name="gas", efficiency=0.5, pmin=0, pmax=200),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "windpark", "p": 10.0},
        {"name": "gas", "p": 90.0},
    ]


def test_zero_percent_wind_does_not_generate(fuels) -> None:
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=50,
            fuels=fuels,
            powerplants=[
                WindTurbine(name="windpark", efficiency=1, pmin=0, pmax=100),
                GasFired(name="gas", efficiency=0.5, pmin=0, pmax=80),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "windpark", "p": 0.0},
        {"name": "gas", "p": 50.0},
    ]


def test_wind_block_above_the_load_stays_off(fuels) -> None:
    # Wind on is 150 and cannot be turned down. Gas takes the 100.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=100,
            fuels=fuels.model_copy(update={"wind": 100}),
            powerplants=[
                GasFired(name="gas", efficiency=0.5, pmin=0, pmax=200),
                WindTurbine(name="windpark", efficiency=1, pmin=0, pmax=150),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "windpark", "p": 0.0},
        {"name": "gas", "p": 100.0},
    ]


def test_wind_efficiency_does_not_change_its_output_or_its_cost(fuels) -> None:
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=30,
            fuels=fuels.model_copy(update={"wind": 100}),
            powerplants=[
                WindTurbine(name="windpark", efficiency=0.01, pmin=0, pmax=10),
                GasFired(name="gas", efficiency=0.5, pmin=0, pmax=100),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "windpark", "p": 10.0},
        {"name": "gas", "p": 20.0},
    ]


def test_one_wind_block_fits_and_the_larger_block_stays_off(fuels) -> None:
    # 80 + gas minimum 15 is already over 90. 30 + gas at 60 hits the load.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=90,
            fuels=fuels.model_copy(update={"wind": 100}),
            powerplants=[
                WindTurbine(name="large", efficiency=1, pmin=0, pmax=80),
                WindTurbine(name="small", efficiency=1, pmin=0, pmax=30),
                GasFired(name="gas", efficiency=0.5, pmin=15, pmax=200),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "large", "p": 0.0},
        {"name": "small", "p": 30.0},
        {"name": "gas", "p": 60.0},
    ]


def test_wind_does_not_force_a_dear_plant_when_leaving_it_off_is_cheaper(fuels) -> None:
    # Wind on is 60, then only the dear plant can take the other 40 (cost 4000).
    # The mid plant alone at 100 costs 2000.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=100,
            fuels=fuels.model_copy(update={"wind": 100}),
            powerplants=[
                WindTurbine(name="windpark", efficiency=1, pmin=0, pmax=60),
                GasFired(name="mid", efficiency=0.3, pmin=50, pmax=100),
                GasFired(name="dear", efficiency=0.06, pmin=0, pmax=100),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "windpark", "p": 0.0},
        {"name": "mid", "p": 100.0},
        {"name": "dear", "p": 0.0},
    ]


def test_high_pmin_leaves_the_cheap_plant_off(fuels) -> None:
    # Cheap at 40–50 leaves 10–20 MW, and mid cannot start below 30.
    # Mid alone at 60 is the only plan. Its cost is 20 €/MWh.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=60,
            fuels=fuels,
            powerplants=[
                GasFired(name="cheap", efficiency=0.6, pmin=40, pmax=50),
                GasFired(name="mid", efficiency=0.3, pmin=30, pmax=100),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "cheap", "p": 0.0},
        {"name": "mid", "p": 60.0},
    ]


def test_cheap_plant_backs_down_so_the_next_plant_can_start(fuels) -> None:
    # Cheap stops at 80, so dear has to start at 30. Cheap then takes 70.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=100,
            fuels=fuels,
            powerplants=[
                GasFired(name="cheap", efficiency=0.8, pmin=0, pmax=80),
                GasFired(name="dear", efficiency=0.4, pmin=30, pmax=50),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "cheap", "p": 70.0},
        {"name": "dear", "p": 30.0},
    ]


def test_equal_plants_give_the_load_to_the_earlier_one(fuels) -> None:
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=40,
            fuels=fuels,
            powerplants=[
                GasFired(name="earlier", efficiency=0.5, pmin=0, pmax=100),
                GasFired(name="later", efficiency=0.5, pmin=0, pmax=100),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "earlier", "p": 40.0},
        {"name": "later", "p": 0.0},
    ]


def test_response_is_ordered_by_cost(fuels) -> None:
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=10,
            fuels=fuels,
            powerplants=[
                GasFired(name="dear", efficiency=0.3, pmin=0, pmax=100),
                GasFired(name="cheap", efficiency=0.9, pmin=0, pmax=100),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "cheap", "p": 10.0},
        {"name": "dear", "p": 0.0},
    ]


def test_co2_price_puts_the_gas_plant_ahead_of_the_turbojet(fuels) -> None:
    # At 300 €/ton, gas costs 240 €/MWh and the turbojet costs 262.5 €/MWh.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=10,
            fuels=fuels.model_copy(update={"gas": 30, "kerosine": 15, "co2": 300}),
            powerplants=[
                GasFired(name="gas", efficiency=0.5, pmin=0, pmax=50),
                TurboJet(name="jet", efficiency=0.4, pmin=0, pmax=50),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "gas", "p": 10.0},
        {"name": "jet", "p": 0.0},
    ]


def test_without_co2_the_turbojet_is_cheaper(fuels) -> None:
    # Gas costs 60 €/MWh. The turbojet costs 37.5 €/MWh.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=10,
            fuels=fuels.model_copy(update={"gas": 30, "kerosine": 15, "co2": 0}),
            powerplants=[
                GasFired(name="gas", efficiency=0.5, pmin=0, pmax=50),
                TurboJet(name="jet", efficiency=0.4, pmin=0, pmax=50),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "jet", "p": 10.0},
        {"name": "gas", "p": 0.0},
    ]


def test_empty_fleet_cannot_meet_a_positive_load(fuels) -> None:
    with pytest.raises(ValueError) as exc_info:
        compute_unit_commitment(
            production_plan_request=ProductionPlanRequest(load=5, fuels=fuels, powerplants=[])
        )
    assert str(exc_info.value) == "could not meet the load, 5.0 MW left"


def test_fleet_pmax_shortfall(fuels) -> None:
    with pytest.raises(ValueError) as exc_info:
        compute_unit_commitment(
            production_plan_request=ProductionPlanRequest(
                load=55,
                fuels=fuels,
                powerplants=[GasFired(name="only", efficiency=0.5, pmin=0, pmax=40)],
            )
        )
    assert str(exc_info.value) == "could not meet the load, 15.0 MW left"


def test_zero_wind_is_not_available_power(fuels) -> None:
    # The park's nameplate is 100 MW. At 0% wind none of it is available.
    with pytest.raises(ValueError) as exc_info:
        compute_unit_commitment(
            production_plan_request=ProductionPlanRequest(
                load=50,
                fuels=fuels,
                powerplants=[
                    WindTurbine(name="windpark", efficiency=1, pmin=0, pmax=100),
                    GasFired(name="gas", efficiency=0.5, pmin=0, pmax=30),
                ],
            )
        )
    assert str(exc_info.value) == "could not meet the load, 20.0 MW left"


def test_no_plant_can_start_below_its_minimum(fuels) -> None:
    with pytest.raises(ValueError) as exc_info:
        compute_unit_commitment(
            production_plan_request=ProductionPlanRequest(
                load=10,
                fuels=fuels,
                powerplants=[
                    GasFired(name="a", efficiency=0.5, pmin=40, pmax=100),
                    GasFired(name="b", efficiency=0.4, pmin=50, pmax=80),
                ],
            )
        )
    assert str(exc_info.value) == "could not meet the load, 10.0 MW left"


def test_hole_between_two_ranges_is_unmet_load(fuels) -> None:
    # 0–10 and 100–110 cannot make 50. The most that fits under the load is 10.
    with pytest.raises(ValueError) as exc_info:
        compute_unit_commitment(
            production_plan_request=ProductionPlanRequest(
                load=50,
                fuels=fuels,
                powerplants=[
                    GasFired(name="small", efficiency=0.5, pmin=0, pmax=10),
                    GasFired(name="big", efficiency=0.5, pmin=100, pmax=110),
                ],
            )
        )
    assert str(exc_info.value) == "could not meet the load, 40.0 MW left"


def test_a_fraction_of_a_tenth_stays_and_the_plan_still_sums_to_the_load(fuels) -> None:
    # 25% of 1 MW is 0.25. Wind stays there. Gas takes the other 0.25.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=0.5,
            fuels=fuels.model_copy(update={"wind": 25}),
            powerplants=[
                WindTurbine(name="windpark", efficiency=1, pmin=0, pmax=1),
                GasFired(name="gas", efficiency=0.5, pmin=0, pmax=1),
            ],
        )
    ).model_dump()
    assert plan == [
        {"name": "windpark", "p": 0.25},
        {"name": "gas", "p": 0.25},
    ]
    assert sum(item["p"] for item in plan) == 0.5


def test_one_tenth_over_pmax_starts_the_next_plant_at_pmin(fuels) -> None:
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=100.1,
            fuels=fuels,
            powerplants=[
                GasFired(name="cheap", efficiency=0.8, pmin=0, pmax=100),
                GasFired(name="dear", efficiency=0.4, pmin=10, pmax=50),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "cheap", "p": 90.1},
        {"name": "dear", "p": 10.0},
    ]


def test_backdown_continues_past_a_plant_that_cannot_move(fuels) -> None:
    # Cheap can give power up. Mid is already at its only allowed output.
    # The last minimum sits on the dearest plant.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=150,
            fuels=fuels,
            powerplants=[
                GasFired(name="cheap", efficiency=0.9, pmin=10, pmax=100),
                GasFired(name="mid", efficiency=0.5, pmin=40, pmax=40),
                GasFired(name="dear", efficiency=0.3, pmin=30, pmax=100),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "cheap", "p": 80.0},
        {"name": "mid", "p": 40.0},
        {"name": "dear", "p": 30.0},
    ]


def test_equal_plants_fill_the_earlier_one_to_pmax(fuels) -> None:
    # Each plant alone stops at 30. The extra 20 goes to the earlier plant.
    plan = compute_unit_commitment(
        production_plan_request=ProductionPlanRequest(
            load=40,
            fuels=fuels,
            powerplants=[
                GasFired(name="earlier", efficiency=0.5, pmin=10, pmax=30),
                GasFired(name="later", efficiency=0.5, pmin=10, pmax=30),
            ],
        )
    )
    assert plan.model_dump() == [
        {"name": "earlier", "p": 30.0},
        {"name": "later", "p": 10.0},
    ]


def test_unmet_load_names_the_shortfall(fuels) -> None:
    # 80–100 plus 50–100 cannot make 120. The most that fits is 100.
    with pytest.raises(ValueError) as exc_info:
        compute_unit_commitment(
            production_plan_request=ProductionPlanRequest(
                load=120,
                fuels=fuels,
                powerplants=[
                    GasFired(name="only", efficiency=0.5, pmin=80, pmax=100),
                    GasFired(name="next", efficiency=0.4, pmin=50, pmax=100),
                ],
            )
        )
    assert str(exc_info.value) == "could not meet the load, 20.0 MW left"
