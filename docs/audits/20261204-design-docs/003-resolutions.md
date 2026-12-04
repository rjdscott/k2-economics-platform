# Audit resolutions: design docs

- Date: 2026-12-04
- Practice: audit
- Status: Resolved
- Author: lead session (main session). Reviewers: two independent Opus agents (data model correctness; coherence, feasibility and delivery). Resolutions were decided by the owner and the lead and are recorded in the decision brief.
- Links: `001-data-model.md`, `002-architecture-delivery.md`, `docs/plans/20261204-v1-implementation-plan/001-decision-brief.md`, ADRs 0013 to 0020

## How to read this file

- Two reports use overlapping ids. Audit findings D1 to D35 come from `001-data-model.md`. Audit findings A1 to A40 come from `002-architecture-delivery.md`. Items in the decision brief also use A1 to A18 (the "Architecture and operations" list). In prose this file writes "Audit A12" for a finding and "brief A6" for a brief item. In the Finding column the bare id is the audit finding.
- Brief ids: O (owner decisions), T (temporal model), Q (quality), P (products), A (architecture and operations), AM (amendments, which win over earlier text). "Brief 3.5" is the ADR section and "brief 4" is the milestone list.
- ADR numbers named by the brief: 0013 storage and ledger, 0014 table per dataset, 0015 events, 0016 dbt, 0017 capture, 0018 hash, fetch log and ingest ledger, 0019 Postgres and operational state, 0020 MCP. Where the brief names no ADR, the column shows none.
- Resolution values: Accepted (brief adopts the proposed fix), Accepted with change (brief solves it differently or only in part, with the difference in the note), Rejected, Deferred, Not addressed (nothing in the brief covers it).
- Each resolution was decided only from what the brief says. A finding is not marked Accepted because the area is "obviously" covered.

## Summary

### Findings by severity

| Report | Blocker | Major | Minor | Total |
|---|---|---|---|---|
| 001 data model (D1 to D35) | 7 | 19 | 9 | 35 |
| 002 architecture and delivery (Audit A1 to A40) | 3 | 25 | 12 | 40 |
| Both | 10 | 44 | 21 | 75 |

### Findings by resolution

| Resolution | 001 data model | 002 architecture and delivery | Both |
|---|---|---|---|
| Accepted | 31 | 17 | 48 |
| Accepted with change | 3 | 15 | 18 |
| Rejected | 0 | 1 | 1 |
| Deferred | 0 | 1 | 1 |
| Not addressed | 1 | 6 | 7 |
| Total | 35 | 40 | 75 |

Some Accepted rows are only partly covered by the brief. These are listed in the final section next to the Not addressed rows.

## Report 001: data model correctness

