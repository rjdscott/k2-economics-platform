# Decision brief: design review resolutions and v1 plan inputs

- Date: 2026-12-04
- Practice: work-plan
- Status: Complete
- Author: lead session, from owner answers and three independent reviews (see `docs/audits/20261204-design-docs/` and `docs/research/20261204-publisher-and-tooling-facts/`)
- Links: `docs/PLAN.md`, `docs/DESIGN.md` v0.2, ADRs 0013 to 0020

Item ids in this file (O1 to O11, T1 to T15, Q1 to Q3, P1 to P7, A1 to A18, AM1 to AM7) are cited by `docs/PLAN.md`. Section 5 amendments supersede earlier text where they differ.


This brief is the single source of truth for revising `docs/DESIGN.md`, `docs/adr/*`, `CLAUDE.md` and writing `docs/PLAN.md`. Where the current docs disagree with this brief, the brief wins. Do not invent decisions beyond it; if something needed is missing, pick the smallest option consistent with the brief and list it under "Assumptions made" in your final report.

Style for all docs: plain English, concise, precise, no em-dashes, no marketing language. Every target has a measurement method. Every table or command named anywhere is defined somewhere. Repo name is `k2-economics-platform`; package prefix `k2e`.

## 1. Owner decisions (confirmed by the project owner)

- O1. Gates, not dates. No week numbers. A milestone ships when its done-criteria pass.
- O2. Silver and gold are strictly append-only. `vintage_to` and `system_to` are never stored; they are derived in views.
- O3. One physical table per dataset (`silver.obs_{source}_{dataset}`) and per product (`gold.{product}`), unified by views (`silver.observations`, `gold.product_observations`).
- O4. Honest backfill. Backfilled rows get `vintage_from` = the instant the platform first observed them. An as-of query before a series' `history_starts_at` returns no data, as an explicit problem response. No fabricated history.
- O5. Event-driven pipeline using a Postgres outbox plus Airflow assets. No message broker.
- O6. dbt owns bronze to silver (conformance, revision detection) and silver to gold (products). Python owns fetch, landing, parse to bronze, the quality gate and the Iceberg publish commit.
- O7. "As served at system time S" is a hard requirement. All corrections are forward-only appended rows. Snapshot rollback of published data is forbidden.
- O8. Early always-on raw capture: right after foundations, a scheduled `k2e land` job writes raw payloads to a versioned, Object-Locked S3 bucket. This is approved AWS spend (cents per month).
- O9. Repo visibility is decided at launch hardening (it may stay private or be taken down). Until then treat the repo as private. Cheap fixture hygiene still applies from day one: per-source `ATTRIBUTION.md`, fixtures trimmed to small slices, response headers scrubbed against an allowlist. A fixture licence review is a launch-hardening gate.
- O10. v1 products: real interest rates and labour market pulse (ABS and RBA only). v1.1: housing affordability and household credit stress, together with the `apra_xlsx` adapter.
- O11. MCP ships as a local stdio package that calls the public API. Not hosted. CI runs deterministic tool-level tests with no LLM. A separate scheduled eval with a pinned Claude model measures agent accuracy (3 runs, numeric-tolerance grader, results committed).

## 2. Verified external facts (research agent, checked 4 December 2026; re-verify in spikes)

Publishers:
- ABS Data API: base `https://data.api.abs.gov.au/rest/`, `/data/{flowRef}/{dataKey}`. No API key (removed 29 Nov 2024). Still labelled Beta. Formats XML, JSON, CSV. `updatedAfter` and `lastNObservations` accepted. The live JSON response was SDMX-JSON 2.0 from a .Stat v8 backend, so do not assert "SDMX 2.1" without fixture evidence. `meta.prepared` is the request time and changes on every request, so raw bytes never repeat. HTTP `Last-Modified` is date-only. The API exposes no history of past vintages.
- ABS CPI: complete monthly CPI started 26 Nov 2025 (October 2025 reference month), base September 2025 = 100. Dataflow `CPI` is now monthly at version 2.0.0. `CPI_M` 1.2.0 (old monthly indicator) is a frozen legacy flow. `CPI_Q` 1.0.0 (quarterly) was reinstated April 2026. Region label "Weighted average of eight capital cities" became "Australia". Monthly data starts April 2024.
- RBA statistical tables: CSV with metadata rows Title, Description, Frequency, Type, Units, Source, Publication date, Series ID. Publication date is date-only. Revisions overwrite the file; no historical vintages. "Changes to Statistical Tables" page is active.
- Licences: ABS website material CC BY 4.0. APRA website material CC BY 4.0. RBA: most material CC BY 4.0, but the cash rate and "Financial Data" (RBA statistical data) are excluded and have their own terms: reuse permitted with attribution ("Source: Reserve Bank of Australia [year]") and no implied endorsement. Tables carrying third-party or ABS data keep that party's conditions.

