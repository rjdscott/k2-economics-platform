# Spike results: property-testing compiled dbt temporal SQL on DuckDB

- Date: 2026-12-04
- Practice: spike
- Status: Pass (E1 to E5 pass locally; E1, E2, E3 and E4 pass on two GitHub-hosted standard runners, [run 47261500233](https://github.com/rjdscott/k2-economics-platform/actions/runs/47261500233) and [run 47265001066](https://github.com/rjdscott/k2-economics-platform/actions/runs/47265001066))
- Author: lead session; agents used: Opus (spike agent: code, measurements, this record, ADR 0029 draft), Opus (independent charter review)
- Links: [charter](001-charter.md); result [ADR 0029](../../adr/0029-property-tests-compiled-temporal-sql.md); decides [ADR 0016](../../adr/0016-dbt-owns-silver-and-gold.md) with S3; code `spikes/20261204-s5-dbt-sql-property-tests/` at commit `cc0d383`; workflow `.github/workflows/spikes.yml` at commit `0d2bd0e`; E1 to E5 evidence taken at HEAD `71732f5`, whose code equals `cc0d383`; hosted evidence from [run 47261500233](https://github.com/rjdscott/k2-economics-platform/actions/runs/47261500233) on pull request 2, head `8bf7270`, and [run 47265001066](https://github.com/rjdscott/k2-economics-platform/actions/runs/47265001066), head `139bd3c`, whose spike code equals `cc0d383`

## Answer

Yes, locally and on a GitHub-hosted standard runner. hypothesis drives the dbt-compiled `as_of(T, S)` macro on in-memory DuckDB against a naive Python replay at 46 to 88 examples per second. dbt compiles once per session, in-process, in 1.3 to 2.3 seconds. A 200-example session, compile included, takes 3.7 to 6.7 seconds, and the projected full temporal suite takes 21 to 39 seconds at 100 examples per property. All five mutants are killed. On two hosted runs (4 CPUs each; AMD EPYC 9V74, then AMD EPYC 7763) the 200-example session took 7.6 and 11.0 seconds with a 3.45 and a 4.61 second compile, and the projected suite at 100 examples per property 36.9 and 56.3 seconds. The second run leaves 3.7 seconds of the 60 second budget, so ADR 0029 sets 50 examples per property on pull requests (lead ruling 3): about 22 and 33 seconds on these two runners.

Two harness changes were needed inside the timebox, and both carry into ADR 0029:

1. **Boundary sweep.** With T and S only drawn (first harness), the `system-to` mutant survived 2 of 4 E5 runs. That harness was never committed and `run.py` has no flag that turns the sweep off, so this evidence cannot be reproduced from committed code. Each example now also queries "latest as served" at every recorded `published_at` (T = S = `published_at`). After the change, E5 passed 10 of 10 runs unbatched and 4 of 4 batched. Over 20 fixed seeds the `system-to` mutant was killed 20 of 20 times.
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
| E1 | pass (local and hosted) | `uv run --locked --script spikes/20261204-s5-dbt-sql-property-tests/run.py` at `cc0d383`: exit 0. `dbt compile: in-process dbtRunner, 1 call, 1.34 s`; `examples` 200, `failures` 0, `worked_cases_passed` 3; coverage `boundary_queries` 124, `rows_without_ledger_row` 894, `retracted_rows` 238, `withdrawn_rows` 955, `facts_published_more_than_once` 389, `vintage_from_ties` 116; rows per example median 13, max 85; `session_seconds=4.116`; `E1 pass`. 12 further runs on all, 4 performance and 4 efficiency cores all passed (table below), and 3000 more examples (runs of 1000 and 2000) found no mismatch. Hosted, run 47261500233: `dbt compile: in-process dbtRunner, 1 call, 3.45 s`; `examples` 200, `failures` 0, `worked_cases_passed` 3, every `e1_checks` value true, `session_seconds=7.584`, `E1 pass`. Hosted, run 47265001066: `dbt compile: in-process dbtRunner, 1 call, 4.61 s`; `examples` 200, `failures` 0, `worked_cases_passed` 3, every `e1_checks` value true, `session_seconds=10.976`, `E1 pass` |
| E2 | pass (local and hosted) | `run.py --mutant` at `cc0d383`: exit 0. `OracleMismatch: T=2026-01-01T00:00:00.000001+00:00 S=2026-01-01T00:00:00.000001+00:00`, a row only in the oracle; shrunk to one row whose `published_at` equals S; `mutant sys-visible: first mismatch after 0 passing examples; session 1.5 s`; `E2 pass: mutant sys-visible killed`. Killed on the first example for all 20 seeds 1 to 20 (sweep harness, unbatched). Hosted, run 47261500233: the same falsifying example, `mutant sys-visible: first mismatch after 0 passing examples; session 2.4 s including shrinking`, `E2 pass: mutant sys-visible killed`. Hosted, run 47265001066: first mismatch after 0 passing examples, session 3.3 s including shrinking, `E2 pass: mutant sys-visible killed` |
| E3 | pass (hosted) | [Run 47261500233](https://github.com/rjdscott/k2-economics-platform/actions/runs/47261500233), event `pull_request` on pull request 2, head `8bf7270`, conclusion success. Runner facts: `nproc=4`, `AMD EPYC 9V74 80-Core Processor`, 15,983 MB memory; install step `real 0m0.818s` (not part of the session). E1 step: `session_seconds=7.584`, shell `real 0m7.937s`, both under 60 seconds; `E1 pass`. Local stand-in before the run: 4 efficiency cores, 6.60 to 6.72 seconds (`session_seconds`). Second run, [47265001066](https://github.com/rjdscott/k2-economics-platform/actions/runs/47265001066), head `139bd3c`, conclusion success: `nproc=4`, `AMD EPYC 7763 64-Core Processor`, 15,983 MB; install `real 0m0.970s`; `session_seconds=10.976`, shell `real 0m11.457s`, both under 60 seconds; `E1 pass` |
| E4 | pass (local and hosted) | Same session as E1: `E4 pass: projected suite 24.0 s at 100 examples per property`, `max_pr_examples_per_property` 269. Range over the final runs: 21.0 to 26.8 seconds on performance cores, 38.3 to 39.1 seconds on 4 efficiency cores (largest N that fits: 160 to 164). Hosted, run 47261500233: `E4 pass: projected suite 36.9 s at 100 examples per property`, `projected_suite_seconds` 36.95, `max_pr_examples_per_property` 177. Hosted, run 47265001066: `E4 pass: projected suite 56.3 s at 100 examples per property`, `max_pr_examples_per_property` 107 |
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

**Hosted runners**, one session of 200 examples each (`ubuntu-24.04`, `nproc=4`, 15,983 MB). Run [47261500233](https://github.com/rjdscott/k2-economics-platform/actions/runs/47261500233), seed 2147859533; run [47265001066](https://github.com/rjdscott/k2-economics-platform/actions/runs/47265001066), seed 3577945228. The last column projects the suite at 50 examples per property, the PR count ADR 0029 now sets.

| Run, CPU | Session (s) | Shell `real` (s) | dbt compile (s) | Import (s) | Per example (ms) | Body mean (ms) | Body p95 (ms) | Examples per second | Queries per example | Projected suite (s) | Largest N | Projected at 50 (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 47261500233, AMD EPYC 9V74 | 7.584 | 7.937 | 3.45 | 0.363 | 18.55 | 12.1 | 24.5 | 53.9 | 7.42 | 36.95 | 177 | 22.1 |
| 47265001066, AMD EPYC 7763 | 10.976 | 11.457 | 4.61 | 0.453 | 29.14 | 17.8 | 32.6 | 34.3 | 7.68 | 56.3 | 107 | 33.0 |

Run 47261500233: rows per example median 13, maximum 100; publishes median 4, maximum 14; keys median 2, maximum 12; coverage counters all non-zero (`boundary_queries` 122, `rows_without_ledger_row` 631, `retracted_rows` 134, `withdrawn_rows` 769, `facts_published_more_than_once` 306, `vintage_from_ties` 145); the E2 step's compile took 2.12 seconds. Run 47265001066: rows median 15, maximum 99; publishes median 6, maximum 15; keys median 3, maximum 12; coverage counters all non-zero (122 becomes 110, 631 becomes 1,176, 134 becomes 169, 769 becomes 849, 306 becomes 380, 145 becomes 136, in the same order); the E2 step's compile took 2.90 seconds. On the first runner the time per example sat between the local performance and efficiency cores; on the second it was 1.6 times the first and above the slowest local cores. Both compiles took longer than any local run, and the projection counts compile twice, so the compile is 6.9 of 36.95 seconds on the first runner and 9.2 of 56.3 on the second. Projected seconds at N examples per property are import + 2 × compile + 16 × N × per example.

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

**Hosted-runner headroom**, estimated before the hosted run. E4 at 100 examples per property stays under 60 seconds while the time per example is under about 34.7 ms (fixed cost about 4.5 seconds on efficiency cores). That allows a hosted core about 1.6 times slower than these 4.3 GHz efficiency cores, or 2.6 times slower than the performance cores. E1 has far more headroom: it would need a core about 9 times slower than the efficiency cores to reach 60 seconds.

Measured since: the first hosted runner took 18.55 ms per example, faster than the local efficiency cores; the second took 29.14 ms, inside the 34.7 ms the estimate allowed but with little to spare. What the estimate missed is the compile: 3.45 and 4.61 seconds hosted against 1.3 to 2.3 seconds locally. The 60 second budget is reached at 177 examples per property on the first runner and 107 on the second.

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

- Hosted runners beyond the two CPU models seen. Two runs on the same runner label landed on different CPUs 1.6 times apart per example, so a third model may be slower still.
- dbt-core 1.12.8, the newest 1.x on PyPI today. The spike pins 1.11.17 to match DESIGN section 4.
- The other temporal macros and invariants 1, 2, 4, 5 and 8: E4's weights (16 as_of examples per suite example) are estimates written before measuring.
- Section reference: the charter places the worked example (V1, S1, V2, S2, S3) in DESIGN 6.4; it is in DESIGN 6.3, as `run.py` and ADR 0029 say. The charter stays as written.
- pytest wiring and pytest-xdist.

## How E3 was run

Under owner decision O34 there was no per-task pull request: the spike branch was merged into the wave branch `feat/m0-wave-1`, and the `pull_request` trigger of `spikes.yml` ran job `s5` on pull request 2, because it touches `spikes/20261204-s5-dbt-sql-property-tests/**`. Evidence was read with `gh run view 47261500233 --log`, and for the second run, which the same trigger started on a later push to the pull request, with `gh run view 47265001066 --log`; each criterion is read from its own line as the charter says (`nproc=4`, `E1 pass`, `session_seconds` and the shell's `real` under 60, `E4 pass`, `E2 pass: mutant sys-visible killed`). The run finished on 2026-12-04, inside the timebox.

## Recommendation

Adopt the harness and example budget in [ADR 0029](../../adr/0029-property-tests-compiled-temporal-sql.md): compile the temporal macros once per session, batch each example's queries into one statement, keep the boundary sweep and the hand-computed cases, run 50 examples per SQL property on PRs and 1000 nightly, and run the mutants nightly. The PR count was 100 until the second hosted run left 3.7 seconds of the budget at 100 (lead ruling 3). ADR 0016's S5 criterion is met locally and on both hosted runs. ADR 0016 also waits on S3.
