# Production plan API

`POST /productionplan` decides which plants should be activated and with what settings to meet the load demand.

It should be noted that this endpoint, by itself, produces a plan without being aware of the current plan. That means, the solution it offers, *it does not guarantee a viable or smooth transition between plans, which means it is not the realistic way to adapt to different continuous loads!*. 
That maybe the hidden reason why dev case requested steps of 0.1 MWh...
"I guess we'll never know! :D".

Cost is the fuel price divided by efficiency.
Gas and kerosine also pay `0.3` tons of CO2 per MWh of fuel burned, at `co2(euro/ton)`.

A plant that is on produces between `pmin` and `pmax`.
A wind plant is either off or on at `pmax * wind(%) / 100`.

If no set of plants can hit the load, the response is `422` and `{"error": "could not meet the load, <missing> MW left"}`. `<missing>` is the load minus the most the fleet can produce without going over it.

## Run

Python 3.15. Dependencies are locked in `pyproject.toml` and `uv.lock`. The API listens on port 8888.

```bash
uv sync --locked
make run
```

`GET /health` returns `ok`. `POST /productionplan` takes a JSON body like the files in `example_payloads/`. Runtime errors are appended to `logs/powerplant.log`.

```bash
curl -s localhost:8888/health
curl -s localhost:8888/productionplan \
  -H 'content-type: application/json' \
  -d @example_payloads/payload3.json
```

A payload that is not JSON returns `400`. A payload with the wrong shape returns `422`.

Docker:

```bash
docker build -t powerplant-api .
docker run --rm -p 8888:8888 powerplant-api
```

The container runs `uvicorn main:app --host 0.0.0.0 --port 8888`. Its log file is `/app/logs/powerplant.log`.

## Tests

```bash
uv run pytest --vvv
```
