.PHONY: .uv
.uv:
	@uv -V || echo 'Please install uv: https://docs.astral.sh/uv/getting-started/installation/'

.PHONY: lint
lint:
	uvx ruff check
	uvx ty check

# Make a request to the production plan endpoint
.PHONY: request
request:
	@curl -s -X POST http://localhost:8888/productionplan -H "Content-Type: application/json" -d @example_payloads/payload3.json | jq

.PHONY: serve
serve:
	@if curl -fsS --max-time 2 http://localhost:8888/health > /dev/null 2>&1; then \
		echo "Server is already running"; \
	else \
		uv run serve; \
	fi

.PHONY: test
test:
	@uv run pytest -vv

.PHONY: docker-build
docker-build:
	docker build -t powerplant .

.PHONY: docker-run
docker-run: docker-build
	docker run --rm -p 8888:8888 powerplant