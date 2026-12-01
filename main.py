# -*- coding: utf-8 -*-
import contextlib
import itertools
import json
import logging
import logging.config
import math
import pathlib

import yaml
from pydantic import ValidationError
from starlette.applications import Starlette
from starlette.endpoints import HTTPEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, PlainTextResponse
from starlette.routing import Route

from models import Power, PowerPlant, ProductionPlanRequest, ProductionPlanResponse

logger = logging.getLogger(__name__)


def load_logger_config(filepath: pathlib.Path) -> None:
    with filepath.open(mode="r", encoding="utf-8") as config_file:
        config = yaml.safe_load(config_file.read())
        logging.config.dictConfig(config)


def json_ready(value):
    if isinstance(value, float) and not math.isfinite(value):
        # A rejected NaN or Infinity is copied into the validation error.
        # JSONResponse refuses those floats, so the 422 would become a 500.
        return str(value)
    if isinstance(value, dict):
        return {key: json_ready(value=item) for key, item in value.items()}
    if isinstance(value, list):
        return [json_ready(value=item) for item in value]
    return value


def compute_unit_commitment(
    production_plan_request: ProductionPlanRequest,
) -> ProductionPlanResponse:
    # 1. Sort plants by least marginal cost
    plants = sorted(
        production_plan_request.powerplants,
        key=lambda plant: plant.marginal_cost(fuels=production_plan_request.fuels),
    )

    # 2. Initialize the "cursor"
    cursor: tuple[PowerPlant, ...] | None = None
    cursor_cost: float | None = None

    largest_at_or_under_load = 0

    # 3. Generate turned-on-plant combinations. Each one has its own plants.
    combos = (
        tuple(plant.model_copy() for plant in shared)
        for count in range(1, len(plants) + 1)
        for shared in itertools.combinations(iterable=plants, r=count)
    )
    for combo in combos:
        # 4. Compute combination pmin and pmax and "activate" the plant
        combination_pmin, combination_pmax = 0, 0
        for plant in combo:
            combination_pmin += plant.pmin
            combination_pmax += plant.pmax
            plant.p = plant.pmin

        if combination_pmin <= production_plan_request.load:
            largest_at_or_under_load = max(
                largest_at_or_under_load,
                min(combination_pmax, production_plan_request.load)
            )

        # 5. Skip if combination incompatible with requested load
        if (combination_pmin > production_plan_request.load) or (combination_pmax < production_plan_request.load):
            continue

        # 6. Initialize starting power and error
        error = production_plan_request.load - combination_pmin

        # 7. For each plant...
        for plant in combo:
            if error == 0:
                break
            increase = min(plant.pmax - plant.pmin, error)
            # ... increase the power and reduce the error
            plant.p += increase
            error -= increase

        # 8. Compute the cost of the combination.
        cost = sum(plant.p * plant.marginal_cost(fuels=production_plan_request.fuels) for plant in combo)
        if cursor_cost is None or cost < cursor_cost:
            cursor = combo
            cursor_cost = cost

    if cursor is None:
        missing = production_plan_request.load - largest_at_or_under_load
        raise ValueError(f"could not meet the load, {missing:.1f} MW left")

    delivered = {} if cursor is None else {plant.name: plant.p for plant in cursor}
    return ProductionPlanResponse(
        root=[
            Power(name=plant.name, p=delivered.get(plant.name, 0.0))
            for plant in plants
        ]
    )


class ProductionPlan(HTTPEndpoint):
    async def post(self, request: Request) -> JSONResponse:
        try:
            payload = await request.json()
            body = ProductionPlanRequest.model_validate(obj=payload)
            plan = compute_unit_commitment(production_plan_request=body)
        except json.JSONDecodeError as exc:
            logger.error(msg=f"Rejected a production plan request: {exc.msg}")
            return JSONResponse(content={"error": exc.msg}, status_code=400)
        except ValidationError as exc:
            logger.error(msg=f"Rejected a production plan request: {exc}")
            return JSONResponse(
                content={"error": json_ready(value=json.loads(s=exc.json()))},
                status_code=422,
            )
        except ValueError as exc:
            logger.error(msg=f"Rejected a production plan request: {exc}")
            return JSONResponse(content={"error": str(exc)}, status_code=422)
        except Exception:
            logger.exception(msg="Production plan request failed")
            raise
        return JSONResponse(content=plan.model_dump())


async def health(request: Request) -> PlainTextResponse:
    return PlainTextResponse(content="ok")


routes = [
    Route(path="/health", endpoint=health),
    Route(path="/productionplan", endpoint=ProductionPlan),
]


@contextlib.asynccontextmanager
async def lifespan(app: Starlette):
    load_logger_config(filepath=pathlib.Path(__file__).parent / "logging_config.yaml")
    logger.debug(msg="Applied logging configuration")
    yield


app = Starlette(routes=routes, lifespan=lifespan)