| Finding | Severity | Problem | Resolution | Where resolved | Note |
|---|---|---|---|---|---|
| D1 | blocker | Closing `vintage_to` in place breaks system-time rebuild of past slices. | Accepted | O2, T1, T3, T15 #8; ADR 0013 | Silver and gold are append-only; both interval ends are derived in views. |
| D2 | blocker | No rule for complete vs partial payloads, and no way to represent withdrawn observations. | Accepted | T7, T3, T4; ADR 0013, 0018 | `ingest.completeness` with scope, `withdrawn` row kind, weekly full fetch. SDMX `action=Delete` mapping is not mentioned. |
| D3 | blocker | Raw byte hash is neither necessary nor sufficient to detect an unchanged payload (volatile headers, A-B-A revert). | Accepted | T8, AM3, T15 #1; ADR 0018 | sha256 stays as storage key only; canonical content hash compared with latest published state. |
| D4 | blocker | `decimal(18,6)` in base units overflows (APRA, RBA, yen) and loses digits. | Accepted | T1; ADR 0013 | `decimal(38,12)` as published, `unit_mult` applied at serving, contract precision becomes a validation bound only. |
| D5 | blocker | No writer concurrency model; fast-forward fails or drops a commit when datasets publish together. | Accepted with change | O3, brief A1, brief A2, AM1, T2; ADR 0014, 0015 | Same lease per dataset and product. Instead of rebase-and-retry on a shared table, one table per dataset removes cross-dataset conflicts, and events derive from ledger rows after the commit. |
| D6 | blocker | Corrections reshape the chain; invariant 8 forbids needed fixes (parser bug, late archive, wrong release date, out-of-order fix). | Accepted | T9, T15 #8, P1; ADR 0013 | Single correction path by recompute, diff and append; blocked vintage halts later ones; cascades to products. |
| D7 | blocker | "Rebuild gives identical results" is undefined once system time exists. | Accepted | T10, T15 #5, AM4; ADR 0013, 0018 | Rebuild equivalence defined by a projection of the current slice; system history declared non-rebuildable and backed up; replay inputs come from the fetch log. |
| D8 | major | No rule converting date-only publisher times and date-only `as_of` to instants. | Accepted | T6, T1, T4; ADR 0013 | `vintage_from_precision`; date-only `as_of` is end of day in Australia/Sydney, echoed in provenance. |
| D9 | major | Payload to vintage mapping undefined; same-instant vintages collide. | Accepted with change | T6 | One vintage per fetch run in one commit, with a per-dataset seq. Id format is `{dataset_id}@{YYYYMMDDTHHMMSSZ}-{seq}` (the reviewer used `#seq`; `#` is unsafe in URLs and keys). The rule for a late payload for an already published release (new seq or correction) is not stated. |
| D10 | major | `parse` and `release_info` depend on inputs not stored (DSD version, calendar entry, `received_at`). | Accepted | T8, AM3; ADR 0018 | Fetch log manifests record params, headers, calendar entry and DSD id and version; structure messages are landed. |
| D11 | major | `vintage_from` for backfill rows undefined; "first release" can return a backfilled value. | Accepted | O4, T4, AM7; ADR 0013 | Backfill `vintage_from` is first-observed time; `history_starts_at`; explicit `unknown`; problem response before it. |
| D12 | major | `system_from` is not publish time, though rows are written before checks. | Accepted | T2, AM1, AM2; ADR 0013 | `ops.publishes` ledger (named `ops.publishes`, not `silver.publishes`); the ledger append is the publish; rows without a ledger row are invisible. |
| D13 | major | Snapshot rollback erases served rows and the system-time audit trail. | Accepted | O7, T9; ADR 0013 | Forward-only corrections; rollback only on never-published audit branches. |
| D14 | major | Invariant 4 forbids future inputs but allows stale inputs; "T" ambiguous. | Accepted | T15 #4, P1, P7 | Invariant stated as equality; product `vintage_from` is the triggering input's. Property test runs the compiled SQL against a replay oracle. |
| D15 | major | Corrections to silver never reach gold; no exact input lineage per product vintage. | Accepted | P1, brief A3; ADR 0015 | Products recompute on `VintagePublished` and `CorrectionPublished`; `gold.product_series_lineage` records exact inputs. |
| D16 | major | Hand-declared dependency windows leave stale rows. | Accepted | P2 | Windows removed; recompute all periods of affected outputs. |
| D17 | major | `as_published` is not a frequency conversion; CPI quarterly to monthly change unhandled. | Accepted | P3 | `as_published` only when frequencies match; declared splice (`CPI_Q` to 2025-09, `CPI` from 2025-10); `step` method. Recording splice points as series breaks is not mentioned. |
| D18 | major | No rule for incomplete current periods or inputs released at different times. | Accepted | P3 | `alignment.partial_periods` and `alignment.join`, same defaults as proposed. |
| D19 | major | No canonical period representation (RBA end-dated, ABS start-dated, fiscal years). | Accepted | T12 | `period_anchor`, `fiscal_year_start`, bronze canonical-period check. |
| D20 | major | `row_hash` covers presentation attributes; a rebase is treated as a normal revision. | Accepted | T5, T14 | Versioned `row_hash` field list; `rebase` class excluded from `revision_magnitude`. How an added optional attribute is reconformed without a new vintage is not spelled out. |
| D21 | major | `not_null: [value]` contradicts nullable value for suppressed cells. | Accepted | Q2 | `value_or_status`. |
| D22 | major | Uniqueness key ignores system time and misses two open intervals. | Accepted | Q2, T15 #2 | Key includes `vintage_seq` and `publish_id`; invariant 2 checks at most one current row. |
| D23 | major | "Immutable" vintage responses and exports change under corrections. | Accepted | brief A6 | ETag from query plus latest dataset `publish_id`; exports at `{vintage_id}/{publish_id}/`. A short TTL for responses without an explicit system time is not stated. |
| D24 | major | Numeric determinism unspecified (floats, DuckDB `avg`). | Accepted | T11 | Decimal parse, shortest round-trip for XLSX, half-even rounding, sum and count, canonical decimal hash. |
| D25 | major | Series key escaping and stability; entity keys by name. | Accepted | T13 | Percent-encoded source codes in declared order; key changes are major with a mapping. Keying APRA entities by ABN or APRA id is not decided (APRA moves to v1.1 by O10). |
| D26 | major | Watermark is platform success time with no overlap or reconciliation. | Accepted | T7 | Publisher-side update time minus 24h overlap, advanced only on publish, weekly full fetch. |
| D27 | minor | Re-parse appends a second parse in bronze with nothing marking the current one. | Accepted with change | T8, T15 #1, T1 | Invariant restated "same parser and contract version" and the ingest ledger is keyed by both versions. Bronze columns and the overwrite or select rule for a re-parse are not stated. |
| D28 | minor | Product refs and aliases unresolved; aliases have no validity period. | Accepted | P5, P3 | `{as}.{alias}` references declared in `series_aliases`; compiler fails on unresolved refs; splices cover validity ranges. |
| D29 | minor | Single declared unit; input units never checked. | Accepted | P3 | Compiler enforces declared input and output units. |
| D30 | minor | First release and history lack a system filter; ties undefined. | Accepted | T4, T3 | Query order system, then vintage, then row kind; order by (`vintage_from`, `vintage_seq`). |
| D31 | minor | Invariants 2 and 3 cannot fail as written. | Accepted | T15 #2, #3 | Replaced by the proposed pair. |
| D32 | minor | Quality checks ill-defined under change-only and incremental payloads; percentage revision breaks near zero. | Accepted | Q2 | Absolute-unit magnitude, `series_discontinued` only from full payloads, current-row counts. |
| D33 | minor | Freshness reference clock unstated; backfill blocked by "now". | Not addressed | none | The brief's freshness SLI (brief A13) is about platform releases, not product `inputs_fresh` or backfill behaviour. |
| D34 | minor | Iceberg `timestamp` has no zone; session zone shifts comparisons. | Accepted | T1 | All instants `timestamptz`, microseconds, UTC. |
| D35 | minor | Example contracts inconsistent with prose (licence location, `MEASURE` codelist, `freq` check). | Accepted | brief A9 | Licence on Source, Dataset may only narrow, lint rule. The `MEASURE` codelist mapping and the `freq` consistency check are not mentioned. |

