.PHONY: install data test lint
install:
	python -m pip install -r requirements-dev.txt
	python -m pip install --no-build-isolation -e .
data:
	churnops
test:
	python -m pytest -q --cov=churnops --cov-fail-under=85
lint:
	ruff check src tests
	ruff format --check src tests
