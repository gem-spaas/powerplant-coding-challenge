import json
from pathlib import Path
from typing import Annotated

import uvicorn
from fastapi import Body, FastAPI, HTTPException

from .production_planner import ProductionPlanner
from .schemas import ProductionPlanRequest, ProductionPlanResponse

app = FastAPI()
production_planner = ProductionPlanner()

EXAMPLES_DIR = Path(__file__).resolve().parents[2] / "example_payloads"
EXAMPLES = {
    path.stem: {"summary": path.stem, "value": json.loads(path.read_text())}
    for path in EXAMPLES_DIR.glob("payload*.json")
}


@app.post("/productionplan", response_model=ProductionPlanResponse)
def payload(payload: Annotated[ProductionPlanRequest, Body(openapi_examples=EXAMPLES)]):  # ty: ignore[invalid-argument-type]
    try:
        return production_planner.calculate_plan(payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


def main():
    import os

    PORT = int(os.getenv("PORT", 8888))
    uvicorn.run(app, host="0.0.0.0", port=PORT)


if __name__ == "__main__":
    main()
