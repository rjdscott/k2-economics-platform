# K2 Economics Platform: Design Document

| | |
|---|---|
| Status | Draft v0.4 |
| Author | Rob Scott |
| Date | 4 December 2026 |
| Repo | `k2-economics-platform` (standalone monorepo) |
| Package prefix | `k2e` |
| Companion docs | `CLAUDE.md`, `docs/PLAN.md` (milestones, tasks, done-criteria), `docs/adr/` |

---

## 1. Summary

K2 Economics is a contract-driven data platform for Australian and international public economic data. It captures official statistics (ABS and RBA first, then APRA, OECD, BIS and one of ECB or Eurostat, each only where its access terms permit automated access), keeps every vintage it observes with tri-temporal history, conforms them to one model, and serves them through a REST API, a local MCP package for AI agents, bulk exports and a static catalog.

On top of the conformed data it builds **data products**: versioned datasets that combine several sources. v1 ships real interest rates and labour market pulse. v1.1 adds housing affordability and household credit stress. Every product is point-in-time correct: a product as of a past instant uses only input values published by that instant.

Publishers keep no history of past vintages. The platform records vintages from the moment it starts capturing, labels everything earlier as backfill, and never fabricates history (section 7.5). Raw capture starts right after foundations (M1) so history accumulates while the rest is built.

K2 (market data) demonstrates velocity. K2 Economics demonstrates truth over time: revisions, contracts, lineage, quality and stakeholder experience.

### 1.1 Goals

1. **One way to do everything.** One contract format, one adapter port, one storage model, one CLI, one API.
2. **Contract-first.** YAML contracts for sources, datasets, products, codelists and calendars are the source of truth. The compiler generates validation, silver dbt models, dbt tests, DAG specs, API metadata, catalog pages and lineage facets from them.
3. **Tri-temporal and honest.** Every observation carries valid time, vintage time and system time. As-of queries are first class. History the platform did not observe is labelled, never invented.
4. **Scales by configuration.** A new dataset on a known archetype is YAML only. A new archetype is one adapter class plus golden fixtures.
5. **Data products with explicit rules.** Frequency, unit, splice and vintage alignment are declared in the contract and enforced by the compiler.
6. **A catalog people can use.** Search, a chart on every series, a revision viewer, lineage, downloads, code snippets and citations.
7. **Production-grade operations.** Write-audit-publish, forward-only corrections, deterministic rebuilds, SLOs, strict CI and supply chain hygiene.
8. **Light to develop.** Local-first with Docker Compose. Every step runs from the `k2e` CLI without Airflow.
9. **Industry-standard tooling at depth.** Demonstrate industry-standard platform tooling at depth: Airflow, Iceberg, dbt, OpenTelemetry, OpenLineage and Terraform.
10. **Open and verifiable.** The repository is public from the start, every always-true rule is enforced by a check (section 12.4), and supply chain evidence is published (`research/20261204-platform-engineering-best-practices#G-03`, `research/20261204-platform-engineering-best-practices#G-25`).

### 1.2 Non-goals (v1)

- Real-time or sub-daily data.
- Forecasting or econometric modelling (products are transformations, not models).
- User accounts, API keys, private datasets or write access for external users.
- Products defined through the UI, and products that depend on other products.
- Vintage history from before capture started, unless the M0 archive research finds a usable publisher archive (section 7.5).
- A hosted MCP server.
- Redistribution of any data whose licence does not permit it, and automated access to any source whose access terms do not permit it (section 15).
- The IMF. Its terms prohibit automated bulk download without explicit permission, so it is out of v1 scope (owner decision O23); it may return after v1 once written permission is recorded.

### 1.3 Success measures

| # | Measure | Goals | Target | Measurement method and window |
|---|---|---|---|---|
| 1 | Onboard a dataset on an existing archetype | 1, 4 | Under 1 hour; the PR changes only `contracts/` and `tests/fixtures/golden/` | Elapsed time from `k2e new dataset` to green CI, recorded in the PR description; measured for each v1 input in M4 (median) and each OECD, BIS and third-SDMX-publisher dataset in M9 |
| 2 | Onboard a new archetype | 4 | Under 1 working day including golden fixtures | Elapsed working time from first commit to green CI, recorded in the PR description; measured with `rba_table` in M4 and `apra_xlsx` in v1.1 |
| 3 | Generated artefacts match contracts | 2 | Zero differences | CI regenerates committed generated files (section 5.6) and fails on any diff; every PR |
| 4 | Temporal invariants hold | 3 | All 8 invariants in section 6.5 | Property tests on every PR; nightly `k2e verify publishes` count is 0 |
| 5 | Rebuild is deterministic | 3, 7 | Zero differences on the rebuild projection (section 6.4) | Nightly `k2e rebuild` of every dataset and product |
| 6 | Products are point-in-time correct | 5 | Invariant 4 holds; dbt output equals the Python oracle exactly | Property and reconciliation tests on every PR |
| 7 | Freshness | 7 | 95% of announced releases published within 60 minutes of calendar time | Freshness SLI (section 11.2), rolling 90 days, from when the platform is always on (M10) |
| 8 | API latency | 7 | Server-side p95 under 300 ms (95% of requests under 300 ms, section 11.2) | Latency SLI (section 11.2), rolling 28 days; `make bench` is in the M2 done-criteria |
| 9 | Catalog quality | 6 | Lighthouse 90 or more in all four categories; zero axe violations (WCAG 2.2 AA) | Lighthouse CI (mobile emulation, median of 3 runs per page) and Playwright with axe on the home page, the `abs.cpi` dataset page, one `abs.cpi` series page, the `product.real_rates` product page and the status page; every PR that touches `web/` |
| 10 | Agent accuracy | 6 | 90% or more correct; 100% of answers cite a source | Scheduled MCP eval (section 10.2): pinned Claude model, 3 runs, numeric-tolerance grader, mean of the 3 runs, results committed; weekly from M9 |
| 11 | Local footprint | 8 | Peak memory of the core and `airflow` compose profiles together under 4 GB | Sum of peak `docker stats` memory of both profiles: in spike S4 (M0) while a DAG runs the S1 append and read, then during `make e2e-airflow` at the M5 gate and every later gate |
| 12 | Runs without Airflow | 8 | `make e2e` passes on the core profile, which has no Airflow | CI runs `make e2e` on the core profile on every PR |
| 13 | Recovery time | 7 | Platform restore within the 4-hour RTO (section 11.5) | `make restore-drill` prints its elapsed time and fails over the RTO; a monthly scheduled drill against AWS backups from M10, if the owner approves it at M10 (decision O21) (`research/20261204-platform-engineering-best-practices#G-10`) |
| 14 | Published rate-limit contract | 7 | Over 120 requests a minute from one client IP gets a 429 problem with `Retry-After` and `Cache-Control: no-store` (section 10.1) | API test on every PR from M7 (`research/20261204-platform-engineering-best-practices#G-05`) |
| 15 | Repository security evidence | 10 | OpenSSF Scorecard 7.0 or more; zero open CodeQL alerts of high severity | Scorecard workflow on every push to `main` and weekly, results published; checked at every gate from M0 (`research/20261204-platform-engineering-best-practices#G-25`) |

The owner approved these targets (decision O18): Scorecard 7.0 or more with zero high CodeQL alerts (measure 15), the 4-hour platform RTO (measure 13), 120 API requests a minute per IP (measure 14), and, outside this table, 10,000 cells per `/revisions` page (section 10.1) and 30 days of snapshot retention (section 11.5).

API availability (section 11.2) is not a success measure: it is measured only once the platform is deployed on AWS (M10). Locally nothing stands in for it; only latency is measured (measure 8).

---

## 2. Stakeholders and use cases

| Persona | Needs | Primary surfaces |
|---|---|---|
| Economist or analyst | Find a series fast, chart it, compare, see revisions, download, cite | Catalog, exports |
| Developer or quant | Reliable typed API, `as_of` queries for backtests without look-ahead bias | REST API, Parquet exports |
| AI agent | Discover, retrieve and cite data safely | `k2e-mcp`, run locally |
| Data product builder | Compose products from conformed inputs, with lineage and tests | Contracts, dbt, CLI |
| Platform operator | Know what is late, blocked or revised, and why | Status page, Grafana, alerts, runbooks |

**Signature use cases**

Publishers keep no archive of past vintages, so use cases 1, 2 and 5 refer to dates after capture started (M1). If the M0 archive research finds usable archives, archive ingest is added to M2 and these use cases can reach further back.

| # | Use case | Verified by |
|---|---|---|
| 1 | "Show me trimmed mean CPI as it was known on the day of each RBA board meeting since capture started." | Playwright journey on fixtures (M8) |
| 2 | "Plot the real cash rate, and show how CPI revisions published since capture started changed it." | Playwright journey on fixtures (M8) |
| 3 | "Which series feed the labour market pulse product, and were any revised in the last release?" | Playwright journey on fixtures (M8) |
| 4 | "Add the ABS Building Approvals dataflow." YAML only, one PR. | CI test: a Building Approvals contract and golden fixture under `tests/` compile and run end to end on the `sdmx` archetype |
| 5 | Agent: "What was Australia's unemployment rate in the first release for a given month after capture started, and what is it now?" | MCP eval question set (section 10.2) |

For a period whose earliest vintage is a backfill, the first-release half of use case 5 returns an explicit `unknown` (section 6.4).

v1.1 repeats the use case 3 journey on the household credit stress product.

---

## 3. Architecture overview

### 3.1 System context (C4 level 1)

```mermaid
flowchart LR
  subgraph Publishers
    ABS["ABS Data API<br/>SDMX REST"]
    RBA["RBA statistical tables<br/>CSV"]
    APRA["APRA statistics<br/>XLSX, v1.1"]
    INTL["OECD, BIS, ECB or Eurostat<br/>SDMX REST"]
  end
  K2E["K2 Economics Platform"]
  ANALYST["Economists and analysts"]
  DEV["Developers and quants"]
  AGENT["AI agents<br/>through local k2e-mcp"]
  BUILDER["Data product builders"]
  OPS["Operator"]
  ABS --> K2E
  RBA --> K2E
  APRA --> K2E
  INTL --> K2E
  K2E --> ANALYST
  K2E --> DEV
  K2E --> AGENT
  BUILDER -->|contracts and dbt models by PR| K2E
  OPS --> K2E
```

### 3.2 Containers (C4 level 2)

```mermaid
flowchart TB
  PUBS["Publishers<br/>ABS, RBA, APRA, OECD, BIS, ECB or Eurostat"]
  subgraph Control["Control plane"]
    CONTRACTS["contracts/<br/>Source, Dataset, Product,<br/>Codelist, Calendar"]
    COMPILER["k2e contracts build"]
    AIRFLOW["Airflow 3<br/>DAG factory, probe sensors,<br/>asset schedules"]
  end
  subgraph Data["Data plane"]
    CAPTURE["Capture job<br/>GitHub Actions, k2e land"]
    INGEST["k2e ingest<br/>fetch, land, parse"]
    LANDING[("Landing on S3<br/>payloads and fetch log<br/>versioned, Object Lock")]
    BRONZE[("Iceberg bronze")]
    DBT["dbt-duckdb<br/>silver and gold models,<br/>temporal macros"]
    STAGING[("Staging Parquet on S3")]
    PUBLISH["k2e publish<br/>audit branch, checks,<br/>fast-forward, ledger append"]
    TABLES[("Iceberg silver and gold<br/>append-only")]
    LEDGER[("ops.publishes<br/>publish ledger, Iceberg")]
    SYNC["k2e events sync"]
    LAKEKEEPER["Lakekeeper<br/>Iceberg REST catalog"]
    PG[("PostgreSQL<br/>k2e: ingest ledger, outbox,<br/>check results, incidents, leases<br/>lakekeeper, airflow")]
    DOWN["k2e downstream run<br/>products, exports, catalog,<br/>Airflow asset updater"]
  end
  subgraph Serving["Serving plane"]
    API["FastAPI /v1<br/>DuckDB over views"]
    EXPORTS[("Exports on S3")]
    WEB["Catalog<br/>Astro, React islands, Pagefind"]
  end
  MCP["k2e-mcp<br/>local stdio on the user's machine"]
  subgraph Obs["Observability, up-obs profile"]
    OTEL["OTel collector"]
    PROM["Prometheus"]
    GRAF["Grafana"]
    MARQUEZ["Marquez, optional sink"]
  end

  CONTRACTS --> COMPILER
  COMPILER -->|DAG specs| AIRFLOW
  COMPILER -->|silver models, tests, views| DBT
  COMPILER -->|catalog JSON| WEB
  PUBS --> CAPTURE
  PUBS --> INGEST
  AIRFLOW -->|k2e probe, k2e ingest| INGEST
  CAPTURE --> LANDING
  INGEST --> LANDING
  LANDING --> INGEST
  INGEST -->|append| BRONZE
  INGEST -->|ingest ledger states| PG
  INGEST -->|dbt build| DBT
  BRONZE --> DBT
  TABLES --> DBT
  DBT --> STAGING
  STAGING --> PUBLISH
  PUBLISH -->|audit branch, fast-forward main| TABLES
  PUBLISH -->|check results| PG
  PUBLISH -->|append ledger row| LEDGER
  LEDGER --> SYNC
  LANDING -->|fetch log| SYNC
  SYNC -->|outbox events| PG
  PG -->|outbox| DOWN
  DOWN -->|asset events| AIRFLOW
  DOWN -->|product runs| DBT
  DOWN --> EXPORTS
  DOWN -->|rebuild| WEB
  TABLES --- LAKEKEEPER
  LEDGER --- LAKEKEEPER
  LAKEKEEPER --- PG
  TABLES --> API
  LEDGER --> API
  API --> WEB
  EXPORTS --> WEB
  MCP -->|HTTPS| API
  INGEST -.->|OTLP| OTEL
  PUBLISH -.->|OTLP| OTEL
  API -.->|OTLP| OTEL
  OTEL --> PROM --> GRAF
  INGEST -.->|OpenLineage| MARQUEZ
```

The write path in one paragraph: `k2e land` writes raw payloads and fetch-log manifests to landing. `k2e ingest` parses each payload into bronze, then runs the dataset's generated dbt model, which reads bronze and the current silver state and writes the rows to append to staging. `k2e publish` appends those rows to the table's audit branch, runs the checks, fast-forwards `main`, then appends one row to the ledger `ops.publishes`. That ledger append is the publish: rows without a ledger row are invisible. `k2e events sync` turns ledger rows and fetch-log manifests into outbox events, which drive products, exports, the catalog build and Airflow assets.

### 3.3 Architectural principles

1. **Hexagonal core.** Domain logic in `k2e-core` depends on ports. `k2e-storage` and `k2e-adapters` implement them. Everything is testable in memory.
2. **Functional core, imperative shell.** Parsing is a pure Python function over Arrow tables. Conformance and revision detection are declarative SQL: dbt models generated per dataset that call one set of temporal macros. A naive Python replay oracle in `k2e-core` checks that SQL. IO lives at the edges.
3. **Thin orchestration.** Airflow schedules, senses and retries. Every task is one `k2e` command that also runs without Airflow.
4. **One Iceberg writer.** Python writes landing, bronze and every Iceberg commit, through PyIceberg only. dbt computes silver and gold rows but never commits them.
5. **Immutable raw, append-only everything else.** Landing is write-once under Object Lock. Silver, gold and the ledger are append-only, and time intervals are derived, never stored. The current state is rebuildable from landing; system history is not, so it is backed up.
6. **Forward-only corrections.** Published rows are never updated, deleted or rolled back. Mistakes are fixed by appending.
7. **Idempotency everywhere.** Canonical content hashes, the ingest ledger and outbox idempotency keys make every step safe to repeat.
8. **Contracts are the API between producers and consumers.** Changes go through semver and CI diff checks.
9. **Explicit over implicit.** Frequency conversion, units, splices, seasonal adjustment and vintage alignment are declared, never inferred.
10. **Observable by construction.** Every step emits metrics, structured logs, traces and lineage, correlated by `run_id`, `dataset_id` and `vintage_id`.
11. **Twelve-factor config.** Settings come from environment variables validated by `pydantic-settings`. The same images run locally and on AWS.

---

## 4. Technology choices

Versions were checked on 4 December 2026 and are re-verified in the spikes. ADR statuses: 0003, 0004, 0008 and 0016 are Proposed until their spikes pass; 0021 (code licence) is Accepted (owner decision O15); 0005 is Amended by 0013; 0006 by 0026; 0009 by 0024; 0011 by 0020 and 0023; 0012 and 0017 by 0027.

| Concern | Choice | Version (checked 4 December 2026) | ADR | Notes |
|---|---|---|---|---|
| Language | Python 3.12+, TypeScript 5 | | 0002 | `uv` workspace; `pnpm` for web |
| Python quality | ruff, mypy `--strict`, pytest, hypothesis | | 0002 | |
| Orchestration | Apache Airflow | 3.4.0 (Python 3.11 to 3.14) | 0003 | Assets, standard sensors in reschedule mode, no deferrable triggers in v1. Components: api-server, scheduler, dag-processor, LocalExecutor, no triggerer. Own image from Airflow constraints plus the `k2e` wheel. Joins compose in M5 as its own profile `airflow`; the core profile has no Airflow. Docs recommend 4 GB or more (spike S4) |
| Events | Postgres outbox, CloudEvents-shaped envelope | | 0015 | No message broker |
| Raw storage | S3 (MinIO locally), versioned, Object Lock | | 0017, 0018 | Content-addressed payloads plus fetch log |
| Table format | Apache Iceberg | Format v2 | 0004 | |
| Table catalog | Lakekeeper (Iceberg REST) | 0.15.x | 0004 | Apache-2.0, pre-1.0, needs Postgres 15+. Ref operations through its REST API unconfirmed (spike S2) |
| Storage model | Append-only rows, derived intervals, publish ledger; one table per dataset and product behind views | | 0005, 0013, 0014 | |
| Iceberg writer | PyIceberg and Arrow, sole writer | 0.12.0 | 0016 | Branch writes; no `fast_forward_branch` in 0.12.0, so `main` moves with `manage_snapshots().set_current_snapshot(ref_name=...)` after an ancestry check (spike S6; S2 decides the method); no cherry-pick; cannot read equality deletes, so no writer produces them |
| Query engine | DuckDB with the iceberg extension | 2.0.x | 0004 | Extension labelled experimental. Reads a REST catalog and time travels by snapshot id. Reading a named branch unconfirmed, so audits read by snapshot id |
| Transforms | dbt Core with dbt-duckdb | 1.11 (dbt v1) | 0016 | Cannot write Iceberg through a REST catalog, so dbt stages Parquet and `k2e publish` commits (spike S3) |
| Validation | Pydantic v2 (contracts), pandera (bronze) | pandera 0.36 | 0006, 0008 | pandera validates PyArrow tables natively, with no coercion |
| Metadata store | PostgreSQL | 16 | 0019 | Databases `k2e`, `lakekeeper`, `airflow`, and `marquez` in `up-obs` only |
| Adapters | Archetype adapters | | 0007 | |
| API | FastAPI, OpenAPI 3.1 | | 0011, 0023 | Path versioning and deprecation policy in 0023 |
| Agent access | MCP Python SDK, package `mcp`, local stdio | 2.x | 0020 | Not hosted |
| Catalog UI | Astro, React islands, Pagefind, Observable Plot | | 0010 | One chart library |
| Observability | OpenTelemetry (OTLP push for traces and metrics; logs as JSON on stdout read by the Collector), Prometheus, Grafana, Loki | Collector core distribution (host metrics receiver checked at v0.166.0) | 0009, 0024 | Backends in the `up-obs` profile; semantic conventions per 0024 |
| Lineage | OpenLineage; Marquez as an optional sink | Marquez 0.50.0 (October 2024; releases stalled) | 0009 | The catalog does not depend on Marquez |
| Infrastructure | Terraform | | 0012, 0017 | Landing bucket in M1 (ADR 0017 is its cost model); everything else after the M10 cost-model ADR |
| CI | GitHub Actions | | 0002, 0022 | Section 12.4; ruleset, CODEOWNERS and bot identity in 0022 |
| Repository | Public on GitHub from the start; code under Apache-2.0 | | 0027, 0021 | Section 12.7 |
| Build provenance | GitHub artifact attestations, SLSA Build Level 2 target | | 0025 | Section 12.5 |
| Contract interoperability | ODCS v3.2.0 export | | 0026 | Section 5.6 |

**Spikes (M0).** Each is timeboxed to 2 days, has runnable exit criteria, and records its result as an ADR under the number reserved for it in the M0 work plan (0029 to 0033, listed in `docs/adr/README.md`).

