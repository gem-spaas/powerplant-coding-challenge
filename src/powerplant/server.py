import json
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from .schemas import ProductionPlanRequest, ProductionPlanResponse

app = FastAPI()

EXAMPLES_DIR = Path(__file__).resolve().parents[2] / "example_payloads"
print(EXAMPLES_DIR)


@app.post("/productionplan", response_model=ProductionPlanResponse)
def payload(payload: ProductionPlanRequest):
    print("Received payload:", type(payload), payload)

    mock_response = json.loads((EXAMPLES_DIR / "response3.json").read_text())
    return mock_response


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


def main():
    import os

    PORT = int(os.getenv("PORT", 8888))
    uvicorn.run(app, host="0.0.0.0", port=PORT)


if __name__ == "__main__":
    main()
