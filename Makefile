.PHONY: setup lint lint-dashes format typecheck test run demo-clock demo-met demo-icons check clean

setup:
	uv sync

lint: lint-dashes
	uv run ruff check .

# Forbid em/en/horizontal-bar dashes (U+2014 U+2013 U+2015) in source and docs.
# Use a plain hyphen "-" (or " - " for prose) instead.
lint-dashes:
	@echo "Checking for em/en dashes..."
	@if grep -rnP --include='*.py' --include='*.md' --include='*.toml' --include='*.txt' --include='*.cfg' --include='*.ini' --include='*.json' --include='*.yaml' --include='*.yml' --include='*.html' --include='*.css' --include='*.js' --include='*.ts' '\x{2014}|\x{2013}|\x{2015}' . 2>/dev/null | grep -v '.venv/' | grep -v 'node_modules/' | grep -v '.git/'; then \
		echo "ERROR: em/en dashes found (use a plain hyphen '-' instead)."; \
		exit 1; \
	fi
	@echo "No em/en dashes found."

format:
	uv run ruff format .

typecheck:
	uv run mypy lib main.py config demos/clock_demo.py demos/met_demo.py demos/icons_demo.py test

test:
	QT_QPA_PLATFORM=offscreen uv run pytest test/

run:
	uv run main.py

demo-clock:
	uv run python demos/clock_demo.py

demo-met:
	uv run python demos/met_demo.py

demo-icons:
	uv run python demos/icons_demo.py

check: lint typecheck test

clean:
	rm -rf .mypy_cache .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -not -path ./.venv -exec rm -rf {} +
