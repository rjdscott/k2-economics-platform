# 0002: Standalone monorepo with Python and TypeScript

- Status: Accepted
- Date: 2026-12-04

## Context and problem statement

The platform spans libraries, services, dbt transforms, a web catalog and infrastructure. Contracts drive generated artefacts across all of them, so one change often touches several parts. Airflow and dbt each pin large dependency sets that conflict with a single application lock file. How should code and environments be organised?

## Decision drivers

- One PR can change a contract, its generated artefacts, the API and the catalog.
- Locked, reproducible environments in CI and in images.
- Airflow and dbt upgrades must not force platform library upgrades, or the reverse.
- One entry point for developer tasks.

## Considered options

1. Inside the existing K2 market data repo.
2. Polyrepo: libraries, services, web and infra in separate repos.
3. Standalone monorepo with one Python environment for everything, including Airflow and dbt.
4. Standalone monorepo with separate environments for the workspace, Airflow and dbt.

## Decision outcome

Chosen: option 4.

- Repo `k2-economics-platform`, separate from K2 market data. Package prefix `k2e`.
- Python 3.12+ in a `uv` workspace (`packages/*`, `services/*`) with ruff, mypy `--strict`, pytest and hypothesis.
- Packages: `k2e-contracts` (models, compiler, diff), `k2e-core` (domain logic, IDs, ports, settings, the Python test oracle), `k2e-storage` (S3, Iceberg and Postgres implementations of the core ports), `k2e-adapters`, `k2e-quality`, `k2e-lineage`, `k2e-observability`, `k2e-cli`. Services: `api`, `mcp`, `orchestration`.
- Airflow runs in its own image, built from the official Airflow constraints file plus the `k2e` wheel. A CI job proves the wheel installs under those constraints.
- dbt (`dbt-core`, `dbt-duckdb`) has its own locked environment for `transforms/`. `k2e` runs dbt as a subprocess from that environment, including inside the Airflow image. DuckDB is pinned to the same version in the workspace and the dbt environment, and CI checks the pins match.
- TypeScript 5 with `pnpm` for `web/`.
- A root `Makefile` is the single entry point. `make lint` runs `pre-commit run --all-files`. `make ci` runs what CI runs. The 85% coverage floor applies to `packages/` and `services/`.

Option 1 couples unrelated release cycles. Option 2 turns every contract change into coordinated multi-repo PRs. Option 3 fails in practice: Airflow constraints and dbt pins conflict with the workspace lock, and every Airflow upgrade would become a platform upgrade.

## Consequences

Good:
- Atomic changes across contract, code, API and catalog.
- Airflow, dbt and the platform upgrade independently.
- Storage IO lives in `k2e-storage`, so `k2e-core` stays pure and testable in memory.

Bad:
- Three Python environments to lock, build and scan.
- SQL tested with one DuckDB build and run with another would behave differently, so the DuckDB pin is a hard coupling between environments.
- CI must be path-aware to stay fast.
