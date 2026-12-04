# Spike results: property-testing compiled dbt temporal SQL on DuckDB

- Date: 2026-12-04
- Practice: spike
- Status: Running (E1, E2, E4 and E5 pass locally; E3, and E4 on the hosted runner, wait for the lead to run `spikes.yml`)
- Author: lead session; agents used: Opus (spike agent: code, measurements, this record, ADR 0029 draft), Opus (independent charter review)
- Links: [charter](001-charter.md); result [ADR 0029](../../adr/0029-property-tests-compiled-temporal-sql.md); decides [ADR 0016](../../adr/0016-dbt-owns-silver-and-gold.md) with S3; code `spikes/20261204-s5-dbt-sql-property-tests/` at commit `cc0d383`; workflow `.github/workflows/spikes.yml` at commit `0d2bd0e`; E1 to E5 evidence taken at HEAD `71732f5`, whose code equals `cc0d383`

## Answer

Yes, locally. hypothesis drives the dbt-compiled `as_of(T, S)` macro on in-memory DuckDB against a naive Python replay at 46 to 88 examples per second. dbt compiles once per session, in-process, in 1.3 to 2.3 seconds. A 200-example session, compile included, takes 3.7 to 6.7 seconds, and the projected full temporal suite takes 21 to 39 seconds at 100 examples per property. All five mutants are killed. The hosted-runner measurement (E3) has not run yet.

Two harness changes were needed inside the timebox, and both carry into ADR 0029:

1. **Boundary sweep.** With T and S only drawn (first harness), the `system-to` mutant survived 2 of 4 E5 runs. Each example now also queries "latest as served" at every recorded `published_at` (T = S = `published_at`). After the change, E5 passed 10 of 10 runs unbatched and 4 of 4 batched. Over 20 fixed seeds the `system-to` mutant was killed 20 of 20 times.
2. **Batching.** The sweep raised queries per example from about 2.5 to about 8, and the E4 projection on the slower cores rose to 51 to 54 seconds. Sending all of an example's (T, S) pairs as one `UNION ALL` statement cuts the time per example by about a third (1.4 to 1.6 times faster) and brings the projection back to 38 to 39 seconds.

Per example, the final harness works as below; the session setup is in the [charter](001-charter.md) diagram.

```mermaid
flowchart LR
  GEN["hypothesis draws a history<br/>and 1 to 6 query pairs"]
  SWEEP["Add T = S = published_at<br/>for every ledger publish"]
  LOAD["Reload tables obs and publishes<br/>one multi-row insert each"]
  BATCH["One UNION ALL statement<br/>k2e_as_of once per pair"]
  SPLIT["Split rows by query index"]
  ORACLE["Replay oracle per pair"]
  CMP{"Equal for every pair?"}
  GEN --> SWEEP --> LOAD --> BATCH --> SPLIT --> CMP
  SWEEP --> ORACLE --> CMP
```

## Results

Local machine: Intel Core i7-14700K, 28 logical CPUs (8 performance cores at up to 5.6 GHz with two threads each, CPUs 0 to 15; 12 efficiency cores at up to 4.3 GHz, CPUs 16 to 27), Linux. Versions: Python 3.12.3, uv 0.9.25, dbt-core 1.11.17, dbt-duckdb 1.11.1, DuckDB 2.0.1, hypothesis 6.170.28, pinned in the PEP 723 header and `run.py.lock`.

| ID | Result | Evidence (command output excerpt, SHA) |
|---|---|---|
| E1 | pass (local) | `uv run --locked --script spikes/20261204-s5-dbt-sql-property-tests/run.py` at `cc0d383`: exit 0. `dbt compile: in-process dbtRunner, 1 call, 1.34 s`; `examples` 200, `failures` 0, `worked_cases_passed` 3; coverage `boundary_queries` 124, `rows_without_ledger_row` 894, `retracted_rows` 238, `withdrawn_rows` 955, `facts_published_more_than_once` 389, `vintage_from_ties` 116; rows per example median 13, max 85; `session_seconds=4.116`; `E1 pass`. 12 further runs on all, 4 performance and 4 efficiency cores all passed (table below), and 3000 more examples (runs of 1000 and 2000) found no mismatch |
| E2 | pass (local) | `run.py --mutant` at `cc0d383`: exit 0. `OracleMismatch: T=2026-01-01T00:00:00.000001+00:00 S=2026-01-01T00:00:00.000001+00:00`, a row only in the oracle; shrunk to one row whose `published_at` equals S; `mutant sys-visible: first mismatch after 0 passing examples; session 1.5 s`; `E2 pass: mutant sys-visible killed`. Killed on the first example for all 20 seeds 1 to 20 (sweep harness, unbatched) |
| E3 | pending | `spikes.yml` written, linted (actionlint 1.7.12, yamllint) and committed (final at `0d2bd0e`); not pushed or run. Local stand-in: the same command restricted to 4 efficiency cores ran in 6.60 to 6.72 seconds (`session_seconds`) and 6.84 to 6.96 seconds (shell). Under the spike rules, if the lead has not run it by 2026-12-06 it is a fail |
| E4 | pass (local); hosted pending | Same session as E1: `E4 pass: projected suite 24.0 s at 100 examples per property`, `max_pr_examples_per_property` 269. Range over the final runs: 21.0 to 26.8 seconds on performance cores, 38.3 to 39.1 seconds on 4 efficiency cores (largest N that fits: 160 to 164) |
| E5 | pass (local) | `run.py --mutant all` at `cc0d383`: exit 0; `sys-visible`, `vintage-from`, `system-to`, `no-retracted-filter` and `value-before-vintage-to` each `killed` after 0, 7, 16, 20 and 4 passing examples; `E5 pass: all mutants killed`. With the final harness: 4 of 4 runs pass. Before the sweep: `E5 fail: ['system-to']` in 2 of 4 runs |

