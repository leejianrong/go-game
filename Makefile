.DEFAULT_GOAL := help
.PHONY: bench help install lint fmt test test-integration test-e2e serve docs docs-serve check hooks audit clean

help:  ## List targets
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*## "}{printf "  %-18s %s\n",$$1,$$2}'

install:  ## Create .venv and install the locked dependencies
	uv sync --frozen --extra dev

lint:  ## Ruff lint and format check
	uv run ruff check .
	uv run ruff format --check .

fmt:  ## Auto-format
	uv run ruff format .
	uv run ruff check --fix .

test:  ## Fast layer: unit tests, no infra (this is the pre-push gate)
	uv run pytest tests/unit

test-integration:  ## Slow layer: integration tests (CI also runs this)
	uv run pytest tests/integration -m integration

bench:  ## Random-playout speed on 9x9 (fails under 2000 moves/s)
	uv run python scripts/bench_random.py

test-e2e:  ## Browser tests (needs: uv run playwright install chromium)
	uv run pytest tests/e2e -m e2e

serve:  ## Open the web board
	uv run goarena serve

docs:  ## Build the documentation and check its links
	uv run --locked --group docs --python 3.12 zensical build --strict

docs-serve:  ## Preview the documentation on a free local port
	uv run --locked --group docs --python 3.12 python scripts/serve_docs.py

check: lint test  ## Everything the pre-push hook runs

hooks:  ## Install the pre-push hook
	ln -sf ../../scripts/git-hooks/pre-push .git/hooks/pre-push

audit:  ## Scan dependencies for known vulnerabilities
	uv run pip-audit

clean:  ## Remove caches
	rm -rf .pytest_cache .ruff_cache
	find src tests scripts -name __pycache__ -type d -exec rm -rf {} +
