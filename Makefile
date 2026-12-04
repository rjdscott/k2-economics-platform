.PHONY: bootstrap lint test ci

bootstrap:
	uv sync --locked
	pnpm install --frozen-lockfile
	uv run pre-commit install --install-hooks

lint:
	uv run pre-commit run --all-files

# `--cov=packages services` once services/ exists.
test:
	uv run pytest -m "not integration" --cov=packages

ci: lint test
	uv lock --check
	uv run python ops/scripts/commit_msg_lint.py --range "$$(git merge-base origin/main HEAD)..HEAD"
	@if [ -n "$(PR_TITLE)" ]; then uv run python ops/scripts/commit_msg_lint.py --title "$(PR_TITLE)"; fi
