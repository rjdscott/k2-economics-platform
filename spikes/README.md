# Spikes

Throwaway code for timeboxed experiments. Each spike's question, exit criteria and results are recorded under `docs/spikes/YYYYMMDD-slug/`; rules are in [docs/spikes/README.md](../docs/spikes/README.md) and the `/spike` skill.

## Rules

- One directory per spike: `spikes/YYYYMMDD-slug/`, the same date and slug as its record in `docs/spikes/`.
- Each spike is self-contained. Dependencies are pinned in PEP 723 inline script metadata (with a `uv lock --script` lock file) or a spike-local `pyproject.toml`, never in the workspace `uv.lock`.
- Nothing in `packages/` or `services/` imports spike code. Production code is rewritten test-first.
- Each spike has a README that says how to run its exit-criteria script.
- Spike code is not held to the production rules on typing or coverage; it is held to the security rules (no secrets, no personal details, no network calls to publishers).

## Index

| Directory | Spike | Record |
|---|---|---|
| [20261204-s5-dbt-sql-property-tests](20261204-s5-dbt-sql-property-tests/) | S5, property-testing compiled dbt SQL | [docs/spikes/20261204-s5-dbt-sql-property-tests](../docs/spikes/20261204-s5-dbt-sql-property-tests/) |
| [20261204-s6-s3-stand-in-tournament](20261204-s6-s3-stand-in-tournament/) | S6, local S3 stand-in tournament | [docs/spikes/20261204-s6-s3-stand-in-tournament](../docs/spikes/20261204-s6-s3-stand-in-tournament/) |