Tooling:
- PyIceberg 0.12.0: partition spec and sort order on create; `append`, `overwrite(filter)`, `delete(filter)`, `upsert`; branch writes (`branch=`) and `fast_forward_branch`. No cherry-pick. Cannot read equality deletes. Optimistic commit retry is configurable.
- DuckDB 2.0.x iceberg extension: attach to a REST catalog; reads and writes; time travel by snapshot or timestamp. Reading a named branch is unconfirmed. Extension is labelled experimental; concurrency behaviour undocumented.
- dbt-duckdb 1.11 (dbt v1): cannot materialise to Iceberg through a REST catalog. That needs dbt v2 catalogs.
- Lakekeeper 0.15.x: Apache-2.0, pre-1.0, needs Postgres 15+. Branch/ref operations through its REST API unconfirmed.
- Airflow 3.4.0: Python 3.11 to 3.14; `airflow standalone` exists; docs recommend 4 GB or more.
- pandera 0.36: validates PyArrow tables natively; no coercion on that backend.
- Marquez: last release 0.50.0 in October 2024; releases stalled.
- Iceberg format v2 remains the safe choice. MCP Python SDK is package `mcp`, v2.x.

## 3. Engineering resolutions

### 3.1 Temporal model

- T1. Observation row (silver, same shape in gold): `series_key`, `period_start` date, `period_end` date, `freq`, `period_source` (publisher's label), `value` decimal(38,12) nullable, stored exactly as published, `unit_mult` int, `obs_status`, `row_kind` (`value` | `withdrawn` | `retracted`), `vintage_id`, `vintage_from` timestamptz, `vintage_seq` int, `vintage_from_precision` (`exact` | `calendar` | `observed`), `vintage_origin` (`live` | `backfill` | `archive`), `publish_id`, `payload_id`, `fetch_id`, `row_hash`, `parser_version`, `contract_version`. All instants are timestamptz, microseconds, UTC. No `_to` columns. Unit multiplier is applied at serving time. Per-dataset `value.precision/scale` in the contract becomes a validation bound only.
- T2. System time is publish time. The Iceberg commit that advances `main` is the single atomic publish act. Its snapshot summary carries `k2e.publish_id`, `k2e.dataset_id`, `k2e.vintage_id`, `k2e.kind` (`vintage` | `correction`). `ops.publishes` (Iceberg table: `publish_id`, `dataset_id`, `kind`, `vintage_id`, `published_at`, `snapshot_id`, `check_run_id`) is the ledger; `system_from` of a row is `published_at` joined through `publish_id`. Rows whose `publish_id` has no ledger entry are invisible to every query. The ledger and the outbox are derived idempotently from snapshot summaries by `k2e events sync`, which runs inline after each publish and as a periodic sweep. This removes the dual-write problem.
- T3. Derived intervals. Within a system slice, `vintage_to` = next `vintage_from` over (`series_key`, `period_start`) ordered by (`vintage_from`, `vintage_seq`). `system_to` = `published_at` of the next row for the same (`series_key`, `period_start`, `vintage_from`, `vintage_seq`). `row_kind = withdrawn` means the publisher removed the observation. `row_kind = retracted` is a platform correction saying this vintage did not change this key after all.
- T4. Query order is always: system slice (default now), then vintage (as of T), then row-kind filter. Latest and as-of results exclude `withdrawn` and `retracted` rows; revision history keeps `withdrawn`. A date-only `as_of` means end of that day in Australia/Sydney; the resolved instant is echoed in provenance. First-release and compare answers return explicit `unknown` when the earliest vintage has origin `backfill`.
- T5. Change-only storage stays: a row is appended only when `row_hash` differs from the current open row for that key. `row_hash` covers a versioned field list: value in base units as a canonical decimal string, conformed `obs_status`, conformed unit including base period. Presentation changes (for example a `unit_mult` change with the same base-unit value) are not revisions.
- T6. `vintage_from` is the earliest instant the value is known to have been public, never earlier. In order: exact publisher timestamp; else the calendar scheduled time, if first observed after it; else the first-observed `received_at`. Vintage ID is `{dataset_id}@{vintage_from as YYYYMMDDTHHMMSSZ}-{seq}` (safe in URLs and object keys). One vintage per fetch run, published in one commit, even when the run has several payloads.
- T7. Completeness. `ingest.completeness: full | partial` plus a declared scope (key filter and period window), recorded in the contract and the fetch log. Only a full payload can imply `withdrawn` for keys missing inside its scope. Incremental datasets also get a periodic full fetch (weekly by default). The incremental watermark is the publisher-side update time minus a declared overlap (default 24 hours), advanced only on publish.
- T8. Idempotency. Landing key is `landing/{source}/{dataset}/{sha256}.{ext}` (raw bytes; storage identity only). An append-only fetch log sits next to the blobs as manifest objects: `fetch_id`, `dataset_id`, request parameters, `received_at`, allowlisted headers, `payload_id`, resolved calendar entry, structure (DSD) id, version and structure `payload_id`. Structure messages are landed like data. A new vintage is detected with a canonical content hash: the parsed, sorted, normalised table for the payload scope, without volatile header fields, compared with the latest published state of that scope. An ingest ledger (Postgres) keyed by (`fetch_id`, `parser_version`, `contract_version`) tracks states `landed`, `parsed`, `audited`, `published`, `rejected`; only terminal states are skipped, anything else resumes at the failed stage.
- T9. Corrections have one path: recompute the full chain from landing for the affected keys, diff against the current system slice, append `value` or `retracted` rows under a publish of kind `correction`. A blocked vintage halts later vintages of that dataset until resolved. Corrections emit `CorrectionPublished` and cascade to products. Snapshot rollback is allowed only on an audit branch that was never published.
- T10. Rebuild equivalence is defined as: the current system slice, projected to (`series_key`, `period_start`, `vintage_from`, `vintage_seq`, `value`, conformed attributes, `row_kind`), is identical between production and a rebuild from landing plus the fetch log. System timestamps and superseded system slices are not reproducible by rebuild; they are non-rebuildable state and are backed up.
- T11. Numeric determinism. Text parses straight to Decimal. XLSX doubles convert through their shortest round-trip representation. Arithmetic is decimal with half-even rounding to a declared output scale before storing and hashing. Use sum and count, not `avg`. Hash canonical decimal strings.
- T12. Periods are canonical: (`freq`, first day, last day). Contracts declare `period_anchor: start | end` and `fiscal_year_start` where needed. A bronze check enforces canonical `period_start`.
- T13. Series key is `{dataset_id}:{code1}.{code2}...` built from source codes, each percent-encoded, in contract-declared order. Any change to key dimensions, their order or their codes is a major contract change and needs an old-to-new key mapping.
- T14. Base-period changes are classified as a `rebase`: the payload must cover all open periods or the vintage blocks; rebases are excluded from `revision_magnitude` and shown distinctly in the revision viewer.
- T15. Invariants (replace DESIGN section 6.5; keep the numbering 1 to 8):
  1. Re-ingesting canonically identical content with the same parser and contract version is a no-op.
  2. For any (`series_key`, `period_start`, vintage instant T, system instant S) there is at most one current row.
  3. `as_of(T, S)` equals the result of a naive full-snapshot replay oracle.
  4. For every T, product(T) equals the transform applied to `as_of(inputs, T)`. This rules out both look-ahead and stale inputs.
  5. A rebuild from landing plus the fetch log reproduces the current system slice exactly (projection in T10).
  6. Every published snapshot has a passing blocking-check result that references its audit snapshot.
  7. Every gold row traces to at least one landing payload.
  8. Published rows are never updated or deleted. Every correction, including one to vintage time, is an appended supersession; prior system slices are unchanged.

### 3.2 Quality

- Q1. Engines: pandera on Arrow at bronze; generated dbt tests at silver and gold. One engine per layer.
- Q2. Replace `not_null: [value]` with `value_or_status` (value is non-null unless `obs_status` is in the conformed suppressed set or `row_kind` is not `value`). Uniqueness key is (`series_key`, `period_start`, `vintage_from`, `vintage_seq`, `publish_id`), plus invariant 2. `revision_magnitude` is measured in absolute units (percentage points for percent units). `series_discontinued` only from full payloads. `row_count_change` counts current rows in the reconstructed vintage scope.
- Q3. Publish requires a passing `ops.check_results` row that references the exact audit snapshot id. A nightly job counts `main` snapshots without one; that count is the correctness SLO.

### 3.3 Products

- P1. Product `vintage_from` is the triggering input's `vintage_from`. Products recompute on `VintagePublished` and on `CorrectionPublished`. `gold.product_series_lineage` records the exact input set per product vintage: (`series_key`, `vintage_id`, `publish_id`).
- P2. No dependency windows. Recompute all periods of affected outputs; change-only storage keeps only the differences.
- P3. `as_published` is valid only when input frequency equals target frequency. Inputs may declare period ranges with an explicit splice (for CPI: `CPI_Q` to 2025-09, `CPI` monthly from 2025-10) and methods `last`, `first`, `mean`, `sum`, `step`. Add `alignment.partial_periods: exclude | provisional` (default `exclude`) and `alignment.join: complete_only | carry_forward{max_lag}` (default `complete_only`). Each input declares its expected conformed unit and each output declares its unit; the compiler enforces both.
- P4. The dbt model is the single implementation of a product. The contract `outputs` list declares id, unit and description, not a formula string. An independent Python recomputation remains as a test oracle only.
- P5. Product inputs reference series as `{as}.{alias}`. Aliases are declared in the dataset contract (`series_aliases`). The compiler fails on unresolved references.
- P6. Products may not depend on other products in v1.
- P7. Temporal SQL lives once, as dbt macros in `transforms/macros/temporal`. Silver models are generated per dataset by the contract compiler and are incremental-append models that call the shared macros. The API uses the same compiled SQL through views. Property tests (hypothesis) run the compiled SQL on in-memory DuckDB and compare with a naive Python replay oracle in `k2e-core`. Parsing stays a pure function over Arrow tables.

### 3.4 Architecture and operations

- A1. Write path. Only PyIceberg writes Iceberg tables (avoids mixed-writer delete formats). dbt-duckdb reads bronze and silver, builds the rows to append into a staging location, and `k2e publish` appends them to a per-table audit branch, runs checks, and fast-forwards `main`. dbt v2 Iceberg catalogs are evaluated in spike S3 as the alternative.
- A2. Concurrency. One writer per dataset and per product, enforced by a Postgres advisory-lock lease that both the CLI and Airflow obey; `max_active_runs=1` per DAG. Vintages apply strictly in order.
- A3. Events. Types: `PayloadLanded`, `VintagePublished`, `CorrectionPublished`, in a CloudEvents-shaped envelope, stored in Postgres `ops.outbox`, idempotent on `publish_id` or `fetch_id`. Consumers: the Airflow asset updater, exports, catalog build. `k2e downstream run` consumes the outbox without Airflow.
- A4. Calendars in v1 are hand-maintained YAML (`contracts/calendars/`, new contract kind `Calendar`) validated by lint. Release detection is `k2e probe <dataset>` (exit code signals a new vintage), called by a standard Airflow sensor in reschedule mode. No deferrable triggers in v1. The fallback poll stays.
- A5. Operational state (new DESIGN section 11.5, one table: item, store, rebuildable, backup, RPO):
  - Landing blobs and fetch manifests: S3, versioned and Object-Locked; not rebuildable.
  - Iceberg data and metadata: S3, versioned; current slice rebuildable, system history not.
  - `ops.publishes`: Iceberg; not rebuildable once snapshots expire.
  - Lakekeeper catalog pointers: Postgres; re-registerable from metadata files; nightly `pg_dump`.
  - Platform registry (Postgres database `k2e`: ingest ledger, `ops.outbox`, `ops.check_results`, `ops.incidents`, leases): nightly `pg_dump`, RPO 24 hours.
  - Airflow metadata: Postgres; disposable.
- A6. Serving. Latency SLI: server-side p95 under 300 ms, warm, single series of 5,000 rows or fewer, rolling 28 days. A scripted benchmark is part of the first vertical slice's done-criteria. If it misses, add a read model (per-dataset Parquet sorted by `series_key`, written on publish; Iceberg remains the system of record) and record it in an ADR. ETag is a hash of the query and the dataset's latest `publish_id`; retrieval time moves to a response header. Exports live at `exports/{dataset}/{vintage_id}/{publish_id}/`; XLSX only for the latest vintage and under a row cap. v1 has no API keys and no side-by-side contract versions (deprecation notice plus key mapping instead). API search is a filter over series metadata; Pagefind serves the catalog. One chart library: Observable Plot.
- A7. Lineage. `/v1/lineage` is served from `gold.product_series_lineage` plus `payload_id` and the fetch log. OpenLineage events are still emitted everywhere. Marquez is an optional sink in the `up-obs` profile, not a dependency of the catalog.
- A8. Observability baseline arrives in foundations: structlog with bound context, OTel SDK, OpenLineage client with file transport, and a test helper asserting a step emits all four signals. Backends, dashboards and alerts come later. Metric labels are limited to `dataset_id`, `source`, `stage`, `severity`; `run_id` and `vintage_id` go on logs, traces and lineage only. Metrics are pushed through OTLP.
- A9. Licence. `Source.licence = {id, url, confirmed, confirmed_on, evidence}`. A Dataset may only narrow it (`licence_override`, `third_party_content: bool`). Lint: `serving.public: true` requires a confirmed source licence and `third_party_content: false`. RBA statistical data uses licence id `RBA-Financial-Data`, not CC BY.
- A10. Supply chain. DuckDB extensions are pinned and pre-installed at image build, auto-install off. Airflow runs in its own image built from Airflow constraints plus the `k2e` wheel; dbt has its own environment; a CI job proves the wheel installs under Airflow constraints.
- A11. `k2e maintain`: expire snapshots only after their ledger rows exist, compact, remove orphan files.
- A12. Spikes are timeboxed to 2 days each with runnable exit criteria and results recorded as ADRs:
  - S1 write path: partitioned, sorted PyIceberg append; DuckDB read through Lakekeeper on MinIO; snapshot summary properties round-trip.
  - S2 write-audit-publish: branch write, audit read from DuckDB by snapshot id, fast-forward, behaviour when another commit lands first, Lakekeeper ref support. Fallback: ledger-gated visibility without branches.
  - S3 dbt write path: dbt-duckdb reads Iceberg, stages rows, `k2e publish` commits; compare with dbt v2 catalogs.
  - S4 Airflow footprint: peak `docker stats` memory of the core stack during `make e2e` under 4 GB.
  - S5 property-testing compiled dbt SQL: hypothesis over in-memory DuckDB runs fast enough for CI (target under 60 seconds for the temporal suite).
- A13. Freshness SLI: announced releases published within 60 minutes of calendar time, divided by all announced releases, rolling 90 days, measured only once the platform is always on. Unannounced releases are tracked separately. Products have their own row (90 minutes after the triggering input).
- A14. Signature use cases. Publishers keep no vintage archive, so use cases 1, 2 and 5 are reworded to dates after capture started, unless the archive research task in foundations finds usable archives (then archive ingest is added to the first slice). Use case 4 is verified by a CI test; use case 5 by the MCP eval.
- A15. AWS. A cost-model ADR comes before any Terraform. Evaluate first a single small EC2 host running the same compose file plus S3 and CloudFront. The landing bucket has its own Terraform state with `prevent_destroy`. A restore drill is a done-criterion. MCP is not hosted.
- A16. Early capture. `k2e land <dataset>` does fetch, landing write and fetch-log manifest only (needs S3, no Postgres). Default runner: a scheduled GitHub Action with an OIDC role; the runner choice is recorded in the capture ADR.
- A17. Packages. `k2e-core` holds domain logic, IDs, ports, settings and the test oracle. A new `k2e-storage` package holds S3, Iceberg and Postgres implementations.
- A18. Make targets: `make lint` runs `pre-commit run --all-files`; `make ci` mirrors CI; coverage floor of 85% covers `packages/` and `services/`. `make seed`, `make rebuild`, `make e2e` documented in both DESIGN and CLAUDE.md.

### 3.5 ADRs

- Use MADR headings in every ADR: Context and problem statement, Decision drivers, Considered options, Decision outcome, Consequences. Valid statuses: Proposed, Accepted, Superseded by NNNN, Amended by NNNN.
- 0003, 0004 and 0008 are Proposed until their spikes pass. 0005 is Amended by 0013.
- New ADRs: 0013 append-only temporal storage with derived intervals and a publish ledger; 0014 one table per dataset and product behind views; 0015 event-driven pipeline with a Postgres outbox and Airflow assets; 0016 dbt owns silver and gold, PyIceberg owns commits; 0017 early always-on landing capture; 0018 canonical content hashing, fetch log and ingest ledger; 0019 PostgreSQL as the metadata store, operational state and backup; 0020 MCP as a local stdio package with split tests (amends 0011).
- Spike result ADRs take the next free numbers when written.
- DESIGN section 4 lists the ADR number per row instead of claiming "each has an ADR".

## 4. Milestones (gates, no dates)

- M0 Foundations and spikes.
- M1 Always-on landing capture.
- M2 First vertical slice: ABS CPI from landing to an as-of API answer and one chart page.
- M3 Quality gate, write-audit-publish, publish ledger, events, corrections.
- M4 RBA adapter and all inputs for the two v1 products; codelists; scaffolder; calendars.
- M5 Orchestration: DAG factory, probe sensors, assets from the outbox, maintenance, nightly rebuild check.
- M6 Products: real interest rates and labour market pulse.
- M7 Full API, observability backends, lineage, status page.
- M8 Catalog experience and bulk exports.
- M9 Agents and scale-out proof: MCP, OECD, IMF and BIS through YAML only.
- M10 AWS.
- M11 Launch hardening, including the repo visibility decision and fixture licence review.
- v1.1 `apra_xlsx` adapter, housing affordability, household credit stress.

The detailed plan lives in `docs/PLAN.md`. DESIGN section 16 becomes a short summary that points to it. CLAUDE.md workflow step 1 points to `docs/PLAN.md` and its "Current milestone" marker.

## 5. Amendments (supersede the text above where they differ)

- AM1 (replaces T2 and the publish wording in A3). The publish act is the append of one row to the ledger `ops.publishes`. `published_at` is that ledger commit's time, and it is the row's `system_from`. Sequence: write rows to the per-table audit branch, run checks, fast-forward `main`, then append the ledger row. Rows on `main` without a ledger row are invisible to every query, so there is no gap between "visible" and `system_from`. A crash between fast-forward and ledger append is resumed idempotently from ingest-ledger state `audited`. `ops.outbox` events are derived idempotently from ledger rows (and `PayloadLanded` from fetch-log manifests) by `k2e events sync`. Snapshot summaries still carry `k2e.publish_id` for forensics but are not the source of publish time. With the S2 fallback (no branches) nothing changes: the ledger append is still the publish.
- AM2 (replaces Q3). Publish precondition: the ledger row carries `check_run_id` and `audit_snapshot_id`; a ledger row may only be written when `ops.check_results` holds a passing blocking result for that audit snapshot. Correctness SLO: count of ledger rows without such a result, target 0, checked nightly. Compaction snapshots are irrelevant to it.
- AM3 (adds to T8). Ingest ledger has a sixth, terminal state `unchanged` for fetches whose canonical content equals the latest published state of the scope. Fetch-log manifests live at `landing/{source}/{dataset}/fetches/{fetch_id}.json` and carry `run_id`.
- AM4 (adds to T10). The rebuild projection excludes keys whose current row is `retracted`.
- AM5 (adds to A15). ADR 0017 is the cost model for the landing bucket, so M1 may create that bucket with Terraform before the M10 cost-model ADR.
- AM6 (changes 3.5). ADR 0016 is Proposed until spikes S3 and S5 pass.
- AM7. `history_starts_at` for a series is its earliest `vintage_from`. Bronze tables are `bronze.{source}_{dataset}`. Union views are DuckDB views generated by the contract compiler. `k2e maintain` takes the dataset lease.