## Measurements

All local. One example is one generated history with its query pairs; "per example" is the whole hypothesis run divided by examples, generation included; "body" is the test body only (load, SQL, oracle). The projection is the E4 model: import + 2 × compile + 16 × 100 × per example.

**Final harness** (sweep and batching), 200 examples, three runs per CPU set, ranges:

| CPU set | Session (s) | Shell `real` (s) | dbt compile (s) | Per example (ms) | Body mean (ms) | Body p95 (ms) | Examples per second | Queries per example | Projected suite (s) | Largest N |
|---|---|---|---|---|---|---|---|---|---|---|
| All 28 | 4.06 to 4.46 | 4.22 to 4.63 | 1.32 to 1.33 | 13.0 to 15.1 | 8.4 to 9.7 | 14.2 to 17.2 | 66.5 to 76.8 | 7.9 to 9.1 | 23.6 to 26.8 | 237 to 274 |
| 4 performance cores | 3.73 to 4.12 | 3.90 to 4.28 | 1.33 to 1.34 | 11.4 to 13.3 | 7.2 to 8.3 | 13.3 to 15.1 | 75.0 to 87.8 | 6.9 to 8.4 | 21.0 to 24.1 | 268 to 314 |
| 4 efficiency cores | 6.60 to 6.72 | 6.84 to 6.96 | 2.20 to 2.21 | 21.1 to 21.6 | 13.2 to 13.6 | 23.2 to 27.1 | 46.3 to 47.4 | 7.8 to 8.4 | 38.3 to 39.1 | 160 to 164 |

History size over these runs: rows per example median 11 to 18, maximum 85 to 129; publishes median 4 to 7, maximum 13 to 16; keys median 2 to 5, maximum 12.

**Earlier harnesses**, kept for the record:

| Harness | CPU set | Session (s) | Per example (ms) | Queries per example | Projected suite (s) | Largest N |
|---|---|---|---|---|---|---|
| First: drawn pairs only, one query each | All 28 | 3.57 to 3.93 | 10.5 to 12.3 | 2.0 to 2.7 | 19.6 to 22.4 | 291 to 339 |
| Sweep, one query each (`--unbatched`) | All 28 | 5.37 to 6.29 | 19.6 to 24.2 | 7.0 to 8.7 | 34.1 to 41.5 | 147 to 182 |
| Sweep, one query each (`--unbatched`) | 4 performance cores | 4.73 to 5.55 | 16.5 to 20.5 | 7.1 to 8.5 | 29.1 to 35.6 | 174 to 217 |
| Sweep, one query each (`--unbatched`) | 4 efficiency cores | 8.18 to 8.59 | 29.0 to 31.0 | 7.6 to 8.6 | 50.9 to 54.2 | 111 to 119 |

The first harness's numbers look better only because it asked less of each history and missed a real fault.

**dbt compilation.** `dbtRunner().invoke(["--quiet", "compile", ...])` in the test process, once per session, on a copy of the project in a temporary directory with its own target and log paths; the compiled analysis is read from `target/compiled/s5/analyses/k2e_as_of.sql` and executed once as a `CREATE MACRO ... AS TABLE` statement. 1.32 to 1.34 seconds warm on performance cores, 2.2 seconds on efficiency cores, 2.18 seconds on the first run after a fresh install (Python bytecode is written on that run). Anonymous usage statistics are off (`DBT_SEND_ANONYMOUS_USAGE_STATS=false` and the project flag). `--mutant all` runs each mutant in its own process, one compile each.

**Fresh install** (empty uv cache, 4 performance cores): `uv sync --locked --script` 5.48 seconds, network included; first session 5.35 seconds; second 4.21 seconds.