| Spike | Exit criteria | If it fails | Informs |
|---|---|---|---|
| S1 Write path | A script creates a partitioned, sorted table with PyIceberg through Lakekeeper on MinIO, appends rows, reads identical rows from DuckDB through the REST catalog, and reads back `k2e.*` snapshot summary properties unchanged | Revisit ADR 0004 | 0004 |
| S2 Write-audit-publish | A script appends to an `audit` branch, reads the audit snapshot by id from DuckDB, fast-forwards `main`, shows the behaviour when another commit lands on `main` first, and confirms Lakekeeper ref support | Ledger-gated visibility without branches (section 8.2) | 0004, 0008 |
| S3 dbt write path | dbt-duckdb reads Iceberg bronze and silver and writes staged Parquet, and `k2e publish` commits it; as evidence only, the same flow is compared with dbt v2 Iceberg catalogs in the spike sandbox | The spike record says so and the owner decides. dbt writing Iceberg would break rule 13 (one writer), so it is not a fallback agents may adopt | 0016 |
| S4 Airflow footprint | Peak `docker stats` memory of the core stack plus Airflow (the components above), while a DAG runs the S1 append and read, is under 4 GB. Enough to accept ADR 0003; M5 re-measures during `make e2e-airflow` | Revisit ADR 0003 before M5; a failed M5 re-measure also reopens it | 0003 |
| S5 Property-testing compiled dbt SQL | Hypothesis runs the compiled temporal SQL on in-memory DuckDB against the replay oracle, and the temporal suite finishes in under 60 seconds on a standard GitHub Actions runner | Revisit ADR 0016 before M2 | 0016 |

---

## 5. Contracts

Contracts live in `contracts/` and are validated against a JSON Schema generated from the Pydantic models in `packages/k2e-contracts`.

### 5.1 Contract kinds

| Kind | Folder | Purpose |
|---|---|---|
| `Source` | `contracts/sources/` | Publisher: archetype defaults, base URL, licence, access terms, attribution, politeness limits |
| `Dataset` | `contracts/datasets/` | One publisher dataset: structure and series key order, `series_aliases`, ingest completeness and scope, schedule, quality, SLA, serving, licence narrowing |
| `Codelist` | `contracts/codelists/` | Conformed vocabulary (FREQ, UNIT, ADJUSTMENT, REGION, OBS_STATUS, MEASURE_TYPE, ...) with source mappings |
| `Calendar` | `contracts/calendars/` | Hand-maintained scheduled release times: one contract per source, `contracts/calendars/{source}.yaml`, with id equal to the source id |
| `Product` | `contracts/products/` | Derived dataset: inputs with units and splices, alignment, transform, outputs, quality, SLA |

### 5.2 Example: source contract

```yaml
apiVersion: k2e/v1
kind: Source
id: abs
version: 1.0.0
title: Australian Bureau of Statistics
archetype: sdmx
base_url: https://data.api.abs.gov.au/rest/
licence:
  id: CC-BY-4.0
  url: https://www.abs.gov.au/website-privacy-copyright-and-disclaimer
  confirmed: true
  confirmed_on: 2026-12-04
  evidence: ABS copyright page states CC BY 4.0 for website material
  redistribution: permitted         # permitted | not_permitted; real fixture bytes need permitted (section 12.5)
access_terms:                       # automated access, separate from the redistribution licence (section 15)
  automated_access: permitted       # permitted | permission_required | forbidden
  max_requests_per_hour: null       # the publisher's stated limit, read from its page by a person; null if none stated
  evidence: ABS Data API user guide; no API key since 29 November 2024 (illustrative, recorded in M0.9)
  confirmed_on: 2026-12-04
attribution: "Source: Australian Bureau of Statistics"
politeness:
  max_requests_per_minute: 20
  timeout: PT30S
  max_retries: 4
```

Text fields such as `title`, `attribution` and `evidence` must contain a non-space character, so blank `evidence` confirms neither a licence nor access terms.

### 5.3 Example: dataset contract (illustrative; codes confirmed against the ABS structure in M2)

```yaml
apiVersion: k2e/v1
kind: Dataset
id: abs.cpi
version: 1.0.0
title: Consumer Price Index, Australia, monthly
description: >-
  ABS dataflow CPI 2.0.0. Complete monthly CPI from the October 2025 reference
  month; base period September 2025 = 100.
owner: rob
source: abs                         # licence and attribution come from the Source
third_party_content: false
archetype: sdmx
tags: [prices, inflation]

ingest:
  flow_ref: ABS,CPI,2.0.0           # agency, dataflow, version; a new version is a contract change
  completeness: full                # each fetch returns the whole scope
  scope:
    key: all                        # SDMX key filter
    periods: {from: null, to: null} # everything the publisher serves
  incremental: null                 # full fetches only (section 7.6)
  schedule:
    calendar: abs                   # the source's Calendar contract, referenced by source id
    fallback_poll: "0 */6 * * *"

structure:                          # dimension order is the series key order
  dimensions:
    - {id: MEASURE, role: measure_type, maps_to: k2e:MEASURE_TYPE}
    - {id: INDEX,   role: concept,      codelist: source}
    - {id: TSEST,   role: adjustment,   maps_to: k2e:ADJUSTMENT}
    - {id: REGION,  role: geography,    maps_to: k2e:REGION}
    - {id: FREQ,    role: frequency,    maps_to: k2e:FREQ}
  attributes:
    - {id: UNIT_MEASURE, role: unit,            maps_to: k2e:UNIT}
    - {id: UNIT_MULT,    role: unit_multiplier}
    - {id: OBS_STATUS,   role: status,          maps_to: k2e:OBS_STATUS}
    - {id: BASE_PERIOD,  role: base_period}
  period_anchor: start              # SDMX period labels name the start of the period
  value: {precision: 18, scale: 6}  # validation bound only; storage is decimal(38,12)

series_aliases:                     # alias: key codes in dimension order
  headline_yoy: "3.10001.10.50.M"
  trimmed_mean_yoy: "3.999903.20.50.M"

quality:                            # standard checks are always generated (section 8.1)
  blocking:
    - codes_in_codelist: [TSEST, REGION, FREQ, OBS_STATUS]
  warning:
    - row_count_change: {max_pct: 20}
    - revision_magnitude: {max_abs: {percent: "0.5", index: "1.0"}}  # absolute units per conformed unit
    - series_discontinued: {}       # evaluated on full payloads only

sla:
  freshness_after_release: PT60M
  expected_cadence: P1M

serving:
  public: true                      # allowed: Source licence confirmed, third_party_content false
  featured_series: [headline_yoy, trimmed_mean_yoy]
```

Exact decimals in contracts, such as the `max_abs` thresholds above, are written as quoted strings: an unquoted YAML decimal loads as a binary float and can lose digits before validation, so the contract models reject a float (ADR 0028).

A dataset with an incremental fetch declares `completeness: partial` and:

```yaml
  incremental:
    mode: updated_after             # SDMX updatedAfter
    overlap: PT24H
    full_fetch_every: P7D
```

A dataset may narrow its source licence with `licence_override` (same shape as `Source.licence`). It may never widen it.

`Source.access_terms` records whether the publisher permits automated access, separately from the redistribution licence. `k2e contracts lint` and `k2e land` refuse a source whose `automated_access` is not `permitted` or that has no `evidence` and `confirmed_on`. `politeness` may never exceed `max_requests_per_hour` (`research/20261204-platform-engineering-best-practices#G-01`).

### 5.4 Example: product contract (illustrative; RBA table ids and aliases confirmed in M4)

```yaml
apiVersion: k2e/v1
kind: Product
id: product.real_rates
version: 1.0.0
title: Australian real interest rates
owner: rob
description: Ex-post real cash rate and real 10-year government bond yield, monthly.
inputs:
  - as: cash
    dataset: rba.f1
    series: [cash_rate_target]
    unit: percent
    method: last                    # daily to monthly: last observation in the month
  - as: bond
    dataset: rba.f2
    series: [gov_bond_10y]
    unit: percent
    method: mean                    # daily to monthly: sum over count
  - as: cpi
    series: [headline_yoy, trimmed_mean_yoy]
    unit: percent
    splice:                         # contiguous, non-overlapping period ranges
      - {dataset: abs.cpi_q, to: 2025-09, method: step}           # quarterly value held for each month
      - {dataset: abs.cpi, from: 2025-10, method: as_published}
alignment:
  target_frequency: M
  partial_periods: exclude          # a month that has not ended is left out
  join: complete_only               # emit a month only when every referenced input has it
transform: dbt:products.real_rates  # the single implementation
outputs:
  - id: real_cash_rate_headline
    unit: percent
    scale: 4
    description: Cash rate target at month end minus headline CPI, year-ended change.
  - id: real_cash_rate_trimmed
    unit: percent
    scale: 4
    description: Cash rate target at month end minus trimmed mean CPI, year-ended change.
  - id: real_bond_10y
    unit: percent
    scale: 4
    description: Monthly mean 10-year government bond yield minus trimmed mean CPI, year-ended change.
quality:
  blocking: [no_lookahead, lineage_complete]  # standard checks are always generated (section 8.1)
sla:
  freshness_after_input_release: PT90M
serving:
  public: true                      # allowed only if every input dataset may be public (section 15)
```

Every alias a product references (`cash.cash_rate_target`, `cpi.trimmed_mean_yoy`, ...) must be declared in the `series_aliases` of each dataset that serves it, so both `abs.cpi_q` and `abs.cpi` declare `headline_yoy` and `trimmed_mean_yoy`.

### 5.5 Example: calendar contract (illustrative dates)

File `contracts/calendars/abs.yaml`:

```yaml
apiVersion: k2e/v1
kind: Calendar
id: abs                             # equals the source id
version: 1.0.0
entries:                            # scheduled_at is local time in the entry's IANA timezone
  - {dataset_id: abs.cpi, scheduled_at: "2027-01-27T11:30", timezone: Australia/Sydney, note: "December 2026 reference month"}
  - {dataset_id: abs.cpi, scheduled_at: "2027-02-24T11:30", timezone: Australia/Sydney}
```

Each entry names one dataset of the source, the scheduled release instant as a local time with an explicit IANA timezone, and an optional note.

### 5.6 What the compiler generates

`k2e contracts build` generates the following from the contracts. Generated files are never hand-edited.

| Output | Path | Committed |
|---|---|---|
| JSON Schema for contracts | `contracts/schema/` | Yes |
| OpenAPI document (exported from the FastAPI app, which embeds contract enums) | `services/api/openapi.json` | Yes |
| pandera schemas for bronze | `build/pandera/` | No |
| Silver dbt models (one incremental-append model per dataset, calling the temporal macros), dbt sources and generic tests | `build/dbt/` | No |
| DuckDB union views `silver.observations` and `gold.product_observations` | `build/sql/` | No |
| Airflow DAG specs for the DAG factory | `build/dags/` | No |
| OpenLineage dataset facets (schema, ownership, licence) | `build/lineage/` | No |
| Catalog JSON (dataset, series and product pages) | `build/catalog/` | No |
| Contract docs (Markdown) | `build/docs/` | No |
| ODCS v3.2.0 export per dataset and product (from M8; ADR 0026) | `build/odcs/{id}.odcs.yaml` | No |

Committed generated files start with a "generated, do not edit" marker. CI regenerates them and fails on any difference, so reviewers see JSON Schema and OpenAPI changes in the diff. Everything under `build/` is regenerated by the make targets and CI.

The ODCS export maps schema, quality (as ODCS `library` and `custom` rules) and SLA (`latency`, `frequency`); temporal fields go under custom properties. CI validates each file against the pinned ODCS v3.2.0 JSON Schema, and the catalog links it. The claim is "validates against ODCS v3.2.0", not "compliant" (`research/20261204-platform-engineering-best-practices#G-33`).

`k2e contracts lint` checks, among others: every contract validates; every source has confirmed access terms that permit automated access (section 5.2); `serving.public: true` requires a confirmed source licence and `third_party_content: false` (and, for a product, that every input dataset passes the same rule); product references `{as}.{alias}` resolve; input and output units match (section 9.4); no product depends on another product; splices are contiguous; each calendar's id is a source id and its entries name only declared datasets of that source, each with an IANA timezone; an incremental dataset declares `completeness: partial` and has a publisher-side update time.

### 5.7 Versioning and change control

- Contracts use semver. `k2e contracts diff --base origin/main` classifies changes:
  - **Major (breaking):** removed dimension or series; changed type; any change to key dimensions, their order or their codes; changed meaning of a code; removed alias.
  - **Minor:** new series, alias, optional attribute or codelist entry.
  - **Patch:** descriptions, labels, tags, docs, calendar entries.
  - **`Source` contracts:** a change to `archetype`, `licence.id`, `licence.redistribution`, `access_terms.automated_access` or `access_terms.max_requests_per_hour` is major; a change to documentation fields is patch, and `confirmed_on` and `evidence` in `licence` and `access_terms` are documentation fields, so re-reading a publisher's terms is a patch; any other change is minor.
- CI fails if the version bump is lower than the classified change.
- v1 serves one version of each contract. A breaking change ships with a deprecation notice in the catalog and API, and, when series keys change, a `key_mapping` (old key to new key) in the new contract version. The API answers an old key with a 301 redirect to the new key, `Deprecation` and `Link: <notice>; rel="deprecation"` headers, then `Sunset` once removal is scheduled and 410 after the 12-month window (section 10.1, ADR 0023). Rows stored under old keys stay as they are. The catalog shows each dataset's contract version history, built from `k2e contracts diff` (`research/20261204-platform-engineering-best-practices#G-16`).
- **Attribute-only changes are a reconform, not a vintage.** A contract change that touches only attributes or code mappings (for example a new optional attribute or a changed mapping) is a system-time reconform. It is applied with `k2e correct <id> --reason <text>` and published as kind `correction` (section 8.3): it appends superseding `silver.series` rows, and observation rows only where `row_hash` changes. It never creates a new vintage (`audits/20261204-design-docs#D20`).
- **Source drift.** At ingest, the structure id, version and structure `payload_id` recorded in the fetch log are compared with the contract. A difference opens a blocking `source_drift` incident with a suggested contract diff. Label-only changes (for example ABS renaming "Weighted average of eight capital cities" to "Australia") do not block. The CPI collection change (section 7.2) is the reference test case.

---

## 6. Data model

### 6.1 Layers and tables

| Layer | Physical location | Written by | Content | Mutability |
|---|---|---|---|---|
| Landing | S3 `landing/{source}/{dataset}/{sha256}.{ext}` | `k2e land` | Exact response bytes; the key is storage identity only | Write-once (conditional put); versioned bucket with Object Lock |
| Fetch log | S3 `landing/{source}/{dataset}/fetches/{yyyy}/{mm}/{fetch_id}.json` (UTC month of `received_at`) | `k2e land` | One manifest per HTTP fetch (section 7.3) | Write-once |
| Bronze | Iceberg `bronze.{source}_{dataset}` | `k2e ingest` | Parsed, typed, long format, source codes; one append per fetch and parser version | Append-only; internal, never served |
| Staging | S3 `staging/{table}/{run_id}/*.parquet` | dbt-duckdb | Rows to append for one run | Deleted by `k2e maintain` after 7 days |
| Silver | Iceberg `silver.obs_{source}_{dataset}` | `k2e publish` | Conformed observations (section 6.3) | Append-only |
| Silver | Iceberg `silver.series` | `k2e publish` | Series metadata versions (section 6.3) | Append-only |
| Gold | Iceberg `gold.{product}` (for example `gold.real_rates`) | `k2e publish` | Product observations, same row shape as silver | Append-only |
| Gold | Iceberg `gold.product_series_lineage` | `k2e publish` | Exact input set per product vintage (section 9.3) | Append-only |
| Ledger | Iceberg `ops.publishes` | `k2e publish` | One row per publish | Append-only |
| Exports | S3 `exports/{dataset}/{vintage_id}/{publish_id}/` | `exports` outbox consumer | Parquet, CSV, XLSX (latest vintage only), `datapackage.json` (section 10.3) | Write-once |

`{dataset}` in export paths is a dataset id or a product id. Silver and gold tables are partitioned by `year(vintage_from)` and sorted by (`series_key`, `period_start`, `vintage_from`, `vintage_seq`); spike S1 confirms this layout.

The medallion flow, with the writer of each step as in the table above: Python writes landing and appends bronze; dbt-duckdb computes silver and gold rows into staging but never commits; `k2e publish` commits silver, gold and the ledger through PyIceberg, the only Iceberg writer (section 3.3, principle 4).

```mermaid
flowchart LR
  PUB["Publisher APIs and files"]
  LANDING[("Landing and fetch log<br/>S3, write-once")]
  BRONZE[("Bronze<br/>bronze.{source}_{dataset}")]
  STAGING[("Staging Parquet<br/>staging/{table}/{run_id}/")]
  SILVER[("Silver<br/>silver.obs_{source}_{dataset}<br/>silver.series")]
  GOLD[("Gold<br/>gold.{product}<br/>gold.product_series_lineage")]
  LEDGER[("Ledger<br/>ops.publishes")]
  subgraph PY["Python, k2e CLI; PyIceberg is the only Iceberg writer"]
    LAND["k2e land"]
    INGEST["k2e ingest<br/>parse, pandera"]
    PUBLISH["k2e publish<br/>write-audit-publish"]
  end
  subgraph DBT["dbt-duckdb, computes rows, never commits"]
    SMODEL["Silver model per dataset"]
    PMODEL["Product model per product"]
  end
  PUB --> LAND
  LAND -->|"conditional put"| LANDING
  LANDING --> INGEST
  INGEST -->|"PyIceberg append"| BRONZE
  BRONZE --> SMODEL
  SILVER --> SMODEL
  SILVER --> PMODEL
  GOLD --> PMODEL
  SMODEL --> STAGING
  PMODEL --> STAGING
  STAGING --> PUBLISH
  PUBLISH -->|"PyIceberg commit"| SILVER
  PUBLISH -->|"PyIceberg commit"| GOLD
  PUBLISH -->|"ledger append"| LEDGER
```

**Ledger** `ops.publishes`:

| Column | Type | Notes |
|---|---|---|
| `publish_id` | string | Section 6.2 |
| `dataset_id` | string | Dataset or product id |
| `kind` | string | `vintage` or `correction` |
| `vintage_id` | string | For `vintage`, the new vintage. For `correction`, the earliest vintage the correction touches; the full set is the distinct `vintage_id` of its rows |
| `published_at` | timestamptz | The ledger commit time; `system_from` of every row of this publish (section 6.4) |
| `snapshot_id` | long | The `main` snapshot this publish made visible |
| `audit_snapshot_id` | long | The audited snapshot; equal to `snapshot_id` after a fast-forward |
| `check_run_id` | string | Passing `ops.check_results` row for `audit_snapshot_id` |

**Views.** The contract compiler generates the DuckDB union views. The temporal table macros are compiled once from the dbt macros in `transforms/macros/temporal`; the API and dbt models use the same SQL.

| Name | Kind | Returns |
|---|---|---|
| `silver.observations` | view | Every silver row that has a ledger row: union of all `silver.obs_*` tables inner-joined to `ops.publishes` on `publish_id`, with `dataset_id`, `system_from` and `system_to` added |
| `gold.product_observations` | view | The same over all `gold.{product}` tables |
| `silver.series_breaks` | view | Breaks per (`series_key`, `period_start`): base-period changes in `silver.series` (kind `rebase`) and observations whose `obs_status` has the `break` flag in `k2e:OBS_STATUS` (kind `publisher_flag`) |
| `k2e_slice(S)` | table macro | The system slice at S (section 6.4), with `vintage_to` derived |
| `k2e_as_of(T, S)` | table macro | As-of result |
| `k2e_revisions(S)` | table macro | Revision history, withdrawn rows and rebases marked |
| `k2e_first_release(S)` | table macro | First release per period, `unknown` when the earliest vintage is a backfill |

**Operational tables** in the Postgres database `k2e`, schema `ops`:

