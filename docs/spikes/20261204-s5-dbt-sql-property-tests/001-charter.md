# Spike: can hypothesis property-test compiled dbt temporal SQL on DuckDB fast enough for every PR?

- Date: 2026-12-04
- Practice: spike
- Status: Pass (E1 to E5; E3 on runs 47261500233 and 47265001066, see [002-results.md](002-results.md))
- Author: lead session; agents used: Opus (spike agent: charter, code, results, ADR 0029 draft), Opus (independent charter review)
- Links: decides [ADR 0016](../../adr/0016-dbt-owns-silver-and-gold.md) with S3; result ADR 0029 (reserved); [M0 plan](../../plans/20261204-m0-foundations-and-spikes/001-plan.md) task M0.17 and section "Spikes", S5; [PLAN.md](../../PLAN.md) task M0.17; DESIGN.md sections 6.3 to 6.5 and 12.3; code in `spikes/20261204-s5-dbt-sql-property-tests/`

## Question and hypothesis

- Question: can hypothesis test a compiled dbt temporal macro on in-memory DuckDB against a naive Python replay fast enough for every PR?
- Hypothesis: yes. dbt compiles the macro once per session in a few seconds, each example costs a few milliseconds on small in-memory tables, so 200 examples, compile included, finish well under 60 seconds on a GitHub-hosted standard runner (4 vCPU for public repositories, which this one is, ADR 0027; GitHub docs, "GitHub-hosted runners reference", read 2026-12-04), and the oracle catches a one-character fault on the system-time boundary.

Setup. `run.py` copies the spike's dbt project to a temporary directory, applies a mutant patch only under `--mutant`, and compiles it once with dbt in-process. The compiled analysis is a `CREATE MACRO k2e_as_of(T, S) AS TABLE` statement, run once on an in-memory DuckDB connection. For each example, hypothesis generates an append-only row history with publish-ledger rows and a list of query instants (T, S); the rows are loaded into DuckDB, `k2e_as_of(T, S)` is queried, and the result is compared with a naive replay of the same history in Python.

```mermaid
flowchart LR
  RUN["run.py, one session"]
  COPY["Copy dbt project to a temp dir<br/>mutant patch only with --mutant"]
  DBT["dbt compile, once, in-process<br/>dbt-core 1.11 and dbt-duckdb 1.11"]
  SQL["Compiled analysis<br/>CREATE MACRO k2e_as_of"]
  DUCK[("In-memory DuckDB<br/>tables obs and publishes")]
  GEN["hypothesis generator<br/>history, ledger, query instants"]
  QUERY["SELECT from k2e_as_of(T, S)"]
  ORACLE["Naive replay oracle<br/>pure Python"]
  CMP{"Same rows?"}
  RUN --> COPY --> DBT --> SQL --> DUCK
  GEN -->|"rows per example"| DUCK
  DUCK --> QUERY --> CMP
  GEN --> ORACLE --> CMP
```

Semantics under test: DESIGN.md section 6.4, definitions 1 to 5. The oracle shares no code or query structure with the SQL and works in this order:

1. Replay the ledger's publishes one at a time in `published_at` order, stopping after the last one with `published_at <= S`. Rows whose `publish_id` has no ledger row are never replayed (definition 1).
2. Keep a full snapshot keyed by fact. Each replayed row replaces its fact's entry; a `retracted` row deletes the entry instead (definitions 2 and 3).
3. Per key, order the snapshot's rows, `value` and `withdrawn` alike, by (`vintage_from`, `vintage_seq`) and give each the next row's `vintage_from` as `vintage_to` (definition 4).
4. Only then keep rows with `vintage_from <= T`, `vintage_to` null or later than T, and `row_kind = value` (definition 5).

The same agent writes the macro and the oracle, so both could share a misreading. Two guards: hand-computed answers for DESIGN 6.4's worked example (V1, S1, V2, S2, S3), a retraction and a withdrawal, checked against both the SQL and the oracle; and the mutants in E2 and E5.

## Timebox

Start 2026-12-04, end 2026-12-06 (2 days).

## Exit criteria

Written before any code. `D` is `spikes/20261204-s5-dbt-sql-property-tests`. Each command runs from the repository root. "Session" means `run.py` from its first statement, before the heavy imports, to the end of its last check, dbt compile included; dependency download and install are a separate step, timed separately. An "example" is one generated history with its list of query instants; only generate-phase examples are counted (hypothesis runs with `database=None`, `deadline=None` and phases generate and shrink only, and prints its seed).

