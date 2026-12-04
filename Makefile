.PHONY: bootstrap lint test ci

# A pull request title is untrusted text (review R-002). Keep make from expanding it, and
# hand it to the recipe as an environment variable, never pasted into the shell line.
override PR_TITLE := $(value PR_TITLE)
export PR_TITLE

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
	@if [ -n "$$PR_TITLE" ]; then uv run python ops/scripts/commit_msg_lint.py --title "$$PR_TITLE"; fi
	uv lock --check
	uv run python ops/scripts/commit_msg_lint.py --range "$$(git merge-base origin/main HEAD)..HEAD"