| Table | Key | Other columns | Purpose |
|---|---|---|---|
| `ops.ingest_ledger` | (`fetch_id`, `parser_version`, `contract_version`) | `run_id`, `dataset_id`, `state`, `canonical_hash`, `vintage_id`, `publish_id`, `watermark`, `error`, `updated_at` | Resumable, idempotent processing (section 7.3) |
| `ops.outbox` | `event_id` | `type`, `subject` (dataset or product id), `idempotency_key` (unique: `{type}:{publish_id}` or `{type}:{fetch_id}`), `envelope` (jsonb, CloudEvents-shaped), `created_at` | Events (section 7.4) |
| `ops.outbox_deliveries` | (`event_id`, `consumer`) | `delivered_at` | Consumer progress |
| `ops.check_results` | `check_run_id` | `target_id`, `layer` (`bronze`, `silver`, `gold`), `audit_snapshot_id` (null for bronze), `outcome` (`pass`, `fail`), `blocking_failures`, `warnings`, `results` (jsonb, one entry per check), `finished_at` | Audit evidence |
| `ops.incidents` | `incident_id` | `kind`, `target_id`, `severity` (`sev1`, `sev2`, `sev3`; section 11.4), `run_id`, `opened_at`, `resolved_at`, `summary`, `details` (jsonb) | Status page, alerts, runbooks |
| `ops.leases` | `resource_id` | `holder`, `run_id`, `acquired_at` | Visible record of advisory-lock leases (section 7.4) |

