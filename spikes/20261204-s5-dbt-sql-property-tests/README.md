# Spike S5: property-testing compiled dbt SQL

Throwaway code. Question, exit criteria and results: [docs/spikes/20261204-s5-dbt-sql-property-tests](../../docs/spikes/20261204-s5-dbt-sql-property-tests/).

## What it does

`run.py` compiles a prototype `as_of(T, S)` dbt macro once, creates the compiled DuckDB table macro `k2e_as_of` on an in-memory connection, and uses hypothesis to compare it with a naive Python replay oracle over generated append-only histories with publish-ledger rows. It prints timings and a `SUMMARY` JSON line.

| Path | Content |
|---|---|
| `run.py` | Generator, oracle, harness and timing. Dependencies pinned in its PEP 723 header |
| `run.py.lock` | `uv lock --script` lock file, so every transitive dependency is pinned |
| `dbt_project/macros/temporal/as_of.sql` | The prototype macro, DESIGN.md section 6.4 definitions 1 to 5 |
| `dbt_project/analyses/k2e_as_of.sql` | Wraps the macro in `CREATE MACRO k2e_as_of(k2e_t, k2e_s) AS TABLE` |

## How to run

From the repository root, with uv installed. Nothing here uses the root workspace.

```bash
uv run --locked --script spikes/20261204-s5-dbt-sql-property-tests/run.py            # E1, exits 0 on pass
uv run --locked --script spikes/20261204-s5-dbt-sql-property-tests/run.py --mutant   # E2, exits 0 when the mutant is killed
```

E5 runs every mutant, each in its own process:

```bash
uv run --locked --script spikes/20261204-s5-dbt-sql-property-tests/run.py --mutant all
```

Options: `--examples N` (default 200), `--seed N` to reproduce a run, `--mutant NAME` for one mutant (`sys-visible`, `vintage-from`, `system-to`, `no-retracted-filter`, `value-before-vintage-to`), `--duckdb-threads N`, and `--unbatched` to send one query per (T, S) instead of one `UNION ALL` per example. Exit codes: 0 criterion passed, 1 criterion failed, 2 error or mutant patch not applied.

E3 runs the same command on a GitHub-hosted runner through `.github/workflows/spikes.yml`.
