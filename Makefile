.PHONY: test typecheck subset

test:
	uv run pytest

typecheck:
	uv run mypy eval corpus

subset:
	uv run python -m corpus.subset