**Scaling** (4 performance cores): 1000 examples, 14.3 ms per example, session 15.7 seconds; 2000 examples, 14.6 ms per example, session 30.6 seconds. Time is linear in the example count.

**Where the time goes** (scratch microbenchmark, 4 performance cores, an 18-row history): reload 1.36 ms; one `k2e_as_of` query 1.63 ms; the same through SQL `PREPARE` and `EXECUTE` 1.77 ms; 8 queries one by one 12.9 ms; the same 8 as one `UNION ALL` 5.7 ms; the oracle for all 8, 0.06 ms. DuckDB's thread count barely matters (fixed seed, first harness: 1.91 seconds of hypothesis time with 1 thread, 1.92 with 4, 2.05 with 28), so the CPU count of a runner matters much less than its single-core speed.

**Mutant kill rates** (sweep, unbatched, seeds 1 to 20 each): `system-to` killed 20 of 20, first mismatch after 10 to 65 passing examples (median 30); `sys-visible` killed 20 of 20 on the first example. A mutant session, shrinking included, took 1.5 to 63.1 seconds: shrinking a failure can take longer than the whole passing suite.

**Hosted-runner headroom.** E4 at 100 examples per property stays under 60 seconds while the time per example is under about 34.7 ms (fixed cost about 4.5 seconds on efficiency cores). That allows a hosted core about 1.6 times slower than these 4.3 GHz efficiency cores, or 2.6 times slower than the performance cores. E1 has far more headroom: it would need a core about 9 times slower than the efficiency cores to reach 60 seconds.

## Facts checked

| Fact | Status | Source, read 2026-12-04 |
|---|---|---|
| A standard GitHub-hosted Linux runner for a public repository has 4 CPUs, 16 GB of memory and 14 GB of SSD, labels `ubuntu-latest` and `ubuntu-24.04` | confirmed | https://docs.github.com/en/actions/reference/runners/github-hosted-runners |
| "Use of the standard GitHub-hosted runners is free and unlimited on public repositories" | confirmed | same page |
| "To trigger the `workflow_dispatch` event, your workflow must be in the default branch", so E3 runs through the `pull_request` trigger first | confirmed | https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow |
| dbt compiles files in `analyses/` into `target/compiled/{project}/analyses/` and never runs them | confirmed | https://docs.getdbt.com/docs/build/analyses |
| `dbtRunner` runs in-process; dbt does not support concurrent invocations in one process | confirmed | https://docs.getdbt.com/reference/programmatic-invocations |
| `uv lock --script` writes `<script>.lock`, which `uv run --script` reuses | confirmed | https://docs.astral.sh/uv/guides/scripts/ |
| DuckDB 2.0.1 accepts `CREATE MACRO ... AS TABLE` over a query with CTEs and window functions, called with bound `timestamptz` parameters | confirmed by running it | this spike |

## Not tested

- The hosted runner (E3, and E4 there). Its CPU model and single-core speed are unknown until the job runs.
- dbt-core 1.12.8, the newest 1.x on PyPI today. The spike pins 1.11.17 to match DESIGN section 4.
- The other temporal macros and invariants 1, 2, 4, 5 and 8: E4's weights (16 as_of examples per suite example) are estimates written before measuring.
- pytest wiring and pytest-xdist.

## What the lead must do for E3

1. Push branch `m0-w1/m0.17-spike-s5` and open its PR. The `pull_request` trigger runs job `s5` because the PR touches `spikes/20261204-s5-dbt-sql-property-tests/**`.
2. `gh run list --workflow spikes.yml --branch m0-w1/m0.17-spike-s5 --limit 1`, then `gh run view <run id> --log`.
3. Read each criterion from its own line. `run.py` exits 1 if E1 or E4 fails, so a red "E1 session, timed (E3)" step can come from E4 alone; the E2 step runs either way. E3 passes when the log shows `nproc=4`, the line `E1 pass`, and `session_seconds` and the shell's `real` both under 60. E4 passes on the line `E4 pass`. E2 passes on `E2 pass: mutant sys-visible killed`. Record the CPU model, the install step's time, `projected_suite_seconds` and `max_pr_examples_per_property`, then append a `Pass` or `Fail` row to `docs/spikes/LOG.md` and update this record and ADR 0029.
4. If E4 fails on the runner, ADR 0029's fallback applies (fewer examples on PRs, the full count nightly).

## Recommendation

Adopt the harness and example budget in [ADR 0029](../../adr/0029-property-tests-compiled-temporal-sql.md): compile the temporal macros once per session, batch each example's queries into one statement, keep the boundary sweep and the hand-computed cases, run 100 examples per SQL property on PRs and 1000 nightly, and run the mutants nightly. ADR 0016's S5 criterion is met locally; it is met in CI once E3 and E4 pass on the hosted runner. ADR 0016 also waits on S3.