Incident kinds: `blocked_vintage`, `source_drift`, `check_warning`, `unaudited_publish`, `rebuild_mismatch`, `capture_gap` (a dataset's newest fetch-log manifest is older than twice its fallback poll interval; opened from M5, section 7.4), `late_release` (a calendar entry is more than 60 minutes past its `scheduled_at` with no publish of its dataset), `slo_breach`.

**How the main tables relate.** Key columns only. Entity ids stand for: `silver_obs`, every `silver.obs_{source}_{dataset}` table; `silver_series`, `silver.series`; `gold_product`, every `gold.{product}` table (same row shape as silver, `payload_id` and `fetch_id` null); `gold_product_series_lineage`, `gold.product_series_lineage`; `ops_publishes`, the Iceberg ledger `ops.publishes`; `fetch_log`, the fetch-log manifests in landing (section 7.3); `landing_payload`, the landing blobs; and `ops_ingest_ledger`, `ops_check_results`, `ops_outbox` and `ops_outbox_deliveries`, the Postgres tables of the same names. Every silver and gold row joins `ops.publishes` on `publish_id`, and a row without a ledger row is invisible (section 6.4). Outbox events are derived from ledger rows and fetch-log manifests, keyed by `idempotency_key` (section 7.4).

```mermaid
erDiagram
  landing_payload ||--o{ fetch_log : "payload_id"
  fetch_log ||--o{ ops_ingest_ledger : "fetch_id"
  fetch_log ||--o{ silver_obs : "fetch_id"
  ops_check_results ||--o| ops_publishes : "check_run_id"
  ops_ingest_ledger }o--o| ops_publishes : "publish_id"
  ops_publishes ||--o{ silver_obs : "publish_id"
  ops_publishes ||--o{ silver_series : "publish_id"
  ops_publishes ||--o{ gold_product : "publish_id"
  ops_publishes ||--o{ gold_product_series_lineage : "publish_id"
  ops_publishes ||--o| ops_outbox : "VintagePublished or CorrectionPublished"
  fetch_log ||--o| ops_outbox : "PayloadLanded"
  ops_outbox ||--o{ ops_outbox_deliveries : "event_id"
  landing_payload {
    string payload_id PK
  }
  fetch_log {
    string fetch_id PK
    string run_id
    string dataset_id
    string payload_id FK
    timestamptz received_at
  }
  ops_ingest_ledger {
    string fetch_id PK, FK
    string parser_version PK
    string contract_version PK
    string run_id
    string state
    string canonical_hash
    string vintage_id
    string publish_id FK
  }
  ops_check_results {
    string check_run_id PK
    string target_id
    long audit_snapshot_id
    string outcome
  }
  ops_publishes {
    string publish_id PK
    string dataset_id
    string kind
    string vintage_id
    timestamptz published_at
    long snapshot_id
    long audit_snapshot_id
    string check_run_id FK
  }
  silver_obs {
    string series_key PK
    date period_start PK
    timestamptz vintage_from PK
    int vintage_seq PK
    string publish_id PK, FK
    string vintage_id
    string row_kind
    string row_hash
    string payload_id FK
    string fetch_id FK
  }
  silver_series {
    string series_key
    string dataset_id
    string vintage_id
    timestamptz vintage_from
    int vintage_seq
    string publish_id FK
    string attr_hash
  }
  gold_product {
    string series_key PK
    date period_start PK
    timestamptz vintage_from PK
    int vintage_seq PK
    string publish_id PK, FK
    string vintage_id
    string row_kind
  }
  gold_product_series_lineage {
    string product_id
    string product_series_key
    string product_vintage_id
    string publish_id FK
    string input_series_key
    string input_vintage_id
    string input_publish_id FK
  }
  ops_outbox {
    string event_id PK
    string type
    string subject
    string idempotency_key
    timestamptz created_at
  }
  ops_outbox_deliveries {
    string event_id PK, FK
    string consumer PK
    timestamptz delivered_at
  }
```

`PK` marks only keys the text defines: the `unique_fact` columns for observation rows (section 8.1), the keys in the operational table above, and the identifiers that name one object or row (`payload_id`, `fetch_id`, `publish_id`, `check_run_id`). `input_publish_id` also references `ops.publishes`; it is the input dataset's latest publish at compute time (section 9.3).

### 6.2 Identifiers

| Identifier | Format | Example |
|---|---|---|
| Dataset id | `{source}.{dataset}` | `abs.cpi`, `rba.f1` |
| Product id | `product.{name}` | `product.real_rates` |
| Series key | `{dataset_id}:{code1}.{code2}...`: source codes in contract dimension order, each percent-encoded (so a `.` inside a code becomes `%2E`) | `abs.cpi:3.10001.10.50.M` |
| Product series key | `{product_id}:{output_id}`, then `.{code}` for each product dimension | `product.real_rates:real_cash_rate_trimmed` |
| Series alias | Declared per dataset in `series_aliases`; referenced in products as `{as}.{alias}` | `cpi.trimmed_mean_yoy` |
| Vintage id | `{dataset_id}@{vintage_from as YYYYMMDDTHHMMSSZ}-{vintage_seq}`; safe in URLs and object keys | `abs.cpi@20261126T003000Z-0` |
| Payload id | Lowercase hex SHA-256 of the raw bytes | |
| Fetch id, run id, publish id, check run id | UUIDv7 | |

Any change to key dimensions, their order or their codes is a major contract change and needs a `key_mapping` (section 5.7).

### 6.3 Tri-temporal model

| Axis | Stored columns | Derived columns | Meaning |
|---|---|---|---|
| Valid time | `period_start`, `period_end`, `freq`, `period_source` | | The period the observation describes |
| Vintage time | `vintage_from`, `vintage_seq`, `vintage_id`, `vintage_from_precision`, `vintage_origin` | `vintage_to` | From when the publisher showed this value (as early as the platform can prove, never earlier) until the next vintage of the same period |
| System time | `publish_id` | `system_from` (the ledger's `published_at`), `system_to` | When the platform started serving this fact, and when a later publish superseded it |

**Example: one observation revised, then corrected.** Take one series key of `abs.lf` and its March period (valid time: `period_start` to `period_end`). The instants happen in the order V1, S1, V2, S2, S3. The publisher first shows 4.1 from V1, and the platform publishes it at S1. At V2 the publisher revises March to 4.2, but a parser bug stores 4.3, published at S2. After the fix, `k2e correct` appends 4.2 for the same fact at S3 (section 8.3). A revision starts a new vintage, so the earlier value stays with the earlier vintage. A correction starts a new system time, so what the platform served before S3 stays reproducible. `vintage_to` and `system_to` are derived, never stored (section 6.4).

```mermaid
sequenceDiagram
  participant P as Publisher
  participant K as k2e ingest and correct
  participant T as silver.obs_abs_lf
  participant L as ops.publishes
  Note over P,L: One key, the March period. Instants in order V1, S1, V2, S2, S3
  P->>K: V1, first release of March, 4.1
  K->>T: append r1, value 4.1, vintage_from V1
  K->>L: append publish p1, published_at S1
  Note over T,L: r1 is visible from S1, its system_from. Latest March is 4.1
  P->>K: V2, March revised to 4.2
  K->>T: append r2, value 4.3 from a parser bug, vintage_from V2
  K->>L: append publish p2, published_at S2
  Note over T,L: r1 gets vintage_to V2, derived. As of T between V1 and V2, March stays 4.1. Latest is 4.3
  K->>K: parser fixed, k2e correct
  K->>T: append r3, value 4.2, same fact as r2
  K->>L: append publish p3, kind correction, published_at S3
  Note over T,L: r2 gets system_to S3, derived. As served at S between S2 and S3, latest was 4.3. Latest now is 4.2
```

| Question | Answer |
|---|---|
| As of T between V1 and V2, at any S from S1 | 4.1 (r1) |
| Latest, as served at S between S2 and S3 | 4.3 (r2) |
| Latest, now | 4.2 (r3) |

**Observation row** (`silver.obs_{source}_{dataset}`; `gold.{product}` has the same shape). All instants are timestamptz in UTC with microsecond precision. No `_to` column is ever stored.

| Column | Type | Notes |
|---|---|---|
| `series_key` | string | Section 6.2 |
| `period_start` | date | First day of the period |
| `period_end` | date | Last day of the period |
| `freq` | string | Conformed `k2e:FREQ` code. Where the key has a dimension with role `frequency`, it is that dimension's conformed code |
| `period_source` | string | The publisher's period label as received |
| `value` | decimal(38,12), nullable | Exactly as published, not scaled by `unit_mult`. Null for suppressed values and for `withdrawn` and `retracted` rows |
| `unit_mult` | int | The publisher's power-of-ten multiplier, applied at serving time |
| `obs_status` | string, nullable | Conformed `k2e:OBS_STATUS` code |
| `row_kind` | string | `value`; `withdrawn` (the publisher removed the observation); `retracted` (a platform correction saying this vintage did not change this key after all) |
| `vintage_id` | string | |
| `vintage_from` | timestamptz | Rule below |
| `vintage_seq` | int | Rule below |
| `vintage_from_precision` | string | `exact`, `calendar` or `observed` |
| `vintage_origin` | string | `live`, `backfill` or `archive` |
| `publish_id` | string | Joins `ops.publishes`. A row whose `publish_id` has no ledger row is invisible |
| `payload_id` | string, nullable | Landing payload. Null in gold |
| `fetch_id` | string, nullable | Fetch-log entry. Null in gold |
| `row_hash` | string | Change detection (rule 2 below) |
| `parser_version` | string, nullable | Null in gold |
| `contract_version` | string | Dataset or product contract version |

The contract's `value.precision` and `value.scale` are a validation bound, not the storage type.

**Series metadata** `silver.series`: `series_key`, `dataset_id`, `codes` (map of dimension id to conformed code), `source_codes` (map), `freq`, `unit` (conformed `k2e:UNIT` code), `base_period` (nullable), `title`, `aliases` (list), `vintage_id`, `vintage_from`, `vintage_seq`, `publish_id`, `attr_hash`. A row is appended when `attr_hash` changes. The version in effect at (T, S) follows the same rules as observations. Product series metadata comes from the compiled product contract.

**Storage rules**

1. **Change-only.** A row is appended for a (`series_key`, `period_start`) only when its `row_hash` differs from the key's current row (its latest-vintage row in the current system slice), or when the key has no current row. Unchanged values extend implicitly.
2. **Row hash.** `row_hash` is `h1:` plus SHA-256 over a versioned field list: the value in base units (`value` times 10 to the power `unit_mult`) as a canonical decimal string (section 6.6), the conformed `obs_status`, the conformed unit including base period, and `row_kind`. The prefix names the field-list version. Comparisons recompute both sides under the current version, so a version change creates no spurious revisions. A presentation-only change, such as a different `unit_mult` with the same base-unit value, is not a revision.
3. **Withdrawals.** Only a `full` payload implies `withdrawn` rows: one for each key inside its scope whose current row is a `value` row and which is missing from the payload. An observation the publisher explicitly deletes (SDMX `action=Delete`) becomes a `withdrawn` row in any payload.
4. **One vintage per run.** A fetch run (all fetches sharing a `run_id`) forms at most one vintage, published in one commit, even when it has several payloads. A payload that arrives in a later run, even for a release already published, belongs to that later run's vintage; only `k2e correct` changes a published vintage (section 8.3).
5. **Origin.** Rows in the first vintage that contains their series key are `backfill`. Rows in later vintages are `live`. Rows from a publisher archive are `archive`.

**`vintage_from` rule.** `vintage_from` is the earliest instant the value is known to have been public, never earlier. The candidate is the first that applies:

1. `exact`: a full publisher timestamp for the release, from the payload or headers (`release_info`, section 7.1). Date-only values do not qualify.
2. `calendar`: the scheduled time of the resolved calendar entry, if the run is the first vintage after that entry, was first observed after the scheduled time, and no fetch between the scheduled time and this run returned the previous content.
3. `observed`: the latest `received_at` among the run's data fetches.

Dataset vintages are monotonic: the effective `vintage_from` is the later of the candidate and the dataset's previous `vintage_from`.

**`vintage_seq` rule.** `vintage_seq` is per dataset. It is 0 when no earlier vintage of the dataset has the same `vintage_from` instant, and otherwise one more than the highest `vintage_seq` among the earlier vintages that do. Instants are compared at whole-second precision, the precision of the vintage id, so vintage ids are unique. Vintages of a dataset are totally ordered by (`vintage_from`, `vintage_seq`). Product vintages follow section 9.3 instead.

### 6.4 Query semantics

The rules below define every read. They are implemented once, as dbt macros in `transforms/macros/temporal`, compiled into the table macros in section 6.1, and property-tested against a naive replay oracle in `k2e-core` (section 12.3).

**Terms.** For a row r: its *key* is (`series_key`, `period_start`); its *fact* is (`series_key`, `period_start`, `vintage_from`, `vintage_seq`); `sys(r)` is the `published_at` of its `publish_id` in `ops.publishes`.

**Publish order.** `published_at` is the ledger commit time. Ledger rows are appended one at a time under the `ledger` lease, and `k2e publish` reads the clock under that lease immediately before committing the append, so every `published_at` is strictly later than all earlier ones. Publishes are therefore totally ordered by `published_at`, and no two rows of one fact can tie on system time. `unique_fact` (section 8.1) rules out two rows of one fact in one publish. Vintages of a dataset are totally ordered by (`vintage_from`, `vintage_seq`). No tie-breaker is needed beyond these orders.

**Definitions.**

1. *Visible at S:* r is visible at S when its `publish_id` has a ledger row and `sys(r) <= S`. Rows on `main` without a ledger row are invisible to every query.
2. *`system_from`* of r is `sys(r)`. *`system_to`* of r is the smallest `sys(r')` over rows r' that have a ledger row, the same fact and `sys(r') > sys(r)`, or null when there is none.
3. *System slice at S*, `Slice(S)`: the rows visible at S with `system_to` null or later than S, minus rows with `row_kind = retracted`. A retracted row supersedes its fact and removes it, so the key's previous vintage applies again. The *current system slice* is `Slice(now)`.
4. *`vintage_to`* of r in `Slice(S)`: the `vintage_from` of the next row of the same key in `Slice(S)` ordered by (`vintage_from`, `vintage_seq`), or null for the last.
5. *As of (T, S)*: rows of `Slice(S)` with `vintage_from <= T`, `vintage_to` null or later than T, and `row_kind = value`.

Every row has `vintage_from <= system_from`, because a value is published after it is observed. Hence:

| Query | Definition |
|---|---|
| Latest at S | As of (S, S): every row of `Slice(S)` with `vintage_to` null and `row_kind = value` |
| As of vintage T | As of (T, now) |
| As served at system time S | As of (T, S), with T defaulting to S |
| Revision history of a key at S | All rows of the key in `Slice(S)` ordered by (`vintage_from`, `vintage_seq`), including `withdrawn` rows; rebase vintages flagged from `silver.series_breaks` |
| First release of a key at S | The first row of the key in `Slice(S)` by (`vintage_from`, `vintage_seq`). If its `vintage_origin` is `backfill`, the answer is `unknown` |
| Compare first and latest | `unknown` whenever the first release is `unknown` |

**Inputs.** S defaults to now and T defaults to S. A date-only T or S means the end of that day in Australia/Sydney. The API resolves S to the earlier of the requested S and the latest `published_at` in `ops.publishes` at query time, so a later publish can never change an answer already given. The resolved T and S are echoed in provenance.

**History start.** `history_starts_at` of a series is its earliest `vintage_from`. A query with T earlier than `history_starts_at` returns the problem response `before-history-start` (section 10.1), not an empty result.

**Rebuild projection.** Rebuild equivalence (invariant 5) compares the current system slice projected to (`series_key`, `period_start`, `vintage_from`, `vintage_seq`, `period_end`, `freq`, `value`, `unit_mult`, `obs_status`, `row_kind`). The projection excludes facts whose current row is `retracted`, which `Slice(now)` already does. `silver.series` is compared on (`series_key`, `vintage_from`, `vintage_seq`, `attr_hash`). System timestamps and superseded system slices are not reproducible by rebuild; they are backed up (section 11.5).

### 6.5 Invariants (property-tested)

1. Re-ingesting canonically identical content with the same parser and contract version is a no-op.
2. For any (`series_key`, `period_start`, vintage instant T, system instant S) there is at most one current row.
3. `as_of(T, S)` equals the result of a naive full-snapshot replay oracle.
4. For every T, product(T) equals the transform applied to `as_of(inputs, T)`. This rules out both look-ahead and stale inputs.
5. A rebuild from landing plus the fetch log reproduces the current system slice exactly (projection in section 6.4).
6. Every published snapshot has a passing blocking-check result that references its audit snapshot.
7. Every gold row traces to at least one landing payload.
8. Published rows are never updated or deleted. Every correction, including one to vintage time, is an appended supersession; prior system slices are unchanged.

Invariant 4 is evaluated on a system slice in which the product's consumer has processed every input publish.

| # | Enforced by |
|---|---|
| 1 | Ingest ledger and canonical hash (section 7.3); property test that replays duplicate fetches |
| 2 | `unique_fact` and `one_current_row` checks; property test; property test `test_vintage_seq_total_order` (the `vintage_seq` rule, section 6.3, gives every vintage of a dataset a distinct (`vintage_from`, `vintage_seq`) and a distinct vintage id) |
| 3 | Property test: compiled temporal SQL against the replay oracle |
| 4 | Property test over generated input histories; `no_lookahead` check |
| 5 | Nightly `k2e rebuild`; `make rebuild`; `make e2e` |
| 6 | Publish precondition (section 8.2); nightly `k2e verify publishes` |
| 7 | `lineage_complete` check; `/v1/lineage` integration test |
| 8 | `k2e-storage` exposes only `append` for silver, gold and `ops.publishes`; property test that every earlier slice is unchanged after corrections |

### 6.6 Conformance, periods and numbers

- **Codelists.** `contracts/codelists/` defines conformed vocabularies. Each dataset maps source codes to conformed codes; unmapped codes fail `codes_in_codelist`. Mapping is by code, never by label. `k2e:OBS_STATUS` entries carry two flags, `suppressed` and `break`, and include the code `provisional`.
- **Geography.** REGION conforms to ASGS state and territory codes plus `AUS`; international data to ISO 3166.
- **Units.** Conformed `k2e:UNIT` codes. Percent and percentage points are distinct. Index units carry their base period in `silver.series.base_period`.
- **Periods.** A period is canonical as (`freq`, first day, last day). Contracts declare `period_anchor: start | end` (which day a publisher's date label names; RBA monthly dates name the end of the month) and `fiscal_year_start` (month and day, for example `07-01`) where fiscal periods occur. The bronze check `period_canonical` enforces canonical `period_start` and `period_end`.
- **Numeric determinism.** Text parses straight to Decimal. XLSX doubles convert through their shortest round-trip representation, then to Decimal. Arithmetic is decimal with half-even rounding to the declared output scale before storing and hashing. Means are computed as sum and count, never `avg`. Hashes use canonical decimal strings: no exponent, no trailing fractional zeros, no trailing decimal point, `-0` written as `0`.
- **Rebase.** A vintage in which a series' base period changes is classified as a rebase. It must cover every open period of the series (every period whose current row is a `value` row), or the vintage blocks (`rebase_complete`). Rebases are excluded from `revision_magnitude` and shown distinctly in the revision viewer.
- **Frequency conversion** happens only in products, only with declared methods (section 9.4).

---

## 7. Ingestion

### 7.1 Archetype adapters

Adapters do network IO and pure parsing only. They never touch S3, Iceberg or Postgres; the shell in `k2e-cli` writes landing and the fetch log.

```python
class SourceAdapter(Protocol):
    archetype: ClassVar[str]

    def discover(self, contract: DatasetContract) -> DatasetStructure: ...
    def probe(self, contract: DatasetContract, last: FetchRecord | None) -> ProbeResult: ...
    def fetch(self, contract: DatasetContract, request: FetchRequest) -> Iterator[FetchRecord]: ...
    def parse(self, record: FetchRecord, body: bytes, contract: DatasetContract) -> pa.Table: ...  # pure
    def release_info(self, record: FetchRecord, body: bytes) -> ReleaseInfo: ...                  # pure
```

- `FetchRequest`: mode (`full` or `incremental`), watermark and scope.
- `FetchRecord`: the fetch-log fields (section 7.3) plus the response body.
- `probe` compares the publisher's current state with `last`, the dataset's latest fetch record whose run reached `published` or `unchanged`, and returns whether new content is likely. It writes nothing.
- `parse` returns the bronze table in source codes.
- `release_info` returns an exact publisher release timestamp, or none.

| Archetype | Sources | Probe | Notes |
|---|---|---|---|
| `sdmx` | ABS Data API, OECD, BIS, and a third SDMX publisher (ECB or Eurostat, chosen in PLAN M0.10b) | `updatedAfter` query since the watermark with `detail=serieskeysonly` | One adapter for SDMX REST; per-source quirks in the `Source` contract. The SDMX message version is asserted only from fixture evidence |
| `rba_table` | RBA statistical tables | Conditional GET when the response carries validators, otherwise a full GET compared by canonical hash | CSV with metadata rows Title, Description, Frequency, Type, Units, Source, Publication date, Series ID |
| `apra_xlsx` | APRA monthly ADI statistics (parse in v1.1; raw files captured from M1) | Full GET compared by canonical hash | Wide workbooks; sheet and range mapping in the contract |
| `ckan` | data.gov.au (v2) | | |
| `rest_json` | Generic JSON APIs (v2) | | JSONPath mapping in the contract |

### 7.2 Source facts (checked 4 December 2026)

These are re-verified in the spikes and pinned by golden fixtures.

- **ABS Data API.** Base `https://data.api.abs.gov.au/rest/`, queries `/data/{flowRef}/{dataKey}`. No API key (removed 29 November 2024). Still labelled Beta. Returns XML, JSON or CSV and accepts `updatedAfter` and `lastNObservations`. The live JSON response was SDMX-JSON 2.0 from a .Stat v8 backend. `meta.prepared` is the request time and changes on every request, so raw bytes never repeat; this is why vintages are detected by canonical content hash, not payload hash. HTTP `Last-Modified` is date-only. The API exposes no history of past vintages.
- **ABS CPI.** Complete monthly CPI started on 26 November 2025 (October 2025 reference month), base September 2025 = 100. Dataflow `CPI` is now monthly at version 2.0.0, with data from April 2024. `CPI_M` 1.2.0 (the old monthly indicator) is a frozen legacy flow. `CPI_Q` 1.0.0 (quarterly) was reinstated in April 2026. The region label "Weighted average of eight capital cities" became "Australia". The platform models these as `abs.cpi` (flow `CPI`) and `abs.cpi_q` (flow `CPI_Q`).
- **RBA statistical tables.** CSV with metadata rows Title, Description, Frequency, Type, Units, Source, Publication date, Series ID. Publication date is date-only. Revisions overwrite the file; there are no historical vintages. The "Changes to Statistical Tables" page is active and monitored.
- **Licences and access terms.** Section 15. The OECD request limit is unverified (OECD pages refused automated fetches on 4 December 2026), so it is a contract value read from the OECD page by a person, never a hard-coded number.

### 7.3 Ingestion flow

**Fetch log.** One manifest per HTTP fetch at `landing/{source}/{dataset}/fetches/{yyyy}/{mm}/{fetch_id}.json`, where `{yyyy}/{mm}` is the UTC month of `received_at`:

| Field | Meaning |
|---|---|
| `fetch_id` | UUIDv7 |
| `run_id` | Groups the fetches of one `k2e land` run; a run forms at most one vintage |
| `dataset_id` | |
| `kind` | `data` or `structure`; structure messages are landed like data |
| `request` | Method, URL and query parameters; never credentials |
| `received_at` | When the response body was fully received |
| `headers` | Response headers filtered through the allowlist |
| `payload_id` | SHA-256 of the body; the blob is at `landing/{source}/{dataset}/{payload_id}.{ext}` |
| `completeness`, `scope` | `full` or `partial`, and the key filter and period window requested |
| `calendar_entry` | Resolved calendar id (the source id), dataset id and scheduled instant in UTC, or null |
| `structure` | For data fetches: structure (DSD) id, version and structure `payload_id` |

**Ingest ledger states** (`ops.ingest_ledger.state`): `landed`, `parsed`, `audited`, `published`, `unchanged`, `rejected`. The last three are terminal and are skipped. Any other state resumes at the failed stage. Because the key includes `parser_version` and `contract_version`, a new parser or contract version creates a new ledger row that starts again from `landed`.

The states of one ingest-ledger row, with the steps below and in section 8.2 that move it. A blocking failure (bronze checks at `landed`, silver checks at `parsed`) leaves the row where it is and halts later runs of the dataset until a fix or `k2e reject` (section 8.3).

```mermaid
stateDiagram-v2
  [*] --> landed : ledger row created for the fetch
  landed --> parsed : parse, pandera checks, bronze append
  parsed --> unchanged : same canonical hash as the latest published run, or no rows to append
  parsed --> audited : blocking checks pass on the audit snapshot
  audited --> published : ops.publishes row appended
  landed --> rejected : k2e reject after a blocking failure
  parsed --> rejected : k2e reject after a blocking failure
  published --> [*]
  unchanged --> [*]
  rejected --> [*]
```

**`k2e ingest <dataset>`** holds the dataset lease throughout:

1. **Land.** Run `k2e land`: fetch, put each payload with a conditional write (an existing key is a no-op), write the fetch-log manifests. Skipped with `--no-fetch`.
2. **Select pending runs.** Fetch-log runs later than the dataset's latest run in a terminal state, oldest first. Processing stops at the first run that fails, so later runs wait behind a blocked vintage (section 8.3). For each pending fetch, create the ledger row for the current versions at `landed` if absent, and resume at its state.
3. **Parse.** Parse each data payload (pure), validate with pandera, append to bronze. The append carries `k2e.fetch_id` and `k2e.parser_version` in its snapshot summary and is skipped when such a snapshot already exists. Bronze rows carry `fetch_id`, `payload_id` and `parser_version`; later steps read a run's bronze rows by its `fetch_id`s and the current `parser_version` only, so an earlier parse of the same payload is never read. State `parsed`.
4. **Canonical hash.** Compute the canonical content hash of the run: SHA-256 over the run's bronze rows for its scope, sorted, normalised to canonical decimal strings, without volatile header fields such as `meta.prepared`. If the dataset's latest `published` run has the same scope, parser version, contract version and hash, and no correction has been published for the dataset since that run, the run is `unchanged`. The comparison base is always the latest published run, never a `rejected`, `unchanged` or unpublished one.
5. **Stage.** Allocate the vintage identity (section 6.3) and a `publish_id`, then `dbt build` the dataset's generated silver model with them as vars. The model writes the rows to append to staging. If there are no observation rows to append, the run is `unchanged`: `silver.series` rows alone never form a vintage (section 5.7).
6. **Publish.** `k2e publish` (section 8.2): `audited` after the checks pass, `published` after the ledger append.
7. **Events.** Run `k2e events sync`.

One run as a sequence. The publish is condensed here; section 8.2 shows its steps in full.

```mermaid
sequenceDiagram
  participant AF as Airflow
  participant K as k2e CLI
  participant AD as Adapter
  participant L as Landing and fetch log
  participant PG as Postgres k2e
  participant B as Bronze
  participant D as dbt-duckdb
  participant ST as Staging
  participant I as Iceberg silver
  participant LG as ops.publishes
  AF->>K: k2e probe from calendar time, reschedule until exit 0
  AF->>K: k2e ingest dataset
  K->>PG: acquire dataset lease
  K->>AD: fetch
  AD-->>K: fetch records
  K->>L: conditional put payloads, write manifests
  K->>PG: ledger state landed
  K->>AD: parse, pure
  K->>B: pandera checks, append rows
  K->>PG: ledger state parsed
  alt canonical hash equals latest published state
    K->>PG: ledger state unchanged
  else content changed
    K->>D: dbt build silver model for the run
    D->>ST: rows to append
    alt no rows to append
      K->>PG: ledger state unchanged
    else rows to append
      K->>I: append to audit branch with k2e summary
      K->>D: dbt tests on the audit snapshot
      K->>PG: write ops.check_results
      alt blocking check failed
        K->>PG: open blocked_vintage incident, run stays parsed
      else all blocking checks passed
        K->>PG: ledger state audited
        K->>I: fast-forward main to the audit snapshot
        K->>LG: append ledger row, this is the publish
        K->>PG: ledger state published
        K->>PG: events sync inserts VintagePublished into ops.outbox
      end
    end
  end
  K->>PG: release lease
```

### 7.4 Scheduling, events and concurrency

**Calendars.** Release times are hand-maintained `Calendar` contracts, one per source at `contracts/calendars/{source}.yaml` (section 5.5), validated by `k2e contracts lint`. A dataset names its source's calendar in `ingest.schedule.calendar`.

**Release detection.** `k2e probe <dataset>` exits 0 when new content is likely, 3 when nothing changed, and any other code on error.

**DAGs.** The DAG factory reads compiled DAG specs and generates:

| DAG | Schedule | Tasks |
|---|---|---|
| `release__{dataset_id}` | Calendar entries (events timetable) | A standard sensor in reschedule mode runs `k2e probe` until exit 0 (6-hour timeout), then `k2e ingest` |
| `poll__{dataset_id}` | Fallback poll cron, or the dataset's landing asset | `k2e ingest` |
| `product__{product_id}` | Any input dataset asset | `k2e downstream run --consumer product:{name}` |
| `outbox_sweep` | Every 5 minutes | `k2e events sync`, then `k2e downstream run --consumer airflow-assets` |
| `nightly_ops` | Daily | From M5: `k2e verify publishes`, `k2e rebuild --namespace <ns>`, `k2e landing verify --freshness`, `k2e maintain`. Added in M10: `pg_dump` of `k2e` and `lakekeeper` to S3 `backups/postgres/{database}/{date}.dump`, and recording the `as_of_system` answers that `make restore-drill` compares (section 14) |
| `exports`, `catalog` | Any dataset or product asset | `k2e downstream run --consumer exports`, `--consumer catalog` |

No deferrable triggers in v1. The fallback poll catches unannounced releases; canonical hashing makes polling safe.

**Events.** `k2e events sync` derives events idempotently: `VintagePublished` and `CorrectionPublished` from ledger rows, `PayloadLanded` from fetch-log manifests. It runs inline after each publish and in `outbox_sweep`.

| Event | Source | Idempotency key | Data |
|---|---|---|---|
| `PayloadLanded` | Fetch-log manifest | `fetch_id` | `dataset_id`, `run_id`, `fetch_id`, `payload_id`, `received_at` |
| `VintagePublished` | Ledger row with `kind = vintage` | `publish_id` | `dataset_id`, `vintage_id`, `vintage_from`, `publish_id`, `published_at` |
| `CorrectionPublished` | Ledger row with `kind = correction` | `publish_id` | `dataset_id`, `publish_id`, affected `vintage_id`s, earliest affected `vintage_from` |

Airflow assets are `k2e://landing/{dataset_id}` (updated on `PayloadLanded`) and `k2e://published/{id}` for each dataset and product (updated on `VintagePublished` and `CorrectionPublished`). Consumers record progress in `ops.outbox_deliveries`: `airflow-assets` (posts asset events through the Airflow REST API), `exports`, `catalog` and one `product:{name}` per product, where `{name}` is the product id without its `product.` prefix (for example `product:real_rates`). `k2e downstream run` without `--consumer` runs every consumer until the outbox is drained, so the whole pipeline runs without Airflow.

The event flow. Events come only from ledger rows and fetch-log manifests. The `airflow-assets` consumer turns them into asset events, and the DAGs those assets schedule run the other consumers through the same `k2e downstream run` command; without Airflow, `k2e downstream run` runs them directly.

```mermaid
flowchart LR
  LEDGER[("ops.publishes<br/>ledger rows")]
  FETCH[("Fetch-log manifests")]
  SYNC["k2e events sync<br/>after each publish and in outbox_sweep"]
  OUTBOX[("ops.outbox")]
  DR["k2e downstream run<br/>progress in ops.outbox_deliveries"]
  AA["airflow-assets consumer"]
  EXP["exports consumer"]
  CAT["catalog consumer"]
  PROD["product:{name} consumer"]
  subgraph AF["Airflow, optional"]
    A1["Asset k2e://landing/{dataset_id}"]
    A2["Asset k2e://published/{id}"]
    POLL["poll__{dataset_id}<br/>runs k2e ingest"]
    PDAG["product__{product_id}<br/>runs the product:{name} consumer"]
    EDAG["exports and catalog DAGs<br/>run those consumers"]
  end
  LEDGER -->|"VintagePublished, CorrectionPublished"| SYNC
  FETCH -->|"PayloadLanded"| SYNC
  SYNC --> OUTBOX
  OUTBOX --> DR
  DR --> AA
  DR --> EXP
  DR --> CAT
  DR --> PROD
  AA -->|"asset event"| A1
  AA -->|"asset event"| A2
  A1 --> POLL
  A2 --> PDAG
  A2 --> EDAG
```

**Concurrency.** One writer per dataset and per product, enforced by a Postgres session-level advisory lock (the lease) on the resource id `dataset:{id}` or `product:{id}`, which the CLI and Airflow both obey. The `ops.leases` row shows the holder; the lock is the authority. Ledger appends take the `ledger` lease. `k2e maintain` takes the dataset lease. Every DAG has `max_active_runs=1`. Vintages of a dataset apply strictly in order.

**Capture job (M1).** `.github/workflows/capture.yml` runs hourly with an OIDC role that can write the landing bucket and cannot delete. The role trusts only the `main` branch of this repository, matched on the subject GitHub actually issues (section 14). It runs `k2e land --due`, which lands every dataset whose fallback poll has fired since its latest fetch, or whose calendar entry was scheduled within the last 3 hours. To find each dataset's latest fetch it lists only the fetch-log prefixes of the current and previous month, so its cost does not grow with history; a dataset with no manifest there is due. `k2e land` needs S3 only; without Postgres it always fetches in full. It refuses any source whose `access_terms` are not confirmed as `permitted` (section 5.2), and it never exceeds the source's `max_requests_per_hour`. APRA workbooks are captured from M1 as raw files only, with no parsing or serving until v1.1 (owner decision O14). ADR 0017 records the runner choice and cost. The job keeps running after M5 as a safety net; Airflow processes its runs through `PayloadLanded` and the `poll__{dataset_id}` DAG.

**Capture watchdog (M1).** `.github/workflows/capture-watchdog.yml` runs `k2e landing verify --freshness` on its own schedule and fails when any dataset's newest fetch-log manifest is older than twice its fallback poll interval. Like `--due`, `--freshness` lists only the current and previous month's prefixes; a dataset with no manifest there is stale. On failure it opens a GitHub issue labelled `capture-gap`; no Postgres is involved. A CloudWatch alarm on the landing bucket (section 14) is the backstop when GitHub scheduling itself stops. Failed runs notify the owner. From M5, `nightly_ops` runs the same check; with the Postgres database `k2e` configured, `k2e landing verify --freshness` writes a `capture_gap` row to `ops.incidents` for each stale dataset.

### 7.5 Backfill and history

- **Honest backfill.** The first vintage of a dataset contains the publisher's whole history. Its rows get `vintage_from` set to the instant the platform first observed them and `vintage_origin = backfill`. No history is fabricated.
- An as-of query before a series' `history_starts_at` returns the `before-history-start` problem response. First-release and compare answers are `unknown` for periods whose earliest vintage is a backfill.
- **Archive research (M0).** A research task checks whether ABS, RBA or third parties keep usable archives of past releases. If one is found, archive ingest is added to M2: archive vintages get `vintage_origin = archive` and a documented release time, and are ingested before the dataset's captured vintages. If none is found, history starts at capture.
- Vintages missed while capture was down are lost for good (section 17).

### 7.6 Completeness, scope and watermark

- `ingest.completeness` (`full` or `partial`) and `ingest.scope` (key filter and period window) are declared in the contract and recorded per fetch in the fetch log.
- Only a full payload implies `withdrawn` for keys missing inside its scope. `series_discontinued` is evaluated only on full payloads.
- Incremental datasets (`ingest.incremental.mode: updated_after`) also get a full fetch every `full_fetch_every` (default `P7D`): `k2e land` fetches in full when the dataset's latest full fetch in the fetch log is older than that. `k2e land --full` forces a full fetch.
- The watermark is the publisher-side update time of the dataset's latest `published` run minus `ingest.incremental.overlap` (default `PT24H`). It advances only when a run reaches `published`. For `sdmx` the publisher-side update time is the `Last-Modified` date at 00:00 Australia/Sydney. It is stored in `ops.ingest_ledger.watermark`.

### 7.7 Politeness and resilience

- Per-source rate limits from the `Source` contract; retries with exponential backoff and jitter up to `max_retries`; a circuit breaker per source.
- The User-Agent names the project and carries the repository URL as its contact, taken from settings. It carries no email address (owner decision O20).
- Conditional requests (`ETag`, `If-Modified-Since`) where the publisher supports them.
- A timeout on every call. No unbounded retries.

---

## 8. Quality and write-audit-publish

### 8.1 Checks

One engine per layer. The standard checks of each layer are always generated; contracts set their parameters and thresholds and add product checks.

| Layer | Engine | Runs on | Standard checks |
|---|---|---|---|
| Bronze | pandera on Arrow | The parsed table, before the bronze append | `schema_conforms`, `period_canonical`, source codes in the structure message |
| Silver | Generated dbt tests | The audit snapshot by snapshot id, plus auxiliary rows with the same `publish_id` | `value_or_status`, `unique_fact`, `one_current_row`, `codes_in_codelist`, `rebase_complete`, `row_count_change`, `revision_magnitude`, `series_discontinued` |
| Gold | Generated dbt tests | As silver | `value_or_status`, `unique_fact`, `one_current_row`, `no_lookahead`, `lineage_complete` |

Silver and gold checks evaluate the slice as it will be after the publish: visible rows plus this publish's rows.

| Check | Severity | Definition |
|---|---|---|
| `schema_conforms` | blocking | Columns and types match the contract |
| `period_canonical` | blocking | `period_start` and `period_end` are the first and last day of the period for `freq` |
| `value_or_status` | blocking | `value` is non-null unless `obs_status` is in the conformed suppressed set or `row_kind` is not `value` |
| `unique_fact` | blocking | (`series_key`, `period_start`, `vintage_from`, `vintage_seq`, `publish_id`) is unique |
| `one_current_row` | blocking | After this publish, invariant 2 holds for every key it touches |
| `codes_in_codelist` | blocking | Every listed dimension maps to a conformed code |
| `rebase_complete` | blocking | A rebase vintage covers every open period of each rebased series |
| `no_lookahead` | blocking | Every input vintage in the product's lineage has `vintage_from` at or before the product vintage's |
| `lineage_complete` | blocking | Every product series written by this publish has lineage rows for its product vintage |
| `row_count_change` | warning | Current rows in the reconstructed vintage scope change by more than `max_pct` from the previous vintage |
| `revision_magnitude` | warning | A revised value moves by more than the threshold for its conformed unit, in absolute units (percentage points for percent units); rebases excluded |
| `series_discontinued` | warning | A key in the previous full payload is missing from this full payload |

A blocking failure stops the publish. A warning publishes, opens a `check_warning` incident and flags the vintage in the catalog.

### 8.2 Write-audit-publish

`k2e publish <id> --run <run_id>` holds the lease of the dataset or product:

1. **Reset** the table's `audit` branch to `main`. This is the only snapshot rollback allowed, and only because the branch was never published.
2. **Auxiliary rows.** Append `silver.series` rows (datasets) or `gold.product_series_lineage` rows (products) to `main` of their tables with this `publish_id`. They stay invisible until the ledger row exists.
3. **Write.** Append the staged rows to the `audit` branch. The snapshot summary carries `k2e.publish_id`, `k2e.dataset_id`, `k2e.vintage_id` and `k2e.kind` for forensics.
4. **Audit.** Run the checks against the audit snapshot (DuckDB reads it by snapshot id) and the auxiliary rows. Write one `ops.check_results` row with `audit_snapshot_id`. If it passes, a dataset run moves to `audited`.
5. **Fast-forward** `main` to the audit snapshot.
6. **Publish.** Under the `ledger` lease, append one row to `ops.publishes` with `published_at`, `snapshot_id`, `audit_snapshot_id` and `check_run_id`. Precondition: `ops.check_results` holds a passing row for that exact `audit_snapshot_id`. This append is the publish act; the rows become visible at `published_at`. State `published`.
7. **Events.** Run `k2e events sync`.

```mermaid
sequenceDiagram
  participant P as k2e publish
  participant PG as Postgres k2e
  participant AUX as silver.series or gold.product_series_lineage
  participant A as Table audit branch
  participant M as Table main
  participant D as DuckDB and dbt tests
  participant LG as ops.publishes
  participant OB as ops.outbox
  P->>PG: acquire the dataset or product lease
  P->>A: 1. reset the audit branch to main
  P->>AUX: 2. append auxiliary rows to main with this publish_id
  P->>A: 3. append the staged rows with k2e summary properties
  P->>D: 4. run the checks on the audit snapshot, read by snapshot id
  D-->>P: check results
  P->>PG: write one ops.check_results row with audit_snapshot_id
  alt a blocking check failed
    P->>PG: open a blocked_vintage incident, no ledger row
  else every blocking check passed
    P->>PG: ingest ledger state audited, datasets only
    P->>M: 5. fast-forward main to the audit snapshot
    P->>PG: acquire the ledger lease
    Note over P,LG: precondition, a passing ops.check_results row for this audit_snapshot_id
    P->>P: read the clock as published_at
    P->>LG: 6. append the ledger row, this is the publish
    P->>PG: release the ledger lease, ingest ledger state published
    P->>OB: 7. k2e events sync inserts the event
  end
  P->>PG: release the dataset or product lease
```

`k2e publish` is idempotent on `publish_id`. A crash after the fast-forward and before the ledger append resumes from `audited`: if `main` already holds the snapshot with this `k2e.publish_id`, only step 6 runs. Rows left on `main` by an abandoned attempt never get a ledger row and stay invisible.

If spike S2 shows branches cannot be read or fast-forwarded through Lakekeeper and DuckDB, the fallback appends directly to `main` and skips steps 1 and 5. Nothing else changes: the ledger append is still the publish, and the precondition still applies.

Consumers never see unaudited data, because queries read only rows with a ledger row and a ledger row needs a passing check result.

**Correctness SLI.** Nightly, `k2e verify publishes` counts ledger rows without a passing `ops.check_results` row for their `audit_snapshot_id`. The target is 0. A non-zero count opens an `unaudited_publish` incident. Compaction snapshots are irrelevant to this count.

### 8.3 Corrections

Published rows are never updated, deleted or rolled back. There is one correction path:

- `k2e correct <id> [--keys <filter>] --reason <text>` recomputes the full chain from landing for the affected keys (every fetch run of the dataset, in order, with the current parser and contract versions), diffs the result against the current system slice, and appends `value` rows for changed facts and `retracted` rows for facts that should not exist. It publishes them through section 8.2 as one publish of kind `correction`, which emits `CorrectionPublished`. Products cascade (section 9.3).
- Parser fixes, conformance fixes and wrong vintage times all use this path. A wrong vintage time is fixed by retracting the facts at the wrong vintage and appending them at the right one.
- **Reconform.** An attribute-only contract change (for example a new optional attribute or a changed code mapping) is a system-time reconform through this path: a publish of kind `correction` that appends superseding `silver.series` rows, and observation rows only where `row_hash` changes. It never creates a new vintage (section 5.7; `audits/20261204-design-docs#D20`).
- **Blocked vintage.** A blocking failure halts later vintages of that dataset until it is resolved, either by shipping a fix (a new parser or contract version gives a new ledger key, and the run resumes) or with `k2e reject <run_id> --reason <text>`, which sets the terminal state `rejected`. Content from a rejected run enters through the next vintage's diff.

The forward-only correction path. Nothing published is updated, deleted or rolled back; earlier system slices stay as they were (invariant 8).

```mermaid
flowchart TB
  TRIGGER["Parser fix, conformance fix, wrong vintage time,<br/>or attribute-only contract change"]
  CORRECT["k2e correct, with --keys and --reason"]
  RECOMPUTE["Recompute the full chain from landing<br/>every fetch run in order, current parser and contract versions"]
  DIFF["Diff against the current system slice"]
  ROWS["Append value rows for changed facts, retracted rows for facts that should not exist,<br/>and superseding silver.series rows for a reconform"]
  WAP["Write-audit-publish, section 8.2"]
  LEDGER["ops.publishes row of kind correction"]
  EVENT["CorrectionPublished"]
  PRODUCTS["Each product consumer recomputes, in order,<br/>every product vintage with vintage_from at or after T0"]
  PCORR["One product publish of kind correction"]
  PRIOR["Earlier system slices unchanged"]
  TRIGGER --> CORRECT --> RECOMPUTE --> DIFF --> ROWS --> WAP --> LEDGER --> EVENT --> PRODUCTS --> PCORR
  LEDGER -.-> PRIOR
```

T0 is the earliest affected `vintage_from` of the correction (section 9.3).

### 8.4 Reconciliation and rebuild

- Each product has an independent Python recomputation, used only as a test oracle; it must equal the dbt output exactly.
- Where a publisher provides totals, components reconcile against them within the publisher's rounding (warning).
- `k2e rebuild --namespace <ns>` rebuilds every dataset and product from landing plus the fetch log into a scratch namespace and compares the rebuild projection (section 6.4) with production. A difference exits non-zero and, when run by `nightly_ops`, opens a `rebuild_mismatch` incident.

---

## 9. Data products

### 9.1 Product principles

- A product is a `Product` contract plus one dbt model in `transforms/models/products/`. The dbt model is the single implementation; the contract `outputs` declare id, unit, scale and description, never a formula.
- Products are reviewed by PR and ship with a methodology note (Markdown next to the contract) rendered in the catalog.
- Products depend only on datasets in v1, never on other products.
- Lineage is kept per product vintage and series in `gold.product_series_lineage`.

### 9.2 Products

Exact input series are confirmed against source structures in M4 (v1) and with the `apra_xlsx` adapter (v1.1).

| Product | Release | Inputs | Outputs | Engineering interest |
|---|---|---|---|---|
| Real interest rates | v1 (M6) | RBA cash rate target and 10-year government bond yield (daily); ABS CPI spliced from `abs.cpi_q` (to 2025-09) and `abs.cpi` (from 2025-10) | Real cash rate (headline and trimmed mean), real 10-year yield, monthly | Daily-to-monthly alignment, CPI splice, CPI revisions flowing through |
| Labour market pulse | v1 (M6) | ABS Labour Force (monthly), Job Vacancies (quarterly), Wage Price Index (quarterly) | Unemployment, participation, underutilisation, vacancy-to-unemployed ratio, wage growth, by state | Large Labour Force revision history, seasonal adjustment variants, mixed frequencies |
| Housing affordability | v1.1 | ABS dwelling values, lending indicators and wages; RBA housing lending rates | Price-to-income, repayment-to-income on a new average loan, by state | Mixed frequencies, state conformance |
| Household credit stress | v1.1 | RBA credit aggregates and lending rates; APRA monthly ADI statistics; ABS household disposable income | Debt-to-income, interest-to-income proxy, credit growth | Three publishers, institution-level APRA data aggregated with care |

**v1 datasets.** These platform ids are used everywhere (contracts, tables, plan tasks). The upstream ids differ in status: the CPI flows (`CPI` 2.0.0, `CPI_Q` 1.0.0) were verified on 4 December 2026 (`docs/research/20261204-publisher-and-tooling-facts/001-findings.md`); every other upstream id below is to confirm in M0.9 and M4. Codes, aliases and RBA table layouts are confirmed in M4 for every dataset.

| Dataset id | Publisher source | Frequency | Used by |
|---|---|---|---|
| `abs.cpi` | ABS dataflow `CPI` 2.0.0 (verified) | Monthly | Real interest rates, from 2025-10 |
| `abs.cpi_q` | ABS dataflow `CPI_Q` 1.0.0 (verified) | Quarterly | Real interest rates, to 2025-09 |
| `rba.f1` | RBA statistical table F1, cash rate target (to confirm in M0.9 and M4) | Daily | Real interest rates |
| `rba.f2` | RBA statistical table F2, government bond yields (to confirm in M0.9 and M4) | Daily | Real interest rates |
| `abs.lf` | ABS Labour Force dataflow, id and version to confirm in M0.9 and M4 | Monthly | Labour market pulse |
| `abs.jv` | ABS Job Vacancies dataflow, id and version to confirm in M0.9 and M4 | Quarterly | Labour market pulse |
| `abs.wpi` | ABS Wage Price Index dataflow, id and version to confirm in M0.9 and M4 | Quarterly | Labour market pulse |
| `abs.building_approvals` | ABS Building Approvals dataflow, id and version to confirm when its fixture is recorded (PLAN M9.5) | Monthly | Signature use case 4 only: its contract and golden fixture live under `tests/` (section 2); not captured or served |

### 9.3 Point-in-time recompute

Each product runs as the outbox consumer `product:{name}` (section 7.4). It processes pending `VintagePublished` events of its inputs in `vintage_from` order, then pending `CorrectionPublished` events.

1. **New input vintage at T.** Compute the product at T: resolve every input as of (T, now), run the dbt model for every period of every output (no dependency windows), diff against the product's current slice, and publish the differences with kind `vintage`. The product vintage has `vintage_from = T` and copies `vintage_from_precision` and `vintage_origin` from the triggering input vintage. If a product vintage at T already exists, the result is published as a correction of it instead.
2. **Lineage.** For every output series, `gold.product_series_lineage` records (`product_id`, `product_series_key`, `product_vintage_id`, `publish_id`, `input_series_key`, `input_vintage_id`, `input_publish_id`): the input vintage in effect at T and the input dataset's latest `publish_id` at compute time, which fixes the exact input state read.
3. **Later product vintages.** When an input event affects input vintages from T0 (the earliest affected `vintage_from` of a correction, or T of a vintage that arrives after later product vintages exist), every existing product vintage with `vintage_from` at or after T0 is recomputed in order, and the differences are appended as one publish of kind `correction`. This keeps invariant 4 true when inputs publish out of order.
4. **Storage.** Change-only storage keeps only the differences.
5. **Backfill.** A new product's consumer has no deliveries, so it processes every input event from the start. Product history is replayed with no extra command.

### 9.4 Alignment rules

| Method | Frequency change | Meaning |
|---|---|---|
| `as_published` | None; input frequency must equal the target | Value used as is |
| `last` | Higher to lower | Last observation in the target period |
| `first` | Higher to lower | First observation in the target period |
| `mean` | Higher to lower | Sum over count of observations in the target period |
| `sum` | Higher to lower | Sum of observations in the target period |
| `step` | Lower to higher | The lower-frequency value held for every target period inside it |

- `alignment.partial_periods`: `exclude` (default) leaves out a target period that has not ended at the product vintage's `vintage_from`; `provisional` includes it with `obs_status = provisional`.
- `alignment.join`: `complete_only` (default) emits a target period only when every referenced input has it; `carry_forward: {max_lag: <ISO 8601 duration>}` uses an input's latest earlier period within `max_lag`.
- **Splices.** An input may list period ranges, each with its own dataset and method. The compiler requires them to be contiguous and non-overlapping. The first period of every range after the first is a series break of kind `splice` on each output series that uses the input, read from the compiled contract and shown with the other breaks.
- **Units.** Each input declares its expected conformed unit and each output declares its unit and scale. The compiler fails on any mismatch.
- **References.** Inputs reference series as `{as}.{alias}`, resolved through the dataset's `series_aliases`. The compiler fails on unresolved references.
- Interpolation is not supported.

---

## 10. Serving

Four surfaces serve the data: the REST API, the local MCP package, bulk exports and the static catalog. The API reads the tables through the generated DuckDB views and temporal table macros (section 6.1), so only rows with a ledger row are ever served. The MCP package calls the public API only. The `exports` and `catalog` outbox consumers write the exports and the site (section 7.4). On AWS (M10), CloudFront serves the site, the exports and the API (section 14).

```mermaid
flowchart LR
  subgraph STORE["Stores"]
    TABLES[("Iceberg silver and gold")]
    LEDGER[("ops.publishes")]
    LINEAGE[("gold.product_series_lineage")]
    FETCHLOG[("Fetch log")]
    OPSPG[("Postgres k2e<br/>ops.incidents, ops.check_results")]
    CAL["Calendar contracts"]
  end
  VIEWS["DuckDB views and table macros<br/>silver.observations, gold.product_observations, k2e_as_of"]
  API["FastAPI /v1"]
  MCP["k2e-mcp<br/>local stdio on the user's machine"]
  EXPC["exports consumer"]
  EXPORTS[("exports/ on S3<br/>Parquet, CSV, XLSX, datapackage.json")]
  CATJSON["Compiled catalog JSON"]
  CATC["catalog consumer<br/>Astro build, Pagefind index"]
  SITE["Catalog static site<br/>with React islands"]
  USERS["Analysts, developers and agents"]
  TABLES --> VIEWS
  LEDGER --> VIEWS
  VIEWS --> API
  LINEAGE -->|"/v1/lineage"| API
  FETCHLOG -->|"/v1/lineage"| API
  OPSPG -->|"/v1/status"| API
  CAL -->|"/v1/releases"| API
  VIEWS --> EXPC
  EXPC --> EXPORTS
  CATJSON --> CATC
  OPSPG -->|"checks per vintage"| CATC
  CATC --> SITE
  SITE -->|"islands call"| API
  SITE -.->|"download links"| EXPORTS
  MCP -->|"HTTPS"| API
  API --> USERS
  SITE --> USERS
  EXPORTS --> USERS
```

### 10.1 REST API (FastAPI, `/v1`)

| Endpoint | Purpose |
|---|---|
| `GET /v1/datasets` | List datasets; filter by `source`, `tag`, `freq` |
| `GET /v1/datasets/{id}` | Contract metadata, licence, latest vintage, quality status |
| `GET /v1/series` | Filter over series metadata: `q` (case-insensitive substring of title or alias), `dataset`, `source`, `freq`, `region` |
| `GET /v1/series/{key}` | Series metadata, `history_starts_at`, breaks, lineage summary |
| `GET /v1/series/{key}/observations` | `start`, `end`, `as_of` (T), `as_of_system` (S), `vintage=latest\|first\|{vintage_id}`, `format=json\|csv\|parquet`. Each row carries `vintage_id`, `vintage_from`, `vintage_to` and `vintage_origin` |
| `GET /v1/series/{key}/vintages` | Vintages of the series in the system slice, with precision and origin |
| `GET /v1/series/{key}/revisions` | Revision triangle for a period range; withdrawn rows and rebases marked; at most 10,000 cells (periods times vintages) per page, cursor-paginated |
| `GET /v1/products`, `GET /v1/products/{id}` | Product metadata, methodology, inputs, outputs |
| `GET /v1/releases` | Upcoming entries from `Calendar` contracts; recent publishes from `ops.publishes`; `since=<instant>` lists every publish after an instant (the cheap "what changed" query) |
| `GET /v1/lineage/{node}` | Upstream and downstream graph for a series key, product id, vintage id or payload id |
| `GET /v1/status` | Freshness per dataset, latest publishes, open incidents |
| `GET /healthz`, `GET /readyz` | Liveness and readiness |

`vintage={vintage_id}` is as of (that vintage's `vintage_from`, S). `vintage=first` returns first releases.

**Conventions**

- OpenAPI 3.1 is generated and committed (`services/api/openapi.json`); oasdiff in CI fails breaking changes.
- Errors use RFC 9457 problem details. `before-history-start` returns 404 with `history_starts_at` in the body.
- Cursor pagination.
- `ETag` is a hash of the normalised query and the dataset's latest `publish_id`. Responses whose resolved S is earlier than the latest `published_at` cannot change and are sent with `Cache-Control: public, max-age=31536000, immutable`; all others with `max-age=60`.
- Every response carries a `provenance` block: source, licence id and URL, attribution, vintage ids, `publish_id`, contract version, resolved T and S, and a ready-to-paste citation. Retrieval time is in the `K2E-Retrieved-At` response header, not the body.
- Read-only and public in v1. No API keys. No side-by-side contract versions (section 5.7).
- **Rate limit.** 120 requests a minute per client IP. Over the limit the API returns a 429 problem with `Retry-After` and `Cache-Control: no-store`; the API guide asks clients to back off. Behind CloudFront the client IP comes from the `CloudFront-Viewer-Address` header (IP and port; the port is stripped, IPv6 is tested), added through an origin request policy; the edge address is never used. Keying an origin-side limiter on that header is our inference, not AWS guidance, so the M10 cost-model ADR also prices an AWS WAF rate-based rule as the alternative (`research/20261204-platform-engineering-best-practices#G-05`).
- **Versioning and deprecation (ADR 0023).** Path versioning. A superseded major version is served for 12 months after its successor. Deprecation is signalled with `Deprecation: @<epoch seconds>` (RFC 9745) and `Link: <notice>; rel="deprecation"`, scheduled removal with `Sunset` (RFC 8594), and removal with 410 and a problem body. Fields are deprecated in a minor release before removal in a major (`research/20261204-platform-engineering-best-practices#G-16`).
- **ALFRED and SDMX users.** The guide "Coming from ALFRED or SDMX" maps `realtime_start`, `realtime_end`, `output_type` 1 to 4, `vintagedates`, `updatedAfter` and `includeHistory` to these parameters (`research/20261204-platform-engineering-best-practices#G-11`).
- **Latency SLI.** Server-side p95 under 300 ms, warm, single series of 5,000 rows or fewer, rolling 28 days. `make bench` runs a scripted benchmark that is part of the M2 done-criteria. If it misses, a read model (per-dataset Parquet sorted by `series_key`, written on publish) is added and recorded in an ADR; Iceberg remains the system of record.

### 10.2 MCP package

`k2e-mcp` (in `services/mcp/`) is a local stdio MCP server built on the `mcp` SDK. Users run it on their own machine (`uvx k2e-mcp`, available from its first release in M9, published to PyPI through Trusted Publishing with no stored token; `research/20261204-platform-engineering-best-practices#G-23`). It is read-only and calls the public API; it has no direct table access and is not hosted.

Tool requirements (MCP specification revision 2026-07-28, pinned in the M9 amendment of ADR 0020): every tool declares an `outputSchema` and returns conforming `structuredContent` with provenance fields; invalid input returns `isError` with text naming the parameter to change; logs go to stderr, and a test runs the server over stdio and fails on any byte on stdout that is not JSON-RPC (`research/20261204-platform-engineering-best-practices#G-18`).

| Tool | Purpose |
|---|---|
| `search_series` | Find series by text, source, frequency, region |
| `get_observations` | Values with optional `as_of`; always returns a citation |
| `compare_vintages` | First release against latest, or between two instants; `unknown` for backfilled first releases |
| `explain_series` | Definition, units, methodology, breaks |
| `get_lineage` | Inputs and outputs of a series or product |
| `upcoming_releases` | What is published next |

- **CI:** deterministic tool-level tests against recorded API responses. No LLM.
- **Eval:** `services/mcp/evals/` holds 30 or more golden questions with expected values and required citations. A weekly scheduled workflow runs them with a pinned Claude model, 3 runs, and a numeric-tolerance grader, and commits results to `services/mcp/evals/results/`. The model API key is a repository secret, and the workflow never runs on pull requests from forks. Targets are in section 1.3.

### 10.3 Bulk exports

The `exports` consumer handles `VintagePublished` and `CorrectionPublished`. Each export is written once to `exports/{dataset}/{vintage_id}/{publish_id}/`:

- `data.parquet` and `data.csv`: the whole dataset as of (that vintage's `vintage_from`, that publish's `published_at`). A correction re-exports the dataset's latest vintage under the correction's `publish_id`.
- `data.xlsx`: only when the export is of the dataset's latest vintage and has 1,000,000 rows or fewer.
- `datapackage.json`: a Data Package v2 descriptor. Each resource gives its path, SHA-256, row count, Table Schema and licences; vintage id, `publish_id`, contract version, attribution and resolved T and S are custom properties (`research/20261204-platform-engineering-best-practices#G-31`).

`exports/{dataset}/latest.json` names the newest export path. It is the only object in `exports/` that is overwritten.

### 10.4 Catalog UI

Astro static pages generated from the compiled catalog JSON, with React islands that call the API. Pagefind provides static search. Charts use Observable Plot. The `catalog` outbox consumer runs the Astro build and the Pagefind index; on AWS (M10) it then syncs the site to S3 and invalidates the changed CloudFront paths.

- **Home:** search, featured products, released this week, upcoming releases.
- **Dataset:** description, source, licence and access terms, structure, series list, quality badge, freshness, release history, earliest captured vintage, contract version history (section 5.7), a link to its ODCS export (section 5.6), and per recent vintage the checks run, their outcomes and warnings, built by the catalog consumer from `ops.check_results` (`research/20261204-platform-engineering-best-practices#G-30`).
- **Series:** chart, revision viewer (vintage slider and fan of vintages, rebases shown distinctly), first-versus-latest toggle (showing `unknown` for backfilled periods), metadata, breaks, downloads, code snippets (curl, Python, R, DuckDB SQL), citation.
- **Product:** methodology, input lineage graph, outputs, SLA and status.
- **Lineage explorer:** graph from `/v1/lineage`, from a product series down to landing payloads and fetch-log entries.
- **Status:** freshness per dataset, recent publishes, open incidents, SLO burn.
- **Guides:** organised in four forms (section 12.6): a tutorial (first as-of query), how-to guides (onboarding a source, backtesting with as-of queries, coming from ALFRED or SDMX), reference (OpenAPI and the contract schema) and explanation (this document) (`research/20261204-platform-engineering-best-practices#G-29`).
- **FAIR self-assessment:** one page assessing the catalog against the 15 FAIR principles; a self-assessment, not a certification.

**Charts.** Every Observable Plot chart has a table view of its data, a one-sentence summary, a CSV link and direct series labels (`research/20261204-platform-engineering-best-practices#G-17`).

**Discovery.** Dataset and product pages embed schema.org `Dataset` JSON-LD generated from the catalog JSON: `name`, `description`, `license` URL from the contract, `distribution.contentUrl` from the latest export, `temporalCoverage`, `variableMeasured` and `version`. The build emits `sitemap.xml` (`research/20261204-platform-engineering-best-practices#G-19`).

**Standards:** WCAG 2.2 AA, Lighthouse 90 or more (section 1.3), dark mode, keyboard navigation, no tracking beyond privacy-preserving page counts.

---

## 11. Observability, lineage and operations

### 11.1 Baseline and signals

The baseline arrives in M0, before any pipeline step: `structlog` with bound context, the OpenTelemetry SDK, and the OpenLineage event model with a file writer (`k2e_lineage.emit`, below). The test helper `assert_emits_signals` in `k2e-observability` asserts that a step emits all four signals (log, metric, trace, lineage event). Backends, dashboards and alerts arrive in M7.

- **Logs:** structlog JSON to stdout, always with `run_id`, `dataset_id`, `vintage_id` and `trace_id`. The OTel Collector reads them with its file log receiver; Python does not export logs over OTLP, because the Python OTel logs SDK is still Development status (ADR 0024).
- **Traces:** OpenTelemetry spans from the Airflow task or CLI command through fetch, parse, stage, check and publish.
- **Metrics:** pushed through OTLP to the OTel collector, which exposes them to Prometheus. Labels on `k2e_*` metrics are limited to `dataset_id`, `source`, `stage` and `severity`. `run_id` and `vintage_id` go on logs, traces and lineage only. Named exception (ADR 0024): metrics from OpenTelemetry instrumentation keep their semantic-convention attributes, such as `http.route`, `http.request.method` and `http.response.status_code` on `http.server.request.duration`. Airflow metrics come from Airflow's own OTel exporter (`research/20261204-platform-engineering-best-practices#G-27`). `assert_emits_signals` exempts a metric only when its meter's scope is named `opentelemetry.instrumentation.*`; every other metric a step records must be named `k2e_*`, so the label rule applies to it.
- **Custom lineage facets** are named `k2e_*` and carry an immutable `_schemaURL` pinned to a git tag.
- **Lineage:** OpenLineage events from every step, written to a local file. Marquez arrives as an optional sink with the `up-obs` profile in M7 (PLAN M7.5); nothing sends events to it before then, and how the `k2e` events reach it is decided in the ADR 0009 amendment, before M7. `k2e_lineage.emit` writes each event's JSON line itself, using the library's event model and serialiser, to the file named by `K2E_LINEAGE_FILE` (default `build/openlineage/events.jsonl`). It does not use the OpenLineage client, so it reads no `openlineage.yml` or `OPENLINEAGE_*` variable, and it has no off switch.

The signal flow, with the backends of the `up-obs` profile:

```mermaid
flowchart LR
  subgraph EMIT["Emitters"]
    CLI["k2e commands<br/>CLI and Airflow tasks"]
    APIS["FastAPI app"]
    AFM["Airflow"]
    DBTE["dbt"]
  end
  STDOUT["JSON logs on stdout<br/>run_id, dataset_id, vintage_id, trace_id"]
  COL["OTel Collector"]
  PROM["Prometheus<br/>alert rules with runbook_url"]
  LOKI["Loki"]
  GRAF["Grafana dashboards"]
  HOOK["Local alert webhook"]
  OL["OpenLineage events"]
  OLFILE["Local file, default<br/>K2E_LINEAGE_FILE"]
  MARQ["Marquez, optional sink, from M7"]
  CLI --> STDOUT
  APIS --> STDOUT
  STDOUT -->|"filelog receiver"| COL
  CLI -->|"OTLP metrics and traces"| COL
  APIS -->|"OTLP, http.server.request.duration"| COL
  AFM -->|"Airflow OTel exporter"| COL
  COL -->|"metrics"| PROM
  COL -->|"logs"| LOKI
  PROM --> GRAF
  LOKI --> GRAF
  PROM -->|"alerts"| HOOK
  CLI --> OL
  AFM -->|"OpenLineage provider"| OL
  DBTE --> OL
  OL --> OLFILE
  OL -.->|"from M7, route decided by then"| MARQ
```

| Plane | Metrics |
|---|---|
| Pipeline | `k2e_step_duration_seconds{stage}`, `k2e_step_failures_total{stage}`, `k2e_fetch_bytes_total{source}` |
| Data | `k2e_freshness_lag_seconds{dataset_id}`, `k2e_rows_appended_total{dataset_id}`, `k2e_revisions_detected_total{dataset_id}`, `k2e_check_failures_total{dataset_id,severity}`, `k2e_unaudited_publishes` |
| Serving | `http.server.request.duration` (FastAPI OpenTelemetry instrumentation, attributes `http.route`, `http.request.method`, `http.response.status_code`) |
| Host (from M10) | Host metrics receiver of the core Collector distribution: CPU, memory, disk and network of the single host (`research/20261204-platform-engineering-best-practices#G-21`) |

Dashboards are provisioned from `ops/grafana/` (platform overview with a USE panel for the host from M10, dataset detail, API, SLOs). Alert rules in `ops/prometheus/rules/` cover SLO burn (section 11.2), late releases, blocked vintages, source drift, capture gaps, unaudited publishes, rebuild mismatches and, from M10, host disk over 80% and sustained memory pressure. Every rule carries a `runbook_url` annotation that points to a runbook file in section 11.4, and a unit test fails when it is missing or points to no file (`research/20261204-platform-engineering-best-practices#G-14`). Local delivery goes to a webhook.

### 11.2 SLOs

| SLO | SLI | Target | Window | Data source |
|---|---|---|---|---|
| Dataset freshness | Announced releases whose `published_at` is within 60 minutes of the calendar `scheduled_at`, divided by all announced releases | 95% | Rolling 90 days, from when the platform is always on (M10) | `ops.publishes`, fetch-log `calendar_entry` |
| Product freshness | Product vintages published within 90 minutes of the triggering input's calendar `scheduled_at`, divided by product vintages triggered by announced releases | 95% | Rolling 90 days, from M10 | `ops.publishes`, `gold.product_series_lineage` |
| Unannounced releases | Count, and median time from first observation to `published_at` | Tracked, no target | Rolling 90 days | `ops.publishes`, fetch log |
| Correctness | Ledger rows without a passing check result for their audit snapshot | 0 | Checked nightly | `k2e verify publishes` |
| Rebuild | Differences on the rebuild projection | 0 | Checked nightly | `k2e rebuild` |
| API latency | Requests answered within 300 ms divided by all requests, server-side, warm, single series of 5,000 rows or fewer (equivalent to p95 under 300 ms) | 95% | Rolling 28 days | `http.server.request.duration` |
| API availability | Successful synthetic probes divided by all probes, one probe every 5 minutes | 99.5% | Rolling 28 days, AWS only (M10) | Synthetic probe; its runner is chosen in the cost-model ADR |

**Burn-rate alerts.** API latency uses multiwindow, multi-burn-rate rules on the ratio above. The thresholds are our derivation from the SRE workbook method for a 95% target (error budget 5%); the workbook gives no table for this target. Page when the slow-request ratio exceeds 72% (14.4 times the budget rate) over both 1 hour and 5 minutes, or 30% (6 times) over both 6 hours and 30 minutes; open a ticket at 5% (1 times) over both 3 days and 6 hours. Each rule needs at least 100 requests in its long window. Availability pages on two consecutive failed probes, because 5-minute probes are too few events for burn-rate windows. Freshness alerts per late release (`late_release`). `promtool test rules` covers every rule (`research/20261204-platform-engineering-best-practices#G-20`).

**Error budget policy** (`research/20261204-platform-engineering-best-practices#G-15`):

1. When an SLO's error budget for its window is spent, the next PRs are reliability work until the budget recovers; milestone work pauses. Gates add no dates (brief O1).
2. A single incident that consumes more than 20% of a budget needs a postmortem.
3. The owner decides disputes about budgets and pauses.
4. Internal targets are the ones in the table above. The status page publishes looser targets than these, so a breach is caught internally first.
5. `k2e slo report` shows the remaining budget for each SLO.

### 11.3 Lineage

- `/v1/lineage` is served from `gold.product_series_lineage` plus `payload_id` and the fetch log: product series, input series and vintages, landing payloads, fetch records.
- OpenLineage events are still emitted by every step (Airflow provider, dbt, custom emitters), with column facets derived from contracts.
- Marquez is an optional sink in the `up-obs` profile. The catalog does not depend on it.

### 11.4 Incidents and runbooks

`ops.incidents` records the kinds listed in section 6.1 and feeds the status page and alerts.

**Severity** (`research/20261204-platform-engineering-best-practices#G-13`). Definitions are specific and measurable; when unsure, use the higher level, and open the incident early.

| Severity | Definition | Incident kinds |
|---|---|---|
| `sev1` | Served data may be wrong or unaudited, or a vintage is permanently lost | `unaudited_publish` (count above 0), `rebuild_mismatch` (any difference), `capture_gap`, and any correction of data already served publicly |
| `sev2` | Data is late or stopped, or a service level is breached, with served data still correct | `late_release`, `blocked_vintage`, `source_drift`, `slo_breach` |
| `sev3` | A warning with no effect on served data | `check_warning` |

**Postmortem triggers.** A postmortem (`/postmortem`, `docs/incidents/`) is required for every `sev1` incident, every capture gap (a permanently lost vintage), every alert that failed to fire when its condition held, any single incident that consumed more than 20% of an error budget (section 11.2), and any defect found after a gate passed.

Runbooks in `docs/runbooks/`, each linked from the alert rules that need it:

- Source drift.
- Blocked vintage: fix and resume, or `k2e reject`.
- Correction: parser fix, conformance fix or wrong vintage time, all through `k2e correct`. Published data is never rolled back.
- Capture gap: confirm the gap, record it in the catalog, restore capture.
- Landing restore: recover a deleted or overwritten landing object from its prior version (M1).
- Restore drill: platform restore (section 14).
- Adding a source.
- Unaudited publish: find the ledger row without a passing check result, re-run its checks, correct if needed.
- Rebuild mismatch: compare the rebuild projection with production and decide between a parser fix and a correction.
- Late release: check probe, capture and ingest for the dataset and publish.
- API SLO burn: latency or availability burn-rate alert.
- Host saturation (M10): disk over 80% or sustained memory pressure on the single host.

### 11.5 Operational state

| Item | Store | Rebuildable | Backup | RPO | RTO |
|---|---|---|---|---|---|
| Landing payloads and fetch-log manifests | S3 landing bucket, versioned, Object Lock | No | Object Lock and versioning; own Terraform state with `prevent_destroy` | 0 for acknowledged writes | 1 hour for one object (landing restore runbook) |
| Iceberg data and metadata (bronze, silver, gold) | S3 tables bucket, versioned | Current slice yes, from landing plus fetch log; system history no | S3 versioning, noncurrent versions kept 30 days | 0 for committed snapshots | 4 hours (platform restore) |
| `ops.publishes` | Iceberg, same bucket | No: `published_at` exists only here | As Iceberg data | 0 for committed snapshots | 4 hours (platform restore) |
| Lakekeeper catalog pointers | Postgres `lakekeeper` | Yes, re-registered from metadata files | Nightly `pg_dump` | 24 hours, 0 after re-registration | 4 hours (platform restore) |
| Platform registry: `ops.ingest_ledger`, `ops.outbox`, `ops.outbox_deliveries`, `ops.check_results`, `ops.incidents`, `ops.leases` | Postgres `k2e` | Partly: outbox events from the ledger and fetch log; ingest states by idempotent re-runs; check results and incidents no | Nightly `pg_dump` | 24 hours | 4 hours (platform restore) |
| Airflow metadata | Postgres `airflow` | Disposable | None | Not applicable | Not applicable (recreated) |

The platform RTO is 4 hours: `make restore-drill` prints its elapsed time and fails when it exceeds the RTO (`research/20261204-platform-engineering-best-practices#G-10`).

`k2e maintain` expires Iceberg snapshots only after their ledger rows exist, compacts files, removes orphan files and deletes staging older than 7 days. It never changes rows. Its parameters are safe for appends it does not lock out (`research/20261204-platform-engineering-best-practices#G-09`): `silver.series`, `gold.product_series_lineage` and `ops.publishes` are appended under many dataset or product leases or the ledger lease, which a dataset lease does not cover, so only retention protects their in-flight writes.

- Orphan-file removal uses `older_than` of at least 3 days, longer than any write.
- Snapshots are kept for at least 30 days, longer than any audit, resume or crash-recovery window.
- Tables set `write.metadata.delete-after-commit.enabled=true`, so old metadata files are removed as new ones commit.
- A test shows that an in-flight append to `silver.series` survives `k2e maintain`.

---

## 12. Engineering practices

### 12.1 Repository layout

```
k2-economics-platform/
  CLAUDE.md  README.md  CHANGELOG.md  Makefile
  LICENSE  SECURITY.md  CONTRIBUTING.md  CODE_OF_CONDUCT.md  CITATION.cff   # section 12.7
  pyproject.toml                 # uv workspace root
  uv.lock
  .claude/skills/                # the 13 practice skills (section 12.6)
  .claude/settings.json          # Claude Code deny rules (section 12.4)
  .github/CODEOWNERS             # owner on every path (section 12.7)
  .github/ISSUE_TEMPLATE/  .github/pull_request_template.md
  .github/workflows/             # ci.yml, capture.yml, capture-watchdog.yml, terraform-plan.yml, codeql.yml,
                                 # dependency-review.yml, scorecard.yml, mcp-eval.yml, release.yml, restore-drill.yml
  contracts/
    sources/  datasets/  products/  codelists/  calendars/
    schema/                      # generated JSON Schema, committed
  packages/
    k2e-contracts/               # Pydantic models, JSON Schema, compiler, diff, lint
    k2e-core/                    # domain logic, IDs, ports, settings, replay oracle
    k2e-storage/                 # S3, Iceberg (PyIceberg) and Postgres implementations of ports
    k2e-adapters/                # archetype adapters
    k2e-quality/                 # pandera checks, publish precondition, k2e verify
    k2e-lineage/                 # OpenLineage emitters
    k2e-observability/           # structlog, OTel setup, assert_emits_signals
    k2e-cli/                     # the k2e command
  services/
    api/                         # FastAPI; openapi.json committed
    mcp/                         # k2e-mcp package, tool tests, evals/
    orchestration/               # Airflow DAG factory; own image
  transforms/                    # dbt project, own environment
    macros/temporal/             # the only home of temporal SQL
    macros/alignment/            # product frequency conversion and splices (section 9.4)
    models/products/             # one model per product
  web/                           # Astro catalog
  ops/
    compose/                     # compose.yaml with core, airflow (from M5) and up-obs profiles
    grafana/  prometheus/  otel/
    scripts/                     # operational scripts (memory measurement, restore drills)
  infra/terraform/
    landing/                     # own state, prevent_destroy (M1)
    platform/                    # after the cost-model ADR (M10)
  tests/
    fixtures/golden/{source}/    # trimmed payloads, scrubbed headers, ATTRIBUTION.md
    fixtures/derived/            # generated from golden fixtures by tests/fixtures/derive.py; never hand-edited
    fixture_server/              # local publisher stand-in
    contracts/  property/  integration/  e2e/  gameday/  bench/
  spikes/                        # throwaway spike code, spikes/YYYYMMDD-slug/ (section 12.6)
  build/                         # generated, not committed
  docs/
    README.md  DESIGN.md  PLAN.md  guides/
    adr/  audits/  reviews/  plans/  research/  spikes/
    rfcs/  handoffs/  retros/  runbooks/  incidents/  gates/
```

### 12.2 Code standards

- Type hints everywhere; mypy `--strict`; no `Any` without a justification comment.
- Docstrings state invariants and side effects.
- Parsing is pure; temporal SQL lives only in `transforms/macros/temporal`; IO sits behind ports.
- No business logic in Airflow DAG files.
- No significant dependency without an ADR.
- Small modules, small PRs, Conventional Commits, one logical change per commit.

### 12.3 Testing strategy

| Level | Tooling | Scope |
|---|---|---|
| Unit | pytest | Pure functions, contract models, compiler, lint rules |
| Property (Python) | hypothesis | Parsing, canonical hash, numeric determinism, `vintage_from` rule, alignment |
| Property (SQL) | hypothesis and in-memory DuckDB | Compiled temporal dbt SQL against the naive replay oracle in `k2e-core`; invariants 1 to 5 and 8 (spike S5 sets the time budget) |
| Property (stateful) | hypothesis `RuleBasedStateMachine` | Operation sequences: land, ingest, crash at each ledger state, resume, publish, correct, maintain and rebuild, checking invariants 1, 2, 5, 6 and 8 against the replay oracle after each step; more examples in the nightly profile (from M3; `research/20261204-platform-engineering-best-practices#G-32`) |
| Golden | Committed fixtures, real or synthetic (section 12.5), and syrupy snapshots | Every adapter parses its fixtures deterministically |
| Private | `make test-private`, owner credentials | Every adapter parses real publisher payloads read from the S3 landing bucket, including those of publishers whose committed fixtures are synthetic; never in CI on pull requests |
| Contract | pytest | Every contract validates, lints and compiles |
| dbt | dbt build and generated tests on DuckDB fixtures | Silver and product models |
| Integration | testcontainers (MinIO, Lakekeeper, Postgres) | Write-audit-publish, ledger, crash resume from `audited`, events sync, leases, rebuild |
| Observability | `assert_emits_signals` | Every pipeline step emits all four signals |
| API | schemathesis and pytest | Schema conformance, ETag, problem responses |
| MCP tools | pytest with recorded API responses, no LLM | Tool contracts and citations |
| MCP eval | Scheduled workflow, pinned Claude model | Agent accuracy; not part of PR CI |
| Web | Playwright, axe, Lighthouse CI | Key journeys, accessibility, performance |
| End-to-end | `make e2e` | Fixtures in, as-of answer out, catalog builds, without Airflow |
| Benchmark | `make bench` | API latency SLI |

Tests never hit the network; the one exception is `make test-private`, which reads the landing bucket and never calls a publisher. The hook tests (`tests/hooks`) run each pre-commit hook against a seeded violation in a scratch repository, using the hook environments that `make bootstrap` installs; on a cold hook cache they skip and never fetch. `make bootstrap` installs both the `pre-commit` and the `commit-msg` hook types. TDD is the default. Coverage floor: 85% of lines across `packages/` and `services/`, enforced in CI.

### 12.4 CI (GitHub Actions)

On every PR (`make ci` runs the same stages locally):

1. `make lint`: `pre-commit run --all-files` (ruff, ruff-format, mypy, prettier, eslint, tsc, yamllint, actionlint, gitleaks, `adr-lint` for ADR headings and statuses, `k2e contracts lint`, and three local checks: `workflow-check` (section 12.5), `image-check` (every Dockerfile `FROM` and compose `image:` pinned by `@sha256:`, every Dockerfile with a non-root `USER`) and `dependency-adr-check` (a PR that adds a direct dependency to a `pyproject.toml` or `package.json` fails unless its description links an ADR; version bumps are exempt)).
2. Generated files: `k2e contracts build` and the OpenAPI export; fail on any diff.
3. Python tests (unit, property, golden, contract) with the coverage gate.
4. Contract diff against `main` with semver enforcement.
5. OpenAPI diff against `main` (oasdiff).
6. dbt build and test on fixtures.
7. Integration tests (testcontainers).
8. `make e2e`.
9. Web build, Playwright, axe and Lighthouse CI.
10. Images: build, SBOM (syft), vulnerability scan (grype), licence check, and a job that installs the `k2e` wheel under Airflow constraints.
11. Commit message lint (Conventional Commits).
12. Security: CodeQL (`codeql.yml`), dependency review (`dependency-review.yml`) and a scan of the locked Python and pnpm dependency sets (section 12.5), from M0.
13. Terraform: `terraform plan` for each changed state with a read-only OIDC role, summary posted on the PR (`terraform-plan.yml`, from M1; the plan role is pre-approved, owner decision O21; `research/20261204-platform-engineering-best-practices#G-22`).

On `main`: release-please opens the release PR and owns `CHANGELOG.md`, with `changelog-sections` mapped to the Keep a Changelog groups (Added, Changed, Fixed, Removed, Security); `/changelog` checks that PR and never writes the file (`research/20261204-platform-engineering-best-practices#G-28`). Images are pushed, referenced by digest and attested (section 12.5). Scheduled: `capture.yml` (hourly, from M1), `capture-watchdog.yml` (from M1, section 7.4), `scorecard.yml` (weekly and on push to `main`, from M0), `mcp-eval.yml` (weekly, from M9) and `restore-drill.yml` (monthly, from M10 if the owner approves it then, owner decision O21; section 14).

```mermaid
flowchart LR
  PR["Pull request"]
  subgraph PRCI["ci.yml and PR workflows, every PR"]
    LINT["1 make lint<br/>pre-commit and local checks"]
    GEN["2 generated files"]
    PYT["3 Python tests, coverage gate"]
    DIFFS["4 contract diff, 5 OpenAPI diff"]
    DBTT["6 dbt build and test"]
    INT["7 integration, 8 make e2e"]
    WEBT["9 web build, Playwright, axe, Lighthouse"]
    IMG["10 images, SBOM, scan, constraints job"]
    MISC["11 commit lint, 12 CodeQL and dependency review,<br/>13 terraform plan"]
  end
  MERGE["Owner merges to main"]
  subgraph MAIN["On main"]
    RP["release-please opens the release PR"]
    PUSH["Images pushed by digest and attested"]
    SC["scorecard.yml"]
  end
  REL["Owner merges the release PR<br/>after /changelog"]
  PR --> PRCI
  PRCI -->|"all required checks pass"| MERGE
  MERGE --> RP
  MERGE --> PUSH
  MERGE --> SC
  RP --> REL
```

**Review enforcement (ADR 0022).** After the root commit of the documents (owner decision O16), every change reaches `main` through a feature branch and a pull request. Agents create feature branches, commit, push branches and open PRs; the owner reviews and merges every PR; agents never merge, never push to `main`, and never change repository settings or visibility (O17). A ruleset on `main`, applied by the owner from M0, requires the CI checks above and blocks force pushes, deletion and non-linear history. `.github/CODEOWNERS` assigns the owner to every path and names nine explicitly: `contracts/`, `transforms/macros/temporal/`, `infra/`, `.github/` and `docs/adr/`, and the enforcement files `.claude/`, `Makefile`, `.pre-commit-config.yaml` and `ops/scripts/`. The PR template carries the definition of done from CLAUDE.md. `.claude/settings.json` deny rules stay as defence in depth: pushing to `main`, force pushes and remote branch deletion, merging PRs, GitHub API writes, `git config` and remote changes, `terraform` and `tofu` `apply` and `destroy`, every `aws` command, reads included (the scope of that rule is pending the owner's confirmation, owner decision 3 in the M0 wave 2 findings), `gh secret`, `gh variable` and `gh workflow` commands (`gh run rerun` is not covered, owner decision 3), repository settings and visibility changes, and edits under `build/` (`research/20261204-platform-engineering-best-practices#G-02`).

- **Target state.** Agents commit and push as a bot identity, because GitHub does not let authors approve their own PRs. The ruleset also requires one CODEOWNERS approval and an approval from someone other than the last pusher, so the owner's approval is a server-side merge condition. A bot-authored PR with an owner approval counts as reviewed for Scorecard.
- **Interim state (owner decision O19).** The bot identity does not exist yet, so agents push as the owner's account, and the ruleset's two approval rules stay off, because the owner could not approve a PR the owner's account authored. Every other ruleset rule applies from M0. Until the bot exists, the controls are the owner merging every PR, the required checks and the deny rules; `make repo-check` expects the approval rules off. Creating the bot (a GitHub App is recommended) and turning required approval on is a done-criterion of M11 at the latest (PLAN M11.6, open item 9).

```mermaid
flowchart TB
  BR["Agent creates a feature branch and commits"]
  PUSHB{"Bot identity exists?"}
  ASOWNER["Agent pushes the branch as the owner's account<br/>interim state, O19"]
  ASBOT["Agent pushes the branch as the bot"]
  OPEN["Agent opens the PR and runs /peer-review"]
  CHECKS["Required CI checks pass<br/>linear history, no force push, no deletion"]
  APPROVAL["Owner approves as code owner<br/>required once the bot exists, by M11"]
  REVIEWED["Owner reviews"]
  MERGEPR["Owner merges to main"]
  BR --> PUSHB
  PUSHB -->|"no"| ASOWNER
  PUSHB -->|"yes"| ASBOT
  ASOWNER --> OPEN
  ASBOT --> OPEN
  OPEN --> CHECKS
  CHECKS -->|"interim"| REVIEWED
  CHECKS -->|"target"| APPROVAL
  REVIEWED --> MERGEPR
  APPROVAL --> MERGEPR
```

**Rule-to-check table.** Every always-true rule names the check that enforces it, or says "review only" (`research/20261204-platform-engineering-best-practices#G-03`).

| Rule (CLAUDE.md) | Enforced by |
|---|---|
| 1 Contracts are the source of truth | CI step 2 (generated files regenerated, fail on diff); `k2e contracts lint`; deny rule on writes under `build/` |
| 2 TDD | Coverage gate (step 3); tests written first: review only (`/peer-review`) |
| 3 Invariants | Property tests, Python, SQL and stateful (step 3, section 6.5); nightly `k2e verify publishes` and `k2e rebuild` (section 7.4) |
| 4 Thin orchestration | `test_dag_files_have_no_business_logic` (PLAN M5.2) |
| 5 Pure core, IO at the edges | Review only |
| 6 Adapters are archetypes | Review only |
| 7 Golden fixtures and the fixture precondition | `test_fixture_hygiene` (headers, size, `ATTRIBUTION.md`; real bytes only with a confirmed redistribution licence and access terms on the fixture's `Source` contract; otherwise `synthetic: true` and a named structure source in the sidecar); a real-payload test per adapter in `make test-private`, run by the owner at gates |
| 8 Strict typing | mypy `--strict` (step 1); `Any` justifications: review only |
| 9 ADR for a new dependency | `dependency-adr-check` (step 1) |
| 10 Observability by default | `assert_emits_signals` tests (step 3); label allowlist: review only |
| 11 Licence and access gate | `k2e contracts lint` (step 1); `k2e land` refuses a source without confirmed access terms |
| 12 Security | gitleaks (step 1); secret scanning with push protection; `image-check` (step 1); `workflow-check` (step 1) |
| 13 One writer, no rollback | Write-audit-publish integration tests (step 7); nightly `k2e verify publishes`; single writer: review only |
| 14 Merge policy | Ruleset on `main` (required checks, linear history, no force push or deletion from M0; required approval once the bot exists, by M11, owner decision O19); the owner merges every PR; CODEOWNERS; deny rules |
| Ask before: tri-temporal schema or an invariant | CODEOWNERS on `contracts/` and `transforms/macros/temporal/`; property tests |
| Ask before: major contract or API change | Contract diff semver (step 4) and oasdiff (step 5) fail on an undeclared break; owner approval through the ruleset |
| Ask before: compose infrastructure components | Review only (owner approval through the ruleset) |
| Ask before: AWS resources or cost | Deny rules on `terraform` and `tofu` `apply` and `destroy`, and on every `aws` command (scope pending owner confirmation); CODEOWNERS on `infra/`; plan on PR (step 13) |
| Owner only: repository settings and visibility | Deny rules; `make repo-check` verifies the settings read-only against the owner checklist (PLAN M0.3c) |

### 12.5 Supply chain and security

- **Dependency policy** (`research/20261204-platform-engineering-best-practices#G-08`). Locked dependencies (`uv.lock`, `pnpm-lock.yaml`), installed with `uv sync --locked` and `pnpm install --frozen-lockfile` in bootstrap and CI, and `uv lock --check` in CI (flags confirmed against the pinned uv version). Renovate extends `config:best-practices` with `minimumReleaseAge: "14 days"` and never automerges a major version. pnpm sets `minimumReleaseAge` and `strictDepBuilds` (defaults checked against the pinned pnpm version). Pre-commit hook revisions are pinned by commit SHA. A PR job scans the locked Python and pnpm sets with grype if a test shows grype reads `uv.lock`, otherwise with `pip-audit` on `uv export` output.
- Base images pinned by digest; containers run as non-root with read-only filesystems where possible.
- DuckDB extensions are pinned and pre-installed at image build; auto-install is off; the image SBOM lists them with their versions.
- Airflow runs in its own image built from Airflow constraints plus the `k2e` wheel. dbt has its own environment.
- Images that need generated files (Airflow, API) run `k2e contracts build` at image build and carry the resulting `build/`; only the outputs marked committed in section 5.6 are in git.
- Secret scanning in pre-commit (gitleaks) and on GitHub with push protection; no secrets and no personal details in the repo; `.env.example` only. Repository secrets are limited to the MCP eval model key (section 10.2).
- **Workflow hardening** (`research/20261204-platform-engineering-best-practices#G-07`). Every workflow starts with `permissions: contents: read`, and jobs raise only what they need. Actions are pinned by SHA. No workflow uses `pull_request_target` or `workflow_run`, and untrusted context reaches `run:` steps only through environment variables. `workflow-check` (section 12.4) fails on a missing top-level `permissions`, either banned trigger, or `${{ github.event.* }}` inside `run:`.
- **Code scanning and score** (`research/20261204-platform-engineering-best-practices#G-25`). CodeQL and dependency review on every PR, OpenSSF Scorecard weekly with published results and a README badge, all from M0 (free on public repositories). A self-assessment against OSPS Baseline Level 1 is recorded with `/audit`, and the project applies for the OpenSSF Best Practices passing badge.
- **Build provenance (ADR 0025, SLSA Build Level 2)** (`research/20261204-platform-engineering-best-practices#G-26`). GitHub artifact attestations for every pushed image and its SBOM (from M10) and for the `k2e-mcp` wheel (from its first release in M9). The deploy runs `gh attestation verify` before running an image.
- AWS: GitHub OIDC, no long-lived keys, least-privilege IAM per role, S3 Block Public Access except CloudFront origin access.
- API: Pydantic input validation, per-IP rate limiting (section 10.1), CORS restricted to the catalog origin. Behind CloudFront the rate limit keys on the client IP from `CloudFront-Viewer-Address`, never on a client-supplied `X-Forwarded-For`.
- On AWS, Postgres and Lakekeeper are reachable only from the platform host, never publicly.
- **Fixture hygiene and precondition.** The repository is public from the start (owner decision O13, ADR 0027), so every committed fixture is published (owner decision O24):
  - **Real fixtures.** A publisher's real bytes are committed only when its `Source` contract has a confirmed licence that permits redistribution and confirmed access terms (section 5.2); today that is ABS and RBA. They are recorded with `k2e fixtures record`, and recorded response headers are scrubbed against an allowlist.
  - **Synthetic fixtures.** For every other publisher the repository holds synthetic fixtures: hand-made files with the publisher's real structure and made-up values. They are structurally faithful: built from the publisher's published documentation of the format and, for SDMX, from the SDMX standard itself, which the sidecar names; not from a fetched structure message unless that publisher's licence permits redistribution. Their sidecar carries `synthetic: true`. The publisher's real payloads live only in the S3 landing bucket.
  - **Real-payload tests.** Every adapter has at least one test against real payloads that runs in `make test-private`, which reads the landing bucket with the owner's read-only credentials and never runs in CI on pull requests. The owner runs it at the gates that name it, and the gate record keeps its output.
  - **For both.** Each `tests/fixtures/golden/{source}/` has an `ATTRIBUTION.md` (for synthetic fixtures it names the structure they follow and says the values are made up); RBA fixtures carry the attribution and no-endorsement notice (section 15); tables with third-party content are not committed. Fixtures are trimmed to small slices, with no file over 1 MB unless its sidecar records why. `test_fixture_hygiene` enforces all of these. M11 re-checks every fixture once more.
  - **Recorder.** `k2e fixtures record` fails closed until M0.8b adds the `Source` precondition: it sends no request and writes nothing. Once enabled, it takes only an `https` URL with no userinfo and no query parameter whose name looks like a credential (`key`, `token`, `secret`, `sig`, `pass`, `auth`, `credential`, `session`, `cookie`). It follows a redirect only to `https` on the same host and records the final URL as `request.final_url`. It records a 200 response only. It keeps the allowlisted headers `cache-control`, `content-encoding`, `content-language`, `content-length`, `content-type`, `date`, `etag`, `expires` and `last-modified`, each with one single-line value; a repeated or folded one is refused. A row-filter trim copies whole records of the publisher's bytes, so line endings, quoting and a BOM are kept, and drops `content-length`, which gives the untrimmed size. The recorder currently reads 1 MB as 1,000,000 bytes, pending the owner's confirmation. The payload and its sidecar `<name>.sidecar.json` are created together and exclusively, inside the golden root and through no symlink, or neither is (containment is checked again at write time without following a symlink; a name that differs only by case from a file in its directory, ends in `.sidecar.json` in any case, or ends with a dot is refused). The sidecar holds `source`, `synthetic`, `request` (`method`, `url`, `user_agent`, and `final_url` after a redirect), `response_headers`, `trim` (`request_params`, `csv_row_filter` with `equals` and `header_row`, or `method: none`), `sha256`, `size_bytes`, `recorded_at` and, when given, `size_reason`.

```mermaid
flowchart LR
  CMD["k2e fixtures record"] --> PRE{"Source precondition, M0.8b"}
  PRE -->|"not yet"| NOREQ["Refused, no request sent"]
  PRE -->|"met"| URL{"https, no credentials"}
  URL -->|"no"| NOREQ
  URL -->|"yes"| GET["GET, redirect only to https on the same host"]
  GET --> OK{"Status 200"}
  OK -->|"no"| REF["Refused, nothing written"]
  OK -->|"yes"| HDR["Headers kept from the allowlist, single-valued"]
  HDR --> TRIM["Row-filter trim, if given, copies whole records and drops content-length"]
  TRIM --> SIZE{"Over 1,000,000 bytes without size_reason"}
  SIZE -->|"yes"| REF
  SIZE -->|"no"| WRITE["Payload and sidecar created together"]
```

### 12.6 Documentation and practices

- `docs/PLAN.md` holds milestones, tasks, done-criteria and the "Current milestone" marker.
- Diagrams in Mermaid: any section or record that describes relationships, flow, state or architecture carries a diagram next to its prose, with the same names, states and order (owner decision O25). The C4 diagrams in section 3 and the others in this document are kept current in the same PR as the prose. Rendering rules: `docs/README.md`.
- Guides in `docs/guides/`: onboarding a source, writing a product, as-of queries, operating the platform.
- Style: plain English, concise, no em-dashes.

**Practices.** Recurring engineering work follows 13 Claude Code skills in `.claude/skills/<name>/SKILL.md`: `/adr`, `/audit`, `/peer-review`, `/work-plan`, `/research`, `/spike`, `/rfc`, `/handoff`, `/retro`, `/changelog`, `/runbook`, `/postmortem` and `/gate`. Each writes records under `docs/`, in one directory per practice: `adr`, `audits`, `reviews`, `plans`, `research`, `spikes`, `rfcs`, `handoffs`, `retros`, `runbooks`, `incidents` and `gates`. `docs/README.md` is the index and states the conventions in full.

- **Convention.** Each run of a practice is `docs/<practice>/YYYYMMDD-slug/NNN-slug.md`: the date the run started, a lowercase kebab slug, and files numbered from `001` in the order written. Each practice directory has a `README.md` (how to use it), a `TEMPLATE.md` (the record format) and a `LOG.md` (the index of runs, append-only: a status change is a new row, and no row is edited or deleted).
- **Exceptions.** ADRs are flat and numbered, `docs/adr/NNNN-slug.md`, because they are cited by number. They use the MADR headings Context and problem statement, Decision drivers, Considered options, Decision outcome and Consequences, and one status of Proposed, Accepted, Superseded by NNNN or Amended by NNNN (format in `docs/adr/README.md`). Runbooks are evergreen, `docs/runbooks/NNN-slug.md`, each with a "Last exercised" date. The changelog is a single root `CHANGELOG.md` in Keep a Changelog format, written by release-please; `/changelog` checks the release PR (section 12.4).
- **Spike code.** Throwaway spike code lives in top-level `spikes/YYYYMMDD-slug/`, never in `packages/`, and nothing imports it.
- **When.** `/work-plan` at the start of a milestone, `/peer-review` before every merge, `/gate` then `/retro` at the end of a milestone, and `/handoff` at the end of every session (CLAUDE.md).

**Documentation forms** (`research/20261204-platform-engineering-best-practices#G-29`). `docs/guides/` and the catalog Guides section follow four forms: tutorial (a first as-of query), how-to (onboarding a source, writing a product, backtesting with as-of queries, coming from ALFRED or SDMX, operating the platform), reference (OpenAPI and the contract schema) and explanation (this document). The Astro catalog renders them; no documentation generator is added.

### 12.7 Public repository

The repository is public from the start (owner decision O13, ADR 0027). The owner sets visibility, the ruleset and security features from a checklist in PLAN M0.3c; agents never change them and can only verify them read-only with `make repo-check`.

- **Licence.** Code under Apache-2.0 in a root `LICENSE` (ADR 0021, Accepted, owner decision O15). Data stays under each publisher's terms (section 15); fixtures stay under their per-source `ATTRIBUTION.md`.
- **Community files** (`research/20261204-platform-engineering-best-practices#G-24`). `SECURITY.md` pointing reporters to GitHub private vulnerability reporting, with no mailbox (owner decision O20), `CONTRIBUTING.md` (points to CLAUDE.md and PLAN.md), `CODE_OF_CONDUCT.md`, issue and PR templates, `CITATION.cff`, and a README with purpose, status, badges, an architecture diagram and the quickstart, kept true at every gate.
- **No secrets and no personal details.** Capture uses OIDC only. The User-Agent contact is the repository URL; no email address is used anywhere (owner decision O20).
- **First commit.** The documents go to `main` as one root commit, pushed to `origin`; every later change goes through a branch and a pull request (owner decision O16, section 12.4).
- **Scheduled workflows.** GitHub may disable scheduled workflows in a public repository after 60 days without repository activity. That would stop the capture watchdog as well as capture, so the landing-bucket CloudWatch alarm (from M1, section 14), which runs outside GitHub, is the backstop; regular PRs keep the repository active.

---

## 13. Local development

```bash
make bootstrap   # uv sync, pnpm install, pre-commit install
make up          # core profile: postgres, minio, lakekeeper, api, web (no Airflow)
make up-obs      # adds otel-collector, prometheus, grafana, loki, marquez
make down        # stop all profiles
make seed        # copy golden fixtures into local landing with fetch-log manifests, then k2e ingest --no-fetch for each dataset
make test        # unit, property, golden, contract
make test-private  # adapter tests against real payloads in the S3 landing bucket (section 12.5); owner read-only credentials, never in CI on pull requests
make e2e         # end to end on fixtures, on the core profile (no Airflow)
make e2e-airflow # adds the airflow profile (api-server, scheduler, dag-processor), then end to end with a simulated release, DAGs, outbox and asset events (from M5)
make lint        # pre-commit run --all-files
make ci          # every CI stage, locally
make rebuild     # k2e rebuild into a scratch namespace and compare the rebuild projection
make bench       # API latency benchmark (tests/bench/), results in tests/bench/results/
make restore-drill  # restore Postgres dumps and Lakekeeper pointers, then verify; prints elapsed time, fails over the RTO (section 14; from M10)
make repo-check  # read-only gh api check of repository settings against the owner checklist (section 12.7; from M0)
```

| Command | What it does |
|---|---|
| `k2e land <dataset> [--full]` / `k2e land --due` | Fetch, write landing and fetch-log manifests. Needs S3 only. Refuses a source without confirmed access terms (section 5.2). `--full` forces a full fetch (section 7.6) |
| `k2e landing verify [--freshness] [--integrity]` | Capture checks: every dataset's newest manifest, listed from the current and previous month's prefixes only, is younger than twice its fallback poll interval (with Postgres configured, each stale dataset opens a `capture_gap` incident); every manifest's blob exists and hashes to its key |
| `k2e fixtures record <source> <url> --name <name>` | Record a real golden fixture: trimmed, headers scrubbed to the allowlist, with a sidecar (section 12.5). Used only for a source whose licence permits redistribution; other publishers get synthetic fixtures |
| `k2e db migrate` | Apply the plain SQL migrations of the Postgres database `k2e` |
| `k2e probe <dataset>` | Cheap new-content check; exit 0 changed, 3 unchanged, other codes are errors |
| `k2e ingest <dataset> [--no-fetch]` | Land (unless `--no-fetch`), then process pending runs through publish (section 7.3) |
| `k2e publish <id> --run <run_id>` | Write-audit-publish of staged rows (section 8.2); called by `ingest`, exposed for recovery |
| `k2e reject <run_id> --reason <text>` | Mark a blocked run `rejected` |
| `k2e correct <id> [--keys <filter>] --reason <text>` | Correction publish (section 8.3) |
| `k2e events sync` | Derive outbox events from ledger rows and fetch-log manifests |
| `k2e downstream run [--consumer <name>]` | Consume the outbox without Airflow |
| `k2e rebuild --namespace <ns>` | Rebuild from landing and compare (section 8.4) |
| `k2e verify publishes` | Count ledger rows without a passing check result |
| `k2e incidents list` | List rows of `ops.incidents` |
| `k2e slo report` | Compute the SLIs and remaining error budgets of section 11.2 from platform data |
| `k2e maintain [<id>]` | Snapshot expiry, compaction, orphan and staging cleanup (section 11.5) |
| `k2e query <series_key> [--as-of T] [--as-of-system S]` | As-of query from the terminal |
| `k2e contracts build` / `diff --base <ref>` / `lint` | Compiler (including the ODCS export from M8, section 5.6), change classification, lint |
| `k2e new dataset --archetype <a> --source <s> --flow <ref>` | Scaffold a dataset contract from `discover()` |

The core and `airflow` profiles together must stay under 4 GB peak memory (section 1.3). The `airflow` profile joins compose in M5; the observability profile is optional.

The compose profiles. Postgres holds the databases `k2e` and `lakekeeper`, plus `airflow` and `marquez` when those profiles run (ADR 0019). Every `k2e` command runs on the core profile alone (rule 4).

```mermaid
flowchart TB
  subgraph CORE["core profile, make up"]
    PG[("postgres<br/>k2e, lakekeeper databases")]
    MINIO[("minio<br/>S3 stand-in")]
    LK["lakekeeper<br/>Iceberg REST catalog"]
    API["api"]
    WEB["web"]
  end
  subgraph AIR["airflow profile, from M5"]
    AS["api-server"]
    SCH["scheduler"]
    DP["dag-processor"]
  end
  subgraph OBS["up-obs profile, make up-obs"]
    OTEL["otel-collector"]
    PROM["prometheus"]
    GRAF["grafana"]
    LOKI["loki"]
    MARQ["marquez"]
  end
  K2E["k2e commands<br/>from the CLI or an Airflow task"]
  LK --- PG
  LK --- MINIO
  API --> LK
  WEB --> API
  K2E --> LK
  K2E --> PG
  K2E --> MINIO
  SCH -->|"tasks call k2e commands"| K2E
  AIR -->|"airflow database"| PG
  OBS -->|"marquez database"| PG
  K2E -.->|"telemetry when up-obs runs"| OTEL
```

---

## 14. Deployment

Local first. AWS arrives in M10, and a cost-model ADR comes before any Terraform for it. The landing bucket is the exception: ADR 0017 is its cost model, so M1 creates it.

**From M1.** The landing bucket (versioned, Object Lock; mode and retention recorded in ADR 0017) is created from `infra/terraform/landing/`, which has its own Terraform state and `prevent_destroy`, together with the capture OIDC role (write under `landing/` only, no delete), a read-only operator role, and a CloudWatch alarm to SNS email when the bucket's daily object count stops rising for 2 days. The capture job runs as a scheduled GitHub Action with the OIDC role (section 7.4). This is approved spend of cents per month. The read-only Terraform plan role used on pull requests is also pre-approved (owner decision O21).

- **OIDC trust** (`research/20261204-platform-engineering-best-practices#G-06`). The capture and operator roles trust only the `main` branch of this repository, with `aud` `sts.amazonaws.com`. Repositories created after 2026-07-15 receive ID-based subject claims by default (`repo:OWNER@ID/REPO@ID:ref:...`), so the trust policy is built from the subject actually issued, recorded from one dispatched run. `test_landing_plan_policy` fails on a wildcard `sub` or a missing `aud`.
- **Terraform state** (`research/20261204-platform-engineering-best-practices#G-22`). Both states (`landing`, and `platform` from M10) use an S3 backend with locking; the owner creates the state bucket once. A PR job runs `terraform plan` with a read-only OIDC role and posts the summary. Apply stays manual, by the owner.

**M10 candidate, evaluated first by the cost-model ADR:**

| Component | Candidate |
|---|---|
| Compute | One small EC2 host running the same compose file (Postgres, Lakekeeper, Airflow, API) |
| Tables, staging, exports, backups | S3 bucket, versioned |
| Landing | The M1 bucket; Infrequent Access after 90 days |
| Catalog, exports and API delivery | CloudFront over S3 and the API host |
| MCP | Not hosted; users run `k2e-mcp` locally |
| Observability backend | Chosen in the cost-model ADR (Grafana Cloud free tier or CloudWatch) |

The candidate topology, with the parts that exist from M1. The cost-model ADR may change anything except the landing bucket.

```mermaid
flowchart TB
  USERS["Users, and k2e-mcp on their machines"]
  CF["CloudFront<br/>catalog, exports, API"]
  subgraph AWS["AWS account"]
    EC2["One small EC2 host<br/>same compose file: Postgres, Lakekeeper, Airflow, API"]
    TB[("S3 bucket, versioned<br/>tables, staging, exports, backups")]
    LB[("Landing bucket, from M1<br/>versioned, Object Lock")]
    CW["CloudWatch alarm on the landing bucket, from M1"]
    SNS["SNS email"]
  end
  subgraph GH["GitHub Actions"]
    CAP["capture.yml, hourly, from M1<br/>OIDC capture role"]
    WD["capture-watchdog.yml, from M1"]
    DEP["Deploy pipeline<br/>OIDC deploy role"]
  end
  OBSB["Observability backend<br/>chosen in the cost-model ADR"]
  USERS --> CF
  CF --> TB
  CF --> EC2
  EC2 --> TB
  EC2 -->|"k2e land and ingest"| LB
  CAP -->|"put under landing/, no delete"| LB
  WD -->|"k2e landing verify --freshness"| LB
  LB -.-> CW
  CW --> SNS
  DEP -->|"attested images only"| EC2
  EC2 -.->|"telemetry"| OBSB
```

**Cost guardrails.** Target under $150 per month, measured monthly in AWS Cost Explorer; the cost-model ADR sets the budget. AWS Budgets alarms at 50%, 80% and 100%. No NAT gateway. CloudFront caching, per-IP rate limits and export row caps limit cost amplification from the public endpoint.

**Cost-model checklist** (`research/20261204-platform-engineering-best-practices#G-12`). The cost-model ADR covers at least: public IPv4 addresses ($0.005 an hour each); a CloudFront flat-rate plan against pay-as-you-go (a capped plan bounds cost amplification); data transfer paths; cost allocation tags; an AWS WAF rate-based rule priced as the alternative to the origin-side rate limit (section 10.1); and the hard-stop mechanism, with an AWS Budgets action on the EC2 host as the candidate, decided in this ADR with real prices (owner decision O22); a hard stop must exclude the landing bucket. The same ADR records the owner's decision on the monthly scheduled restore drill (owner decision O21).

**Restore drill (M10 done-criterion).** Recreate the platform from Terraform in a fresh environment, restore the latest `pg_dump`s, re-register Iceberg tables from metadata files where needed, and show that `ops.publishes`, the rebuild projection and the `as_of_system` answers recorded by `nightly_ops` match the source environment.

- **Isolation** (`research/20261204-platform-engineering-best-practices#G-04`). Registering the same table metadata in two writable catalogs can lose updates, so the drill environment has read-only access to the production tables bucket, runs no scheduler and no `k2e maintain`, and writes rebuilds to a scratch bucket. A writable restore happens only after production is stopped. `test_platform_plan_policy` asserts the drill role cannot write production tables.
- **Timed and recurring** (`research/20261204-platform-engineering-best-practices#G-10`). The drill prints its elapsed time and fails over the 4-hour RTO (section 11.5). From M10, if the owner approves the monthly drill then (owner decision O21), `restore-drill.yml` runs it monthly against the AWS backups in the isolated environment and appends the result to `docs/runbooks/LOG.md`.

---

## 15. Licensing and attribution

Licence is a contract field and a gate.

- `Source.licence = {id, url, confirmed, confirmed_on, evidence, redistribution}`; `redistribution` (`permitted` or `not_permitted`) records whether the licence permits redistribution, which the fixture precondition reads (section 12.5).
- A dataset may only narrow it, with `licence_override` and `third_party_content: bool`.
- Lint: `serving.public: true` requires a confirmed source licence and `third_party_content: false`. A product may be public only if every input dataset may be. A product carries the attribution of every input source.

| Source | Licence id | Terms | Platform behaviour |
|---|---|---|---|
| ABS | `CC-BY-4.0` | Website material under CC BY 4.0 | Attribution in provenance, exports and catalog |
| RBA | `RBA-Financial-Data` | Most RBA material is CC BY 4.0, but the cash rate and RBA statistical data ("Financial Data") are excluded and have their own terms: reuse permitted with attribution ("Source: Reserve Bank of Australia [year]") and no implied endorsement. Tables carrying third-party or ABS data keep that party's conditions | Attribution and a no-endorsement notice. Tables with third-party or ABS data set `third_party_content: true`, which blocks public serving until cleared |
| APRA | `CC-BY-4.0` | Website material under CC BY 4.0; confirmed per publication in v1.1 | Raw files captured from M1, not served (owner decision O14); gate until confirmed |
| OECD, BIS, third SDMX publisher (ECB or Eurostat) | To confirm in M9 | | Serving gated until confirmed; committed fixtures are synthetic unless the licence is confirmed to permit redistribution (section 12.5) |

The platform is free and non-commercial in v1.

**Access terms** (`research/20261204-platform-engineering-best-practices#G-01`). Separate from the redistribution licence, `Source.access_terms` records whether the publisher permits automated access (section 5.2). Capture and recording a real fixture need `automated_access: permitted` with evidence and a confirmation date. Synthetic fixtures are made by hand from published structure and need neither (section 12.5).

| Source | Automated access | Finding (4 December 2026) | Platform behaviour |
|---|---|---|---|
| ABS, RBA, APRA | To record | Terms read by a person and recorded in each `Source` contract: ABS and RBA before their fixtures (PLAN M0.9), APRA before capture, and all three re-read before capture (PLAN M1.6) | Capture refused until `permitted` is recorded with evidence |
| OECD | Unverified | OECD pages refused automated fetches, so its terms and request limit are unconfirmed. Its limit is read from the OECD page by a person and set in `max_requests_per_hour`, never hard-coded | Capture refused until a person confirms the terms; its committed fixtures are synthetic |
| BIS | `permitted`, on conditions | The BIS provides its API "as is", may suspend it, and may limit or suspend any IP address without notice. Statistics may be used if the BIS is cited and use is not misleading | Conservative politeness; cite the BIS in provenance |

**Public repository and fixtures.** The repository is public from the start (section 12.7), so committing a fixture publishes it. A publisher's real bytes are committed only after its `Source` contract records a confirmed licence that permits redistribution and confirmed access terms (ABS and RBA); every other publisher gets synthetic fixtures, and its real payloads stay in the landing bucket, tested by `make test-private` (owner decision O24). RBA fixtures carry the attribution and no-endorsement notice; tables with third-party content are never committed (section 12.5).

---

## 16. Delivery plan for Claude Code

Gates, not dates: a milestone ships when its done-criteria pass. A milestone starts when the milestones it depends on in `docs/PLAN.md` have passed their gates; PLAN.md names the only exceptions (M1 starts after the M0 foundation tasks, so capture is not delayed by the spikes; M7.1 to M7.3 may start after M3). Tasks, done-criteria and the "Current milestone" marker live in `docs/PLAN.md`.

| Milestone | Name |
|---|---|
| M0 | Foundations and spikes |
| M1 | Always-on landing capture |
| M2 | First vertical slice: ABS CPI from landing to an as-of API answer and one chart page |
| M3 | Quality gate, write-audit-publish, publish ledger, events, corrections |
| M4 | RBA adapter and all inputs for the two v1 products; codelists; scaffolder; calendars |
| M5 | Orchestration: DAG factory, probe sensors, assets from the outbox, maintenance, nightly rebuild check |
| M6 | Products: real interest rates and labour market pulse |
| M7 | Full API, observability backends, lineage, status page |
| M8 | Catalog experience and bulk exports |
| M9 | Agents and scale-out proof: MCP, OECD, BIS and a third SDMX publisher through YAML only |
| M10 | AWS |
| M11 | Launch hardening and the final fixture re-check |
| v1.1 | `apra_xlsx` adapter, housing affordability, household credit stress |

---

## 17. Risks and open questions

| Risk | Impact | Mitigation |
|---|---|---|
| Scope creep | Gates never pass | Gate-based milestones; v1 limited to the inputs of two products plus the M9 proof |
| Permanent vintage gaps | A release missed by capture can never be recovered, because publishers keep no archive | Always-on capture from M1; the capture watchdog and the landing-bucket alarm from M1 (section 7.4), `capture_gap` alerts from M5; gaps recorded in the catalog |
| Publisher blocks automated access | Capture stops; permanent gaps | Access terms recorded in every `Source` contract and enforced by `k2e land` (section 5.2); requests within the publisher's stated limit; low request rates, identified User-Agent carrying the repository URL, conditional requests, `k2e land --due` instead of fixed hammering; contact the publisher |
| ABS Data API is Beta | Missing series or format changes | Golden fixtures, source drift detection, SDMX version asserted only from evidence |
| RBA layout drift | Broken ingest | Golden fixtures, drift detection, monitored "Changes to Statistical Tables" page |
| Young dependencies: Lakekeeper pre-1.0, experimental DuckDB iceberg extension, PyIceberg 0.x, stalled Marquez | Breaking changes and bugs | Pinned versions; spikes S1 to S3 with fallbacks; one Iceberg writer; integration tests on every Renovate upgrade; Marquez optional |
| Dependency conflicts between Airflow, dbt and `k2e` | Broken installs | Separate images and environments; CI job installs the wheel under Airflow constraints |
| Airflow local weight | Slow dev loop, over the 4 GB budget | Spike S4; CLI-first execution; `make e2e` without Airflow |
| Review bandwidth for AI-written code | Defects merge unnoticed | Small PRs, one logical change per commit, TDD, property tests on the invariants, generated-file checks, the rule-to-check table, and the owner merging every PR, with owner approval enforced by the ruleset once the bot identity exists (section 12.4) |
| Public endpoint cost amplification | Unexpected AWS bill | CloudFront caching with immutable responses, per-IP rate limits, export row caps, Budgets alarms, no hosted MCP; the cost-model ADR weighs a CloudFront flat-rate plan and a hard stop (section 14) |
| Licensing ambiguity (third-party content, APRA, international) | Legal exposure | Licence and access gates in contracts; no publisher's real bytes committed before its licence and access terms are confirmed, synthetic fixtures otherwise; final fixture re-check in M11 |
| Synthetic fixtures drift from real payloads | An adapter passes CI but fails on real data | Fixtures built from the publisher's published structure; a real-payload test per adapter in `make test-private` at gates; M4.9 replay of captured landing |
| Public repository from the start (ADR 0027) | A secret, a personal detail or an unlicensed fixture is published | gitleaks and push protection; OIDC only; repository URL as the only contact; fixture precondition (section 12.5); the owner merges every PR |
| Scheduled workflows disabled after 60 days without repository activity | Capture stops silently | Capture watchdog and the landing-bucket alarm (section 7.4); activity from regular PRs |
| Vintage history only from capture | Weaker revision story at launch | Early capture (M1); honest labelling; M0 archive research |

**Open questions**

1. Do users need an Excel-friendly format beyond XLSX, such as a Power Query connector?

**Owner open items** (from `research/20261204-platform-engineering-best-practices`, owner decisions O12 to O14; tracked in PLAN.md section 7, "Open items for the owner", and updated by owner decisions O15 to O26)

1. Closed by O15: the code licence is Apache-2.0 (ADR 0021, Accepted).
2. Closed by O20: the User-Agent carries the repository URL and no email address, and `SECURITY.md` uses GitHub private vulnerability reporting.
3. Closed by O23: the IMF is out of v1 scope.
4. Choose the AWS budget hard-stop mechanism, in the M10.1 cost-model ADR with real prices (section 14, owner decision O22).
5. Apply the repository settings from the PLAN M0 owner checklist, and create the bot identity and turn on required approval by M11 at the latest (owner decision O19).

---

## Appendix A: Glossary

- **Archetype:** a family of sources sharing a file or API shape, served by one adapter.
- **As of:** a query for data as it was known at a past vintage instant T, optionally as the platform served it at a past system instant S.
- **Canonical content hash:** SHA-256 over a run's sorted, normalised bronze rows for its scope, without volatile fields. Equal hashes mean the content did not change.
- **Conformed dimension:** a vocabulary shared across sources so data can be joined.
- **Correction:** a publish of kind `correction` that appends `value` or `retracted` rows to fix earlier platform output. It never changes published rows.
- **Fetch log:** the write-once manifests in landing, one per HTTP fetch, recording what was requested, when it arrived and which payload it produced.
- **Ingest ledger:** the Postgres table `ops.ingest_ledger`, which records each fetch's state (`landed`, `parsed`, `audited`, or one of the terminal states `published`, `unchanged`, `rejected`), so processing resumes where it failed and never repeats finished work.
- **Outbox:** the Postgres table `ops.outbox` of events (`PayloadLanded`, `VintagePublished`, `CorrectionPublished`), derived from ledger rows and fetch-log manifests. Consumers read it instead of a message broker.
- **Publish:** the append of one row to the ledger `ops.publishes`, after audited rows are fast-forwarded onto `main`. Its `published_at` is the `system_from` of every row it makes visible.
- **Rebase:** a vintage in which a series' base period changes, for example an index rebased to September 2025 = 100. It must cover every open period and is not counted as a revision.
- **Retracted:** a row kind for a platform correction stating that a vintage did not change a key after all; the previous vintage's value applies again.
- **Source drift:** an unannounced change to a publisher's structure or format.
- **System slice:** the rows the platform served at a system instant S. The current system slice is the slice at now.
- **System time:** when the platform published a fact (its publish's `published_at`) and when a later publish superseded it.
- **Vintage:** one published version of a dataset, meaning the values a publisher was showing from a particular moment. When a publisher revises a number, the earlier value stays with the earlier vintage and the new value starts a new one. Example: if March unemployment is first published as 4.1% and revised a month later to 4.2%, the platform keeps both, and an as-of query for a date between the two releases returns 4.1%.
- **WAP:** write-audit-publish. Write to an audit branch, check, fast-forward `main`, then append the ledger row.
- **Withdrawn:** a row kind recording that the publisher removed an observation. Only a full payload can imply it.

## Appendix B: References

- ABS Data API user guide: https://www.abs.gov.au/about/data-services/application-programming-interfaces-apis/data-api-user-guide
- ABS copyright: https://www.abs.gov.au/website-privacy-copyright-and-disclaimer
- RBA statistical tables: https://www.rba.gov.au/statistics/tables/
- RBA Copyright and Disclaimer Notice: https://www.rba.gov.au/copyright/
- APRA Monthly ADI Statistics: https://www.apra.gov.au/monthly-authorised-deposit-taking-institution-statistics
- Apache Iceberg spec; SDMX REST; OpenLineage spec; CloudEvents; RFC 9457 (problem details); MADR