| ID | Criterion | Command | Expected result |
|---|---|---|---|
| E1 | The compiled `as_of(T, S)` macro matches the replay oracle on at least 200 examples, compiled once per session, on histories that reach every case the definitions name, with T and S drawn from recorded boundaries as well as at random (R-17) | `uv run --locked --script D/run.py` | Exit 0. The summary reports `dbt_compile_calls` 1, at least 200 examples, no mismatch, the three hand-computed cases passing, and a non-zero count for each of: queries with S equal to a recorded `published_at` and T equal to a recorded `vintage_from`; rows with no ledger row; `retracted` rows; `withdrawn` rows; facts published more than once; two vintages with the same `vintage_from` and different `vintage_seq`. The largest history has at least 40 rows; median and maximum rows, publishes and keys per example are printed. `session_seconds` is under 60. Otherwise exit 1 |
| E2 | The oracle catches a real fault: the definition 1 visibility predicate `system_from <= S` (the ledger's `published_at`) becomes `system_from < S` | `uv run --locked --script D/run.py --mutant` | Exit 0 and the line `E2 pass: mutant sys-visible killed`, with hypothesis's falsifying example printed. The script applies exactly one replacement to the macro source and exits 2 if it cannot, exits 1 if every example passes (mutant survived), and exits 2 on any error other than an oracle mismatch, so a crash never counts as a kill. If the mutant survives, the generator is fixed inside the timebox |
| E3 | On a GitHub-hosted standard runner, E1's whole session, dbt compile included, finishes in under 60 seconds | The lead pushes the branch and opens a PR; the `pull_request` trigger of `.github/workflows/spikes.yml` (paths limited to `D`) runs E1 and E2. `workflow_dispatch` works only once the file is on `main`. Then `gh run view <run id> --log` | The job succeeds; the log shows `nproc` 4, the install step's time, and for the E1 step both `session_seconds` from `run.py` and the shell's `real` time around `uv run`, each under 60 seconds |
| E4 | The full temporal property suite, projected from the measured time per example with the model below, fits the 60 second budget with at least 100 examples per property (ADR 0016's criterion is the suite, not one macro) | Same session as E1; on the runner, the E3 log | The summary prints `projected_suite_seconds` at 100 examples per property under 60, and `max_pr_examples_per_property`. `run.py` exits 0 only if E1 and E4 both pass. If E4 fails, ADR 0029 adopts the plan's fallback and amends 0016 |
| E5 | Four further mutants are killed too | `uv run --locked --script D/run.py --mutant all` | Exit 0 and one `killed` line for each of: `sys-visible` (E2), `vintage-from` (`vintage_from <= T` becomes `<`), `system-to` (`system_to > S` becomes `>=`), `no-retracted-filter` (retracted rows stay in the slice), `value-before-vintage-to` (rows filtered to `value` before `vintage_to` is derived, so a withdrawal no longer ends the previous vintage). Exit 1 if any survives |

**Suite model for E4.** The SQL property suite of DESIGN 12.3 covers invariants 1 to 5 and 8. Each property is costed in "as_of examples", the measured wall time of one E1 example including generation. The weights are estimates of loads and queries per example, stated here before measuring:

| Property (DESIGN 6.5) | Invariant | Weight |
|---|---|---|
| Change-only selection run twice on the same input appends nothing the second time | 1 | 2 |
| At most one current row per (key, T, S) | 2 | 1 |
| `as_of`, latest, revision history and first release, each against the oracle | 3 | 4 |
| product(T) equals the transform of as_of(inputs, T) | 4 | 2 |
| Rebuild through change-only selection, one vintage at a time, reproduces the current slice | 5 | 5 |
| Corrections leave every earlier slice unchanged | 8 | 2 |
| Total | | 16 |

Projected suite seconds = import time + 2 × dbt compile time (more macros and models to parse) + 16 × N × time per example, with N examples per property. `max_pr_examples_per_property` is the largest N that keeps this under 60.

Recorded with the result, not pass or fail:

- Versions of Python, uv, dbt-core, dbt-duckdb, DuckDB and hypothesis, all pinned in the script's inline metadata and lock file.
- The machine's CPU model and count. Local numbers are labelled local. One local E1 run is restricted to 4 CPUs with `taskset`, with DuckDB's `threads` set to the CPUs the process may use, as a proxy for the runner.
- How dbt compilation is invoked (in-process or subprocess) and how often, and its wall time.
- Per-example time of the test body (mean, median, 95th percentile, maximum), examples per second over the whole hypothesis run, queries per example, and total wall time.

## Out of scope

- Other temporal macros (slice, latest, revision history, first release, change-only selection) and invariants 1, 2, 4, 5 and 8 as tests: projected by E4, not built.
- The stateful `RuleBasedStateMachine` suite (DESIGN 12.3, from M3), which is not part of the 60 second SQL suite.
- Iceberg, Lakekeeper and any dbt model materialisation (spike S3).
- The generated `silver.observations` view, `row_hash`, canonical decimals and conformance.
- Production layout: `transforms/macros/temporal`, the oracle in `k2e-core`, pytest wiring, mypy `--strict` on spike code.
- Pushing the branch or triggering `spikes.yml`; the lead runs E3.

## Review

An independent Opus agent reviewed the first draft (no blocker; four major, four minor findings). Changes made: E4 added so the suite, not one macro, is judged; example size reported with a floor; coverage counters and an exit on a zero count; the oracle order spelled out with hand-computed cases; E3 run through a PR, because `workflow_dispatch` needs the file on `main`, and the runner's CPU count stated; the E2 predicate named; hypothesis settings fixed; the `taskset` run kept with DuckDB's thread count matched; the further mutants made pass or fail as E5.

## Results

Recorded in [002-results.md](002-results.md).