## Report 002: architecture, coherence and delivery

In this table "Audit A12" style ids are the bare ids in the Finding column. References like "brief A6" are decision brief items.

| Finding | Severity | Problem | Resolution | Where resolved | Note |
|---|---|---|---|---|---|
| A1 | blocker | Use cases 1, 2 and 5 need history the plan never acquires; M5 done-criterion unmeetable. | Accepted with change | brief A14, O4, O11; brief 4 | The reviewer wanted archive ingest added to M1 or M2. The brief rewords the use cases to dates after capture began, and adds archive ingest to the first slice only if the archive research task finds usable archives. UC4 is a CI test and UC5 an MCP eval, as proposed. |
| A2 | blocker | All datasets share one silver table and one gold table; branch and fast-forward conflict. | Accepted | O3, brief A2, brief A12 (S2); ADR 0014 | The reviewer's preferred fix (per-dataset tables behind a view). Lease and `max_active_runs=1` also adopted; S2 tests behaviour when another commit lands first. |
| A3 | blocker | Landing runs only while a laptop is up; "immutable" landing is unenforced. | Accepted with change | O8, brief A16, AM5, brief A15; ADR 0017; milestone M1 | Versioned, Object-Locked bucket with its own Terraform state and `prevent_destroy`, as proposed. Instead of an always-on host, the default runner is a scheduled GitHub Action with an OIDC role, recorded in ADR 0017. |
| A4 | major | Idempotency keyed at landing skips payloads that failed later stages; landing key has dates. | Accepted with change | T8, AM3, T15 #1; ADR 0018 | Landing key without dates and a resumable ingest ledger, as proposed. The ledger is keyed by (`fetch_id`, `parser_version`, `contract_version`), not `payload_id`, and has the extra terminal state `unchanged`. |
| A5 | major | Seven milestones in six weeks with overlaps; no review time budgeted. | Rejected | O1, O10, brief 4 | Rejected as a dated outline: the owner chose gates, not dates (O1), so the roughly 18-week schedule is not adopted. The substance is partly taken: milestones are re-cut (M0 to M11), and housing affordability and credit stress move to v1.1 (O10). Budgeting review time is not addressed. |
| A6 | major | No milestone delivers the compiler, `contracts diff`, the other 12 API endpoints, rebuild check, seed, maintenance. | Accepted with change | brief 4 (M5, M7), brief A18, brief A11 | Nightly rebuild check and maintenance go to M5, full API to M7, `make seed` and `make rebuild` documented. The brief does not say when the compiler skeleton and `k2e contracts diff` land, which the reviewer wanted in M0. |
| A7 | major | Observability required from the first PR but arrives in M4. | Accepted | brief A8, brief 4 (M0) | Baseline in foundations: structlog, OTel SDK, OpenLineage file transport, test helper asserting all four signals. |
| A8 | major | `VintagePublished` has no transport or guarantee; publish and event are two writes. | Accepted with change | brief A3, T2, AM1; ADR 0015 | Reviewer made the Iceberg snapshot the event. The brief makes the ledger row the publish and derives events into a Postgres `ops.outbox` with `k2e events sync`; `k2e downstream run` consumes it without Airflow. A named runner and upload step for the catalog build is not given. |
| A9 | major | Operational state undefined; no backup, RPO or RTO. | Accepted | brief A5, brief A15; ADR 0019 | New DESIGN section 11.5 table with store, rebuildable, backup, RPO; restore drill is a done-criterion. |
| A10 | major | Snapshot rollback reverts other datasets and erases the record of what was served. | Accepted with change | O7, T9, T3; ADR 0013 | Forward correction as proposed, using `retracted` rows and a `CorrectionPublished` event instead of `VintageRetracted`. Marking exports withdrawn and a tested rollback runbook are not mentioned. |
| A11 | major | Vintage responses and exports stay stale after reprocessing; retrieval time defeats ETags. | Accepted with change | brief A6 | ETag keyed on query and latest dataset `publish_id` (reviewer: snapshot id); exports at `exports/{dataset}/{vintage_id}/{publish_id}/`; retrieval time moves to a header. Bounded `max-age` and CDN invalidation on reprocess are not stated. |
| A12 | major | Serving path (Lakekeeper, S3, DuckDB) has no cache, sizing or defined SLI. | Accepted | brief A6 | p95 under 300 ms SLI with conditions, benchmark in the first slice, Parquet read model as fallback recorded in an ADR. The sizing table is not mentioned. |
| A13 | major | Licence lives in different places; `third_party_content` has no home; example violates rule 11. | Accepted | brief A9 | Structured `Source.licence` with `confirmed`, Dataset can only narrow, lint rule, RBA statistical data has its own licence id. |
| A14 | major | Golden fixtures may redistribute unlicensed data and leak headers; no LICENSE or attribution. | Accepted with change | O9, brief 4 (M11) | Per-source `ATTRIBUTION.md`, small slices, header allowlist, as proposed. Instead of gating each fixture commit on the licence check, the repo is treated as private and a fixture licence review is a launch-hardening gate. A code LICENSE and a fixture size cap are not mentioned. |
| A15 | major | One uv workspace means one dependency resolution for Airflow, dbt, API and others. | Accepted | brief A10 | Airflow image from its constraints plus the `k2e` wheel, separate dbt environment, CI job proving the wheel installs under Airflow constraints. |
| A16 | major | DuckDB extensions auto-download outside the lockfile, SBOM and hermetic tests. | Accepted | brief A10 | Pinned, pre-installed at image build, auto-install off. SBOM listing is not mentioned. |
| A17 | major | Spikes lack criteria and timebox; ADR statuses are non-standard; M0 criterion is already true. | Accepted with change | brief A12, brief 3.5, AM6 | Two-day timeboxes with runnable exit criteria; 0003, 0004, 0008 Proposed, plus 0016 until S3 and S5 pass; MADR headings. Spike result ADRs take the next free numbers (the reviewer proposed 0013 to 0016, which the brief assigns to decisions). A fifth spike S5 is added. |
| A18 | major | AWS table incomplete; ALB, IPv4 and scale-down issues; no cost model. | Accepted | brief A15, AM5 | Cost-model ADR before any Terraform; evaluate one small EC2 host with the compose file plus S3 and CloudFront first; MCP not hosted. |
| A19 | major | Lineage explorer source unspecified; Marquez a hidden dependency. | Accepted | brief A7 | `/v1/lineage` from `gold.product_series_lineage`, `payload_id` and the fetch log; Marquez an optional sink in `up-obs`. |
| A20 | major | "Agent accuracy 90%+" has no model, grader or hermetic CI path. | Accepted | O11; ADR 0020 | Deterministic tool-level CI tests; scheduled eval with a pinned model, 3 runs, numeric-tolerance grader, results committed. |
| A21 | major | Calendars need an HTML adapter; deferrable sensors break the CLI-only rule; missing spreadsheet archetype. | Accepted | brief A4 | Calendars as hand-maintained YAML under a new `Calendar` kind; `k2e probe` with a standard reschedule sensor; no deferrable triggers. The `abs_xlsx` archetype or reworded ABS-Beta mitigation and the check for a machine-readable ABS calendar are not mentioned. |
| A22 | major | `sdmx` adapter designed against ABS only; OECD, IMF and BIS first touched in M6. | Not addressed | none | The brief has no foundation-time fixtures for OECD, IMF or BIS; they appear only in M9 ("through YAML only"). |
| A23 | major | Product logic in dbt makes the headline invariant test hard and duplicates every formula. | Accepted with change | O6, P4, P7; ADR 0016 | The reviewer's option to drop dbt in v1 is rejected by owner decision O6. The second option is adopted: property tests run the compiled dbt SQL on in-memory DuckDB against a replay oracle, with an ADR (0016, Proposed until spikes S3 and S5 pass). An independent Python recomputation is still kept as a test oracle. |
| A24 | major | No Iceberg table maintenance. | Accepted with change | brief A11, AM7, brief 4 (M5) | `k2e maintain` compacts, removes orphan files and expires snapshots, but only after their ledger rows exist (reviewer: keep tagged publish snapshots); takes the dataset lease. |
| A25 | major | Several done-criteria and success measures cannot be checked. | Deferred | brief 4; `docs/PLAN.md` | The brief says detailed done-criteria live in `docs/PLAN.md` and that every target has a measurement method. Only some measures are fixed in the brief (S4 memory, benchmark, freshness SLI). Onboarding-time protocol, the Lighthouse page set, the M7 cost forecast test and M8 criteria are not in the brief. |
| A26 | major | Freshness SLO has no window, denominator or product row. | Accepted with change | brief A13 | Announced-release SLI measured once always-on, unannounced tracked separately, product row at 90 minutes. Window is rolling 90 days (reviewer: 28). |
| A27 | major | MCP transport, hosting and auth undefined; shared egress IP rate limit. | Accepted | O11, brief A15; ADR 0020 | Local stdio package calling the public API; not hosted. |
| A28 | major | Missing ADRs and alternatives; bundled and non-MADR ADRs; Airflow justification. | Accepted with change | brief 3.5, brief A12; ADR 0016, 0019 | MADR headings required, new ADRs for dbt and Postgres, DESIGN section 4 lists ADR numbers. Not covered: ADRs for Lakekeeper selection and the validation library, alternatives sections for 0006, 0007, 0012, splitting 0004, and the new goal for industry-standard tooling. |
| A29 | minor | Items ordered before their dependencies (incidents, revision chart, status page, scaffolder, exports). | Not addressed | none | The brief fixes a milestone order (M4 scaffolder, M6 products, M7 status page, M8 catalog) but does not discuss incidents, the revision-aware chart before the viewer, or the status page before the catalog. |
| A30 | minor | "0 blocking-check bypasses" cannot be falsified; invariants 6 and 7 in no milestone. | Accepted | AM2, T15 #6, #7 | Ledger row requires a passing check result for the audit snapshot; nightly count of ledger rows without one, target 0. Placing invariants 6 and 7 in specific milestones is left to the plan. |
| A31 | minor | Correlation IDs as metric labels blow up cardinality; short tasks cannot be scraped. | Accepted | brief A8 | Metric labels limited to `dataset_id`, `source`, `stage`, `severity`; IDs on logs, traces and lineage; metrics pushed via OTLP. |
| A32 | minor | Names, lists and commands disagree between documents. | Accepted with change | AM7, T1, brief A18, brief 1 style note | Bronze naming, view names, `vintage_origin` column, command list and repo name fixed. The brief does not require the single table inventory the reviewer proposed. |
| A33 | minor | Generated files policy unclear; image builds do not run `contracts build`. | Not addressed | none | Nothing in the brief on committed generated outputs, build-time `contracts build` or a reproducibility check. |
| A34 | minor | Container diagram contradicts the prose. | Not addressed | none | The brief does not mention redrawing the diagram. |
| A35 | minor | `make lint`, pre-commit and CI differ; coverage floor excludes services. | Accepted | brief A18 | `make lint` runs pre-commit, `make ci` mirrors CI, 85% floor over `packages/` and `services/`. |
| A36 | minor | "Core stack under 4 GB" has no measurement method. | Accepted | brief A12 (S4) | Peak `docker stats` memory during `make e2e` under 4 GB as S4's exit criterion. The extra profile is not defined. |
| A37 | minor | Several features cost more than they serve (API keys, side-by-side versions, two searches, chart library, XLSX, release-please). | Accepted | brief A6 | No API keys, no side-by-side versions, API search as metadata filter with Pagefind for the catalog, Observable Plot, XLSX latest only under a row cap. Dropping release-please is not mentioned. |
| A38 | minor | Public endpoints invite scraping and cost amplification; no CDN policy, IP handling or hard stop. | Not addressed | none | The brief has no CDN cache policy, rate-limit client-IP handling, budget hard-stop or Lakekeeper access rule. |
| A39 | minor | Workflow assumes a backlog and milestone marker; schema "simplified"; `k2e-core` holds IO. | Accepted with change | brief 4, T1, brief A17 | `docs/PLAN.md` with a "Current milestone" marker is referenced from CLAUDE.md step 1 (reviewer: GitHub milestones). The full silver row schema is fixed in T1 rather than as an M1 sign-off. IO moves to a new `k2e-storage` package. |
| A40 | minor | Risk register missing the largest real risks. | Not addressed | none | The brief does not mention the risk register. |

