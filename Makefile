.PHONY: docs tests
docs:
	@test -x docs/node_modules/.bin/vitepress || npm --prefix docs ci
	npm --prefix docs run dev

tests:
	uv run python -m pytest
