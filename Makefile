UV ?= uv
export PATH := $(HOME)/.local/bin:$(PATH)

.PHONY: install lint format typecheck test ci prepare demo report

install:
	$(UV) sync --group dev

lint:
	$(UV) run ruff check src tests
	$(UV) run ruff format --check src tests

format:
	$(UV) run ruff format src tests
	$(UV) run ruff check --fix src tests

typecheck:
	$(UV) run mypy -p fidelitylab

test:
	$(UV) run pytest

ci: lint typecheck test

prepare:
	$(UV) run fidelitylab prepare-gss

demo:
	$(UV) run fidelitylab demo

report:
	$(UV) run fidelitylab report examples/briefs/uk_contents_insurance.yaml --dry-run