## Not addressed or partly addressed

Findings with a resolution of Not addressed:

- D33: no rule for the freshness reference clock in `inputs_fresh` or for backfill of stale inputs.
- A22: no foundation-time golden fixtures for OECD, IMF or BIS, so the SDMX adapter risk in M9 remains.
- A29: ordering of incidents, revision-aware chart, status page and exports against their dependencies is not discussed.
- A33: committed generated outputs, `contracts build` at image build and a reproducibility check are not covered.
- A34: no mention of redrawing the container diagram.
- A38: CDN cache policy, client-IP rate limiting, budget hard-stop and Lakekeeper access on AWS are not covered.
- A40: risk register additions are not covered.

Findings resolved only in part (the part that is open):

- D17: splice points are not recorded as series breaks.
- D20: how an added optional attribute is reconformed without a new vintage is not stated.
- D23: short TTL for responses without an explicit system time is not stated.
- D25: key for APRA entities (ABN or APRA id) not decided; deferred in effect with APRA to v1.1.
- D27: bronze `parser_version` and `contract_version` columns and the re-parse selection rule are not stated.
- D35: `MEASURE` codelist mapping and the `freq` equals FREQ code check are not mentioned.
- D2 and D9: SDMX delete mapping (D2) and the late-payload rule for an already published release (D9) are not stated.
- A5: review-time budgeting is not addressed (dated schedule rejected under O1).
- A6: placement of the compiler skeleton and `k2e contracts diff` is not stated.
- A8: catalog build runner, upload and CDN invalidation are not named.
- A10: exports marked withdrawn and a tested correction runbook are not mentioned.
- A11: bounded `max-age` and CDN invalidation on reprocess are not stated.
- A12: the sizing table is not mentioned.
- A14: a code LICENSE and a fixture size cap are not mentioned; the licence gate is deferred to launch hardening.
- A16: SBOM listing of extensions is not mentioned.
- A21: `abs_xlsx` archetype or reworded ABS-Beta mitigation, and the check for a machine-readable ABS calendar, are open.
- A23: the dbt-drop option was rejected under O6; a Python recomputation oracle still exists beside the dbt model, and ADR 0016 stays Proposed until S3 and S5 pass.
- A25: concrete done-criteria are deferred to `docs/PLAN.md`; onboarding-time protocol, Lighthouse page set, cost-forecast test and M8 criteria are open.
- A28: ADRs for Lakekeeper selection and the validation library, alternatives sections for 0006, 0007 and 0012, splitting 0004, and the new goal are open.
- A30: placement of invariants 6 and 7 in milestone done-criteria is left to the plan.
- A32: no single table inventory is mandated.
- A36: the extra profile for realistic runs is not defined.
- A37: release-please removal is not mentioned.

