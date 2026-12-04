# 0016: dbt owns silver and gold; PyIceberg owns commits

- Status: Proposed
- Accepted when: spikes S3 and S5 pass (exit criteria below)
- Date: 2026-12-04

## Context and problem statement

Conformance, revision detection and products are set-based transforms over typed tables. The first design split them: Python temporal logic in `k2e-core`, dbt for products, and the same temporal predicates implemented twice. dbt-duckdb 1.11 cannot write Iceberg through a REST catalog, and only PyIceberg writes Iceberg (0004). Who owns which step, and how does dbt output reach Iceberg?

## Decision drivers

- Temporal logic implemented once, used by silver, gold and the API.
- That logic is proven by property tests against an independent oracle.
- Parsing stays pure Python with golden fixtures.
- One writer, with write-audit-publish under our control.

## Considered options

1. Python core for conformance and revision detection, dbt for gold only.
2. dbt for everything after landing, including parsing.
3. dbt for bronze to silver and silver to gold, output staged, Python commits.
4. dbt v2 Iceberg catalogs, with dbt writing tables directly.

## Decision outcome

Chosen: option 3. Option 4 is the later path, compared in spike S3.

- Python owns fetch, landing, parse to bronze (pure functions over Arrow, pandera-checked), the quality gate and the Iceberg commit.
- dbt owns bronze to silver (conformance, revision detection) and silver to gold (products).
- Temporal SQL lives once, as macros in `transforms/macros/temporal`: change detection, derived intervals, as-of and as-served selection. The API uses the same compiled SQL through views (0014).
- The contract compiler generates one silver model per dataset. Silver models are incremental-append models: each run produces only the rows to append.
- dbt-duckdb reads bronze and silver from Iceberg and writes the rows to append to a transient Parquet staging location. `k2e publish` reads them, appends to the audit branch, runs the checks, fast-forwards `main` and appends the ledger row that publishes them (0008, 0013).
- Products: the dbt model is the only implementation. Product `vintage_from` is the triggering input's `vintage_from`. All periods of affected outputs are recomputed; change-only storage keeps the differences. `gold.product_series_lineage` records each product vintage's exact inputs (`series_key`, `vintage_id`, `publish_id`). A `CorrectionPublished` on an input recomputes, in order, every product vintage with `vintage_from` at or after the earliest affected input `vintage_from` (DESIGN.md section 9.3). Products do not depend on other products in v1.
- Numerics: decimal arithmetic, half-even rounding to a declared output scale before storing and hashing, sum and count rather than `avg`, canonical decimal strings in hashes.
- Tests: hypothesis property tests run the compiled SQL on in-memory DuckDB and compare it with a naive Python replay oracle in `k2e-core`. Product models are also checked against an independent Python recomputation, used only as a test oracle.

```mermaid
flowchart LR
  subgraph PY["Python"]
    FETCH["Fetch and landing"]
    PARSE["Parse to bronze<br/>pandera-checked"]
    PUB["k2e publish<br/>audit branch, checks, commit, ledger"]
  end
  subgraph DBT["dbt"]
    SIL["Bronze to silver<br/>conformance, revision detection"]
    GLD["Silver to gold<br/>products"]
    MAC["Temporal macros<br/>transforms/macros/temporal"]
  end
  STG[("Parquet staging")]
  ORACLE["Python replay oracle<br/>property tests"]
  FETCH --> PARSE --> SIL
  SIL --> STG
  GLD --> STG
  STG --> PUB
  PUB -->|"published silver"| GLD
  MAC --> SIL
  MAC --> GLD
  ORACLE -.->|"checks the compiled SQL"| MAC
```

Option 1 keeps two implementations of the same rules, which drift. Option 2 pushes parsing of SDMX-JSON, CSV with metadata rows and XLSX into SQL, where it is fragile and hard to golden-test. Option 4 removes the staging hop but hands commits to dbt, which conflicts with the single writer and our audit flow.

Spike S3 exit criteria: dbt-duckdb reads Iceberg and stages rows, `k2e publish` commits them, and the comparison with dbt v2 catalogs is recorded. Spike S5 exit criterion: the temporal property suite (hypothesis over compiled SQL on in-memory DuckDB) runs in under 60 seconds in CI. If either spike fails, this ADR is revised before silver or gold models are built on it.

## Consequences

Good:
- One implementation of temporal semantics for transforms and serving.
- The SQL is tested against a simple, obviously correct oracle.

Bad:
- Property tests consume `dbt compile` output, so the test run compiles first.
- Canonical decimal formatting and rounding must match exactly in SQL and Python, or `row_hash` values diverge.
- The staging hop adds IO and a transient location to clean up.
