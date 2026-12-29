export MLFLOW_DISABLE_TELEMETRY := true
export DO_NOT_TRACK := 1
.PHONY: install data test lint
install:
	python -m pip install -r requirements-dev.txt
	python -m pip install --no-build-isolation -e .
data:
	churnops
test:
	python -m pytest -q -W error::starlette.exceptions.StarletteDeprecationWarning --cov=churnops --cov-fail-under=95
lint:
	ruff check src tests dashboard scripts orchestration
	ruff format --check src tests dashboard scripts orchestration
.PHONY: validate train evaluate serve dashboard docker-up docker-down
validate:
	python -m churnops.data
train:
	python -m churnops.train
evaluate:
	python -m churnops.evaluate
serve:
	uvicorn churnops.api:app --host 127.0.0.1 --no-proxy-headers
dashboard:
	streamlit run dashboard/app.py --server.address=127.0.0.1
docker-up:
	docker compose up --build -d --wait
docker-down:
	docker compose down

.PHONY: register
register:
	python -m churnops.registry

.PHONY: challenger drill diagnostics
challenger:
	python -m churnops.challenger
drill:
	python scripts/evidence.py drill
diagnostics:
	MPLBACKEND=Agg python research/diagnostics.py