## Verification against final documents (2026-12-04)

The mapping above was made against the decision brief alone, before DESIGN.md v0.2 and `docs/PLAN.md` existed. This section checks each Not addressed or partly addressed finding against the final DESIGN.md, PLAN.md and ADRs. Status values: Resolved in final docs (the open part was already covered), Fixed in this pass (a small missing rule, definition, done-criterion or risk was added on 2026-12-04), Still open (closing it needs a new decision or new scope).

| Finding | Status | Where |
|---|---|---|
| D2 | Fixed in this pass | DESIGN 6.3 storage rule 3: an explicit publisher delete (SDMX `action=Delete`) becomes a `withdrawn` row in any payload |
| D9 | Fixed in this pass | DESIGN 6.3 storage rule 4: a late payload belongs to the later run's vintage; only `k2e correct` changes a published vintage |
| D17 | Fixed in this pass | DESIGN 9.4 Splices: each splice boundary is a series break of kind `splice` on the output series |
| D20 | Still open | Attributes are outside `row_hash` (DESIGN 6.3), so observation rows do not change, but how an attribute-only contract change reaches `silver.series` without a new vintage is not defined |
| D23 | Resolved in final docs | DESIGN 10.1 Conventions: responses whose resolved S can still change get `max-age=60` |
| D25 | Still open | APRA institution key (ABN or APRA id) is decided in PLAN V1.2 with the owner |
| D27 | Fixed in this pass | DESIGN 7.3 step 3: bronze rows carry `fetch_id`, `payload_id`, `parser_version`; later steps read only the current parser version's rows |
| D33 | Resolved in final docs | No `inputs_fresh` check exists (DESIGN 5.4, 8.1); product freshness is measured from the triggering input's calendar time (DESIGN 11.2); product history replays without a freshness block (DESIGN 9.3 item 5) |
| D35 | Fixed in this pass | DESIGN 5.3: `MEASURE` maps to `k2e:MEASURE_TYPE`; DESIGN 6.3: `freq` is the conformed code of the key's frequency dimension |
| A5 | Resolved in final docs | PLAN "How to use this file" (human review reads tests, contracts and ADRs first; reviewer agent checks the rest); DESIGN 17 review-bandwidth risk; dated budget rejected under brief O1 |
| A6 | Resolved in final docs | PLAN M0.6 (compiler skeleton and `k2e contracts diff`), Appendix A |
| A8 | Fixed in this pass | DESIGN 10.4: the `catalog` consumer builds the site and, on AWS, syncs it to S3 and invalidates changed CloudFront paths; runner in DESIGN 7.4 |
| A10 | Resolved in final docs | DESIGN 10.3: exports are write-once per publish, a correction writes a new export and moves `latest.json`; correction runbook DESIGN 11.4, PLAN M3.9, exercised in M11.1 |
| A11 | Resolved in final docs | DESIGN 10.1: ETag from query and latest `publish_id`; `immutable` only when S is before the latest `published_at`, otherwise `max-age=60`, so no invalidation is needed |
| A12 | Resolved in final docs | PLAN M0.11 sizing record; M2.12 benchmark sized from it |
| A14 | Fixed in this pass | DESIGN 12.5 and PLAN M11.5: a public repo gets a code `LICENSE` chosen in the visibility ADR; fixture size cap already in DESIGN 12.5 and PLAN M0.8 |
| A16 | Fixed in this pass | DESIGN 12.5: the image SBOM lists the pre-installed DuckDB extensions with versions |
| A21 | Fixed in this pass | PLAN M4.2: research check for a machine-readable ABS or RBA calendar; the ABS-Beta mitigation no longer relies on a spreadsheet archetype (DESIGN 17, PLAN M4 risks) |
| A22 | Resolved in final docs | PLAN M0.9 (OECD, IMF, BIS fixtures) and M2.3 (parse tests); ADR 0007 |
| A23 | Resolved in final docs | Decided by brief O6: DESIGN 8.4, ADR 0016 (Proposed until S3 and S5), PLAN M0.15, M0.17, M6.3 |
| A25 | Resolved in final docs | PLAN M4.6 onboarding protocol; DESIGN 1.3 measure 9 page set; PLAN M10 cost-estimate done-criterion; PLAN M8 done-criteria |
| A28 | Still open | Lakekeeper alternatives (ADR 0004), validation-library alternatives (ADR 0008) and alternatives in 0006, 0007, 0012 now exist; splitting ADR 0004 and adding a tooling-demonstration goal are not decided |
| A29 | Resolved in final docs | PLAN M2.14 (incidents with drift), M6.9 (chart before M8 pages), M7.7 (status data before the M8.2 page), M4.7 before M4.8 (scaffolder), M8.4 (exports consumer replays the outbox) |
| A30 | Resolved in final docs | PLAN M3 done-criteria (inv 6), M6 done-criteria (inv 7), traceability table |
| A32 | Resolved in final docs | DESIGN 6.1 and 11.5 (single table inventory), DESIGN 13 (single command inventory), PLAN Appendix A |
| A33 | Fixed in this pass | DESIGN 12.5 and PLAN M5.1: images run `k2e contracts build` at image build; committed outputs and CI check already in DESIGN 5.6 and 12.4 |
| A34 | Resolved in final docs | DESIGN 3.2 container diagram redrawn (Postgres, event path, catalog rebuild, OTel from ingest, publish and API) |
| A36 | Resolved in final docs | DESIGN 1.3 measure 11, section 4 (Airflow in its own `airflow` profile), section 13; no undefined extra profile remains |
| A37 | Still open | release-please is kept (DESIGN 12.4, `/changelog` step 7 checks its output); dropping it was proposed but never decided |
| A38 | Still open (hard stop only) | Fixed in this pass: DESIGN 12.5 (rate limit on the CloudFront-forwarded client IP; Postgres and Lakekeeper never public); CDN policy in DESIGN 10.1 and 14. The budget hard stop is PLAN open item 3 |
| A40 | Resolved in final docs | DESIGN 17 rows: permanent vintage gaps, publisher blocking, young dependencies, dependency conflicts, review bandwidth, cost amplification; the timeline risk is replaced by gates (brief O1) |

