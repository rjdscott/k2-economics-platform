# 0029: Property tests of compiled temporal SQL: harness and example budget

- Status: Proposed
- Accepted when: the owner accepts (OT4). The spike condition, E3 and E4 of S5 on a GitHub-hosted standard runner, is met ([run 47261500233](https://github.com/rjdscott/k2-economics-platform/actions/runs/47261500233))
- Date: 2026-12-04

## Context and problem statement

ADR 0016 puts the temporal semantics of DESIGN.md section 6.4 once, in dbt macros, and proves them with hypothesis property tests that run the compiled SQL on in-memory DuckDB against a naive Python replay oracle. It waits on spike S5: the temporal property suite (invariants 1 to 5 and 8, DESIGN 12.3) must run in under 60 seconds in CI. S5 ([charter](../spikes/20261204-s5-dbt-sql-property-tests/001-charter.md), [results](../spikes/20261204-s5-dbt-sql-property-tests/002-results.md)) built a prototype `as_of(T, S)` macro and measured it. Locally, a 200-example session, dbt compile included, takes 3.7 to 6.7 seconds; the projected suite takes 21 to 39 seconds at 100 examples per property; five mutants of the macro are all killed. On a GitHub-hosted standard runner (4 CPUs, AMD EPYC 9V74) the session took 7.6 seconds, dbt compile 3.45 seconds of it, at 18.55 ms per example, and the projected suite 36.9 seconds. How should the property tests consume compiled SQL, and how many examples run on PRs and nightly?

## Decision drivers

- The SQL property suite runs in under 60 seconds on a PR, on a standard GitHub-hosted runner (ADR 0016, DESIGN section 4).
- The tests catch faults at the boundaries, where T or S equals a recorded `vintage_from` or `published_at` (R-17 of the M0 plan review).
- The tests check the SQL that runs in production: the SQL dbt compiles, not a re-rendering of it.
- Failures reproduce; tests never hit the network (DESIGN 12.3).
- No new dependency (CLAUDE.md rule 9): dbt-core and dbt-duckdb (0016), DuckDB (0004) and hypothesis (0002) are already decided.

## Considered options

1. Compile once per session, in-process with `dbtRunner`; batch each example's queries into one statement; 100 examples per property on PRs, 1000 nightly.
2. Compile once per property test, or per example.
3. Compile in a separate `dbt compile` step before pytest; tests read `target/compiled/`.
4. Render the macros with plain Jinja, without dbt.
5. As option 1, but one query per (T, S) pair instead of one per example.

## Decision outcome

Chosen: option 1, because it measured fastest, checks the SQL dbt actually produces, and kept every mutant killed.

- **Compile once per session.** A session-scoped fixture runs `dbtRunner().invoke(["compile", ...])` once, on a copy of the dbt project in a temporary directory with its own target and log paths and anonymous usage statistics off. Each compiled analysis under `transforms/` that wraps a temporal macro is a `CREATE MACRO ... AS TABLE` statement, run once on one in-memory DuckDB connection, the same statements that create the table macros of DESIGN section 6.1. S5 measured 1.3 to 2.3 seconds per compile locally and 3.45 seconds on the hosted runner. dbt does not support concurrent invocations in one process, so nothing else invokes dbt in the test process; under pytest-xdist each worker compiles once.
- **Per example.** Reload the small input tables (`delete`, then one multi-row `insert` per table), then send every (T, S) pair of the example as one `UNION ALL` statement and split the rows by query index. Batching cut the time per example by about a third in S5 (8 queries took 5.7 ms as one statement against 12.9 ms one by one).
- **Generator rules.** Histories honour DESIGN 6.3 and 6.4: strictly increasing `published_at`, monotonic (`vintage_from`, `vintage_seq`) with the whole-second rule, `vintage_from` at or before `published_at`, unique facts per publish. They include rows with no ledger row, retractions, withdrawals, facts published more than once, tied `vintage_from` and full payloads. T and S are drawn at random, from recorded boundaries and their 1 microsecond neighbours, and as T = S. Every example also sweeps "latest as served" at each recorded `published_at`, because without the sweep a `system_to > S` to `>=` fault survived 2 of 4 runs (with the first S5 harness, which was not kept). Coverage counters per run fail the test when any of these cases never occurs.
- **Hand-computed cases.** DESIGN 6.3's worked example (V1, S1, V2, S2, S3), a retraction and a withdrawal are explicit test cases checked against both the SQL and the oracle, so a misreading shared by both is caught.
- **Profiles.** hypothesis profile `pr`: `max_examples=100` per SQL property, `deadline=None`, phases generate and shrink, seed and reproduction blob printed. Profile `nightly`: `max_examples=1000`. Time is linear in examples (14.3 ms at 1000, 14.6 ms at 2000 on one machine), so the nightly suite is about 10 times the PR suite, a few minutes.
- **Mutants nightly.** S5 wrote five mutants for `as_of` (`<=` to `<` on system and vintage time, `>` to `>=` on `system_to`, the retracted filter removed, rows filtered to `value` before `vintage_to`). Each temporal macro gets equivalent boundary mutants of its own predicates, written with the macro; the nightly job runs them all and fails if one survives. Not on PRs, because shrinking a failure took up to 63 seconds.
- **Fallback.** If the hosted E4 projection at 100 examples exceeds 60 seconds, the PR count becomes the hosted `max_pr_examples_per_property` rounded down to a multiple of 25, never below 50, and the nightly count stays 1000. Below 50, ADR 0016 is reopened before M2.

```mermaid
flowchart TB
  FIX["Session fixture"]
  DBT["dbt compile, once<br/>in-process dbtRunner"]
  DDL["CREATE MACRO statements<br/>run once on in-memory DuckDB"]
  PROF{"hypothesis profile"}
  PR["pr: 100 examples per property"]
  NIGHT["nightly: 1000 examples per property<br/>plus the five mutants"]
  EX["Each example: generated history,<br/>drawn pairs plus the publish sweep"]
  LOAD["Reload input tables"]
  ONE["One UNION ALL statement"]
  ORACLE["Replay oracle per pair"]
  CMP{"Equal?"}
  FIX --> DBT --> DDL --> PROF
  PROF --> PR --> EX
  PROF --> NIGHT --> EX
  EX --> LOAD --> ONE --> CMP
  EX --> ORACLE --> CMP
```

Option 2 repeats a compile that took 1.3 to 2.3 seconds locally and 3.45 seconds on the hosted runner: per example it is impossible, and per property, about ten of them, it adds about nine compiles, 12 to 31 seconds, to a 60 second budget for nothing. Option 3 keeps dbt out of the test process and suits pytest-xdist, but a test run can silently use stale compiled SQL when the step is skipped; it is the upgrade path if in-process compilation becomes a problem. Option 4 is fastest but tests SQL that dbt never produced (no adapter dispatch, `ref`, `var` or quoting), which defeats the third driver. Option 5 is simpler, but S5 measured it at 1.4 to 1.6 times the time per example, which put the projected suite at 51 to 54 seconds on the slower local cores, too close to the budget.

## Consequences

Good:
- ADR 0016's S5 criterion is met locally and on the hosted runner: the projected suite at 100 examples per property is 21 to 39 seconds locally and 36.9 seconds hosted, and E1's 200-example session is 3.7 to 6.7 seconds locally and 7.6 seconds hosted.
- The oracle is shown to catch real faults: all five mutants are killed, the system-time one on the first example.
- The harness needs no new dependency and runs the same compiled SQL as the API and dbt models.

Bad:
- The hosted margin is moderate, and it rests on one run. The projected suite took 36.9 of 60 seconds there, and the largest PR count that fits is 177 examples per property. The hosted compile, 3.45 seconds, was slower than any local run, and the projection counts it twice; more macros and models make it longer. Hosted runners vary in CPU model, so a slower one narrows the margin; the fallback above covers that. CPU count matters little: DuckDB's thread count changed timings by under 10%.
- The suite projection rests on estimated weights (16 as_of examples per suite example) for properties not built yet; M2 must measure the real suite and revisit the counts.
- A failing property can take over a minute to shrink, so a red PR may exceed the budget.
- `UNION ALL` batching is test-harness code that production queries do not use; a defect that appears only when the macro is called alone would be missed, which the hand-computed cases and single-query checks in M2 must cover.
- dbt-core 1.11.17 was measured; 1.12, the newest 1.x, was not. Changing the dbt version means re-running the timing.