Findings still open:

- D20: attribute-only contract changes and `silver.series` without a new vintage; needs a decision on system-time reconform.
- D25: APRA institution key (ABN or APRA id); decided in PLAN V1.2.
- A28: split ADR 0004 and a tooling-demonstration goal; owner decision.
- A37: keep or drop release-please; the docs keep it.
- A38: AWS budget hard stop; PLAN open item 3.

### Status after the best-practice fold-in (2026-12-04)

Lead rulings applied with DESIGN v0.3 (`research/20261204-platform-engineering-best-practices`).

| Finding | Status | Where |
|---|---|---|
| D20 | Fixed | DESIGN 5.7 and 8.3, ADR 0013: an attribute-only contract change is a system-time reconform, published as kind `correction`, appending superseding `silver.series` rows (and observation rows only where `row_hash` changes); never a new vintage. DESIGN 7.3 step 5: `silver.series` rows alone never form a vintage |
| A28 | Fixed | DESIGN 1.1 goal 9 (industry-standard tooling at depth: Airflow, Iceberg, dbt, OpenTelemetry, OpenLineage, Terraform); ADR 0003 drivers and outcome refer to it. ADR 0004 is not split (lead ruling) |
| A37 | Resolved | Gap G-28: release-please is kept and owns `CHANGELOG.md` (DESIGN 12.4 and 12.6); `/changelog` checks the release pull request and never writes the file |
| A38 | Resolved (owner choice open) | Gap G-12: the M10.1 cost-model ADR must choose a hard-stop mechanism (DESIGN 14, PLAN M10.1); the owner's choice stays PLAN open item 3 |

Findings still open after this pass:

- D25: APRA institution key (ABN or APRA id); tracked in PLAN V1.2.
