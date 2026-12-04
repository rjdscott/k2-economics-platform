# Audit: design docs, coherence, feasibility and delivery

| | |
|---|---|
| Date | 2026-12-04 |
| Scope | CLAUDE.md, DESIGN.md v0.1, ADRs 0001 to 0012 |
| Reviewer | Opus agent, independent, read-only |
| Status | Findings resolved in 003-resolutions.md |

Hostile review: coherence, feasibility and delivery. I read CLAUDE.md, docs/DESIGN.md (911 lines) and ADR 0001 to 0012 in full. I edited no files. Line numbers ("L") refer to DESIGN.md unless another file is named.

## Findings, most severe first

**A1 (blocker)**
- **Location:** DESIGN s2 L68-72, s7.4 L482-483, s16 M5 L855, s17 open question 1 (L889).
- **Problem:** Three signature use cases need history the plan never acquires:
  - UC1 needs CPI as known on 2024 RBA board dates.
  - UC2 needs CPI revisions since 2000.
  - UC5 needs the first release of Labour Force for March 2023.

  Without archives, "revision history starts at onboarding" (L482). Archive ingest (`vintage_origin=archive`) is in no milestone, and open question 1 is still open. The M5 done-criterion ("Playwright journeys for the five signature use cases") also covers UC4, which is a YAML PR rather than a UI journey, and UC5, which is an agent query that needs MCP from M6.
- **Why it matters:** M5 cannot pass. The headline "truth over time" demo would have a few weeks of vintages.
- **Proposed fix:**
  - Answer open question 1 in M0.
  - Add archive vintage ingest for `abs.cpi` and Labour Force to M1 or M2, done when "as-of CPI on each 2024 board date equals the archived release".
  - If no archive exists, rewrite UC1, UC2 and UC5 to use dates after onboarding.
  - M5 done-criterion becomes Playwright for UC1-3. UC4 becomes a CI test and UC5 an MCP eval, both in M6.

**A2 (blocker)**
- **Location:** s6.1 L339-340, s7.2 L468, s8.2 L510-512, s7.3 L476-477; ADR 0008 L14.
- **Problem:** Every dataset writes the same `silver.observations`, and every product writes `gold.product_series`. Iceberg branches are per table, so an audit branch for abs.cpi cannot "fast-forward main" (L468) once rba.f1_1 has published in between. There is no publish lock, no per-DAG `max_active_runs` and no policy for commit conflicts. The release sensor and the fallback poll can run the same dataset at the same time.
- **Why it matters:** Concurrent publishes, which are normal at release time, will fail or append twice. WAP only works for one dataset at a time.
- **Proposed fix:**
  - Preferred, but a schema change that needs owner approval: per-dataset physical tables behind a union view, so branching, publishing and rollback are per dataset.
  - Otherwise: `max_active_runs=1` per dataset, plus one publish slot (an Airflow pool of 1 and a Postgres advisory lock so the CLI obeys it too). Publish by cherry-picking the audit snapshot, with bounded retry.
  - Add "two datasets publish concurrently with no duplicates" to the exit criteria of spike S2.

**A3 (blocker)**
- **Location:** ADR 0012 L12 and L19; s6.1 L337, s14 L782, s16 M7 L867, s17 L885; CLAUDE.md L26.
- **Problem:** Until M7 everything runs in Docker Compose on a laptop, so a release is captured only if the stack is up at that moment. Where the publisher keeps no archive, a missed vintage is gone for good. "Immutable" landing has no enforcement: no versioning, no Object Lock, no backup of the MinIO volume. The M7 done-criterion "teardown and recreate ... tested" puts the only data that cannot be replaced inside a stack built to be destroyed.
- **Why it matters:** Vintage history is the product. Every week of laptop-only running creates permanent gaps, and one `docker compose down -v` erases all of it.
- **Proposed fix:** Add a milestone M0.5:
  - `k2e land <dataset>` (fetch, write landing, update the ledger; nothing else) runs on a schedule on an always-on host.
  - It writes to a versioned, Object-Locked bucket that has its own Terraform state with `prevent_destroy` and is excluded from teardown.
  - State in s6.1 how immutability is enforced.

**A4 (major)**
- **Location:** s7.2 L459-460, s6.1 L337, s6.5 invariant 1.
- **Problem:** Idempotency is keyed at landing ("payload hash already seen" means no-op). A payload that landed and then failed parsing or a blocking check, or crashed before publish, is skipped on the next poll. The landing key also includes the year and month of receipt, so the same bytes fetched in another month get a new key. The "seen" lookup has no defined index.
- **Why it matters:** Failed releases stay stuck with no error. That defeats WAP recovery and the freshness SLO. De-duplication across months also fails.
- **Proposed fix:**
  - Add an ingest ledger keyed by (payload_id, parser_version, contract_version), with states landed, parsed, audited, published and rejected.
  - Skip only payloads in a final state (published or rejected). Anything else resumes at the stage that failed.
  - Change the landing key to `landing/{source}/{dataset}/{sha256}.{ext}` and keep dates in the manifest.
  - Including parser_version in the key also gives invariant 8 its trigger.

**A5 (major)**
- **Location:** s16 L811-871, s17 L879.
- **Problem:** Seven milestones are planned in six weeks, and their week ranges overlap (M1 is "week 1 to 2" while M0 is "week 1"). L811 forbids starting a milestone before the previous one is done.
  - M2 is about one week for: two adapters (APRA wide workbooks), four codelists, generated checks, WAP, a DAG factory, three calendar scrapers, deferrable sensors, and every input for four products (roughly 12 to 15 datasets from three publishers).
  - M7 is one week for Terraform covering 5+ services, OIDC, a deploy pipeline and a teardown test.
  - M8 has no time box and no done-criteria.
- **Why it matters:** The plan slips in week 2, and cuts made under pressure land on tests and observability, which is the stated quality bar. With an AI agent the real limit is human review time, and the plan has none.
- **Proposed fix:** Adopt the outline below (about 18 weeks). Ship real rates and labour pulse in v1. Move housing affordability and credit stress, which carry the APRA risk, to v1.1. Budget review time explicitly.

**A6 (major)**
- **Location:** s16 compared with s5.4-5.5, s10.1, s8.3 L520, s7.4, s13 L762-765; CLAUDE.md L24 and L51.
- **Problem:** No milestone delivers:
  - the compiler `k2e contracts build` (M0 only has models, JSON Schema and lint), although rule 1 requires regenerating from the first contract;
  - `k2e contracts diff`, which the every-PR checklist (CLAUDE.md L51) and CI stage 3 need from day one;
  - the 12 API endpoints other than observations, which the M5 islands and M6 MCP depend on;
  - the nightly rebuild check, archive backfill, `make seed`, `make rebuild` and table maintenance.
- **Why it matters:** The checklist cannot be satisfied from the first PR, and M5 and M6 inherit unplanned API work.
- **Proposed fix:** Assign each item explicitly (see the outline): compiler skeleton and diff in M0; API split between M1 (observations) and a later full-API milestone; rebuild check and maintenance in the orchestration milestone.

**A7 (major)**
- **Location:** CLAUDE.md L33 and L53; s3.3 #8 L163; s16 M4 L846-847.
- **Problem:** Every pipeline step must emit metrics, logs, traces and OpenLineage events from the first PR, but OTel, Prometheus, the OpenLineage emitters and Marquez arrive in M4.
- **Why it matters:** PRs in M1 to M3 either fail the checklist, or every adapter, publisher and product step is retrofitted in M4.
- **Proposed fix:** Move a baseline to M0:
  - structlog with context binding;
  - the OTel SDK with a console or OTLP exporter;
  - the OpenLineage client with file transport;
  - a test helper that asserts a step emits all four.

  M4 then only adds backends, dashboards and alerts.

**A8 (major)**
- **Location:** s8.2 L512, s7.2 L469, s7.3 L478; ADR 0010 L25; CLAUDE.md L27.
- **Problem:** `VintagePublished` "triggers exports, catalog refresh and downstream products", but has no transport, schema, delivery guarantee or named consumer.
  - Airflow assets only fire under Airflow, so after `k2e ingest` without Airflow nothing runs downstream.
  - Committing to Iceberg and then emitting the event is two separate writes. A crash between them loses exports and product runs permanently.
  - The catalog rebuild (Astro build, Pagefind, upload) has no runner, locally or on AWS.
- **Why it matters:** Downstream work silently goes missing. The rule that everything runs without Airflow is false for the whole downstream path.
- **Proposed fix:**
  - Make the Iceberg snapshot the event: publish writes `k2e.dataset_id` and `k2e.vintage_id` into the snapshot summary.
  - `k2e downstream run` scans snapshots since a stored cursor and is idempotent per vintage_id. The Airflow asset task calls the same command.
  - Name the catalog build runner and the upload and CDN-invalidation step.

**A9 (major)**
- **Location:** s4 L184 ("platform registry"), s8.2 L511, s11.4 L654, s7.2 L457, s7.5.
- **Problem:** Where operational state lives is undefined:
  - `ops.check_results` and `ops.incidents` (an Iceberg namespace or Postgres?);
  - the "platform registry" database;
  - `last_success`, the index of seen payloads, circuit-breaker state and calendar state.

  One Postgres holds Airflow, Lakekeeper (the Iceberg table pointers), Marquez and the registry, with no backup, RPO or RTO. Some state cannot be rebuilt from landing: catalog pointers, check results, incidents, and system-time history (a rebuild assigns new `system_from` values, which collides with invariant 5; flag this to the data-model reviewer).
- **Why it matters:** Losing that one Postgres volume (laptop, single-AZ RDS or an EC2 host) hides every table until it is re-registered, and loses audit history permanently.
- **Proposed fix:** Add s11.5 "Operational state": a table of each item with its store, whether it can be rebuilt, its backup (nightly pg_dump to a versioned bucket; keep Iceberg metadata files so tables can be re-registered), and RPO and RTO. Add a restore drill to the AWS milestone's done-criteria.

**A10 (major)**
- **Location:** s11.4 L655; s8.2; s6.5 invariant 8; s10.3.
- **Problem:** "Bad publish rollback (Iceberg snapshot rollback)" on the shared silver table also reverts every dataset published after the bad one. It also erases the platform's record of what it served, which contradicts the system-time model. Exports, product vintages, catalog pages and lineage already produced from the bad vintage are not handled.
- **Why it matters:** Rolling back one bad release corrupts other datasets and leaves stale artefacts downstream.
- **Proposed fix:** Define rollback as a forward correction:
  - a new publish that closes the bad rows on system time;
  - a `VintageRetracted` event;
  - recomputation of affected products;
  - exports marked withdrawn in their manifest.

  Allow snapshot rollback only on an audit branch before publish. Test the runbook in the WAP milestone.

**A11 (major)**
- **Location:** s10.1 L580-581, s10.3 L601, s6.1 L341, s6.5 invariant 8.
- **Problem:** Vintage responses and exports are declared immutable, but reprocessing after a parser fix (invariant 8) changes what an as-of-vintage query returns, because the predicate uses `system_to IS NULL`. It also changes what a vintage export should contain. Putting "retrieval time" in every response body makes stable ETags impossible.
- **Why it matters:** The CDN and clients keep serving corrected-away values indefinitely, and immutable exports stay wrong.
- **Proposed fix:**
  - ETag = hash of the query plus the dataset's latest published snapshot id.
  - Bounded `max-age`, plus a CDN invalidation on reprocess.
  - Exports at `exports/{dataset}/{vintage_id}/{snapshot_id}/`.
  - Move retrieval time to a header.

**A12 (major)**
- **Location:** s1.3 L50, s11.2 L643, s4 L181, s6.3 L365, s11.1 ("cache hit ratio"), s16 M8 L871.
- **Problem:** Each API request resolves the table through Lakekeeper, then reads metadata, the manifest list, manifests and data files from S3 through DuckDB, then applies the tri-temporal predicates. No cache or read model is defined, yet "cache hit ratio" is a metric. No sizing exists anywhere (series, rows, vintages per year), so the bucket partitioning on `series_key` cannot be checked. The only benchmark is in M8, after AWS. The 300 ms target has no load, window, warm-or-cold condition or measurement point.
- **Why it matters:** A likely miss on Fargate and S3 would be discovered last and force a redesign of the serving path. Without sizing, the 4 GB budget, the cost model and the XLSX exports are also unchecked.
- **Proposed fix:**
  - Define the SLI: server-side p95 over 28 days, warm, for a series of 5,000 rows or fewer, at a fixed request rate.
  - Add a sizing table and a scripted benchmark to M1's done-criteria.
  - If it misses, add a read model: on publish, write a per-dataset Parquet file sorted by series_key, while Iceberg stays the system of record.

**A13 (major)**
- **Location:** CLAUDE.md L34; s5.1 L210; s5.2 L227 and L269; s15 L796, L798 and L801.
- **Problem:** The licence lives in different places depending on where you look:

  | Where | What it says |
  |---|---|
  | CLAUDE.md L34 and s5.1 | The licence is in the `Source` contract |
  | Dataset example | `licence: CC-BY-4.0` on the Dataset, with `serving.public: true` and no confirmation state |
  | s15 | "a licence the platform recognises" (not "confirmed") and "to confirm per dataset" |

  The `third_party_content` flag has no contract kind and does not appear in the example.
- **Why it matters:** A non-negotiable gate has no single field to check. The example in the design doc violates rule 11 as written.
- **Proposed fix:**
  - `Source.licence = {id, url, confirmed: bool, confirmed_on, evidence}`.
  - `Dataset` may only narrow it: `licence_override`, `third_party_content: bool`.
  - Add a lint rule: `public` requires a confirmed source licence and no third-party content.
  - Fix the example.

**A14 (major)**
- **Location:** CLAUDE.md L30 and L35; s12.1 L691; s6.1 L337; s1.2 L39; s15 L802-803.
- **Problem:** Golden fixtures commit publisher payloads to git, including APRA and international data whose terms are still "check per publication" or "M6". Landing stores response headers, so recorded fixtures may carry cookies or tokens. The repo layout has no LICENSE, NOTICE or per-source attribution. Large XLSX binaries go straight into git history.
- **Why it matters:** If the repo is public this is redistribution without a licence, which is a stated non-goal, and possibly a secret leak.
- **Proposed fix:**
  - Gate fixture commits on the same licence check.
  - Add `tests/fixtures/golden/{source}/ATTRIBUTION.md`.
  - Trim fixtures to minimal slices.
  - Scrub headers against an allowlist.
  - Cap fixture size.
  - Add a LICENSE for the code.

**A15 (major)**
- **Location:** ADR 0002 L13; s12.1 L668-684.
- **Problem:** One `uv` workspace over `packages/*` and `services/*` means one dependency resolution for Airflow 3 (which brings its own FastAPI, SQLAlchemy and pydantic pins and a constraints file), dbt-core with dbt-duckdb, the API's FastAPI, the MCP SDK, PyIceberg and DuckDB. Where `transforms/` (dbt) gets installed is never stated. (Needs verification.)
- **Why it matters:** Version conflicts block M2 and M3, and Airflow's pins end up dictating the API's framework versions.
- **Proposed fix:** Amend ADR 0002:
  - Airflow gets its own image, built from Airflow constraints plus the `k2e` wheel.
  - dbt gets its own environment.
  - A CI job proves the wheel installs under Airflow constraints.

**A16 (major)**
- **Location:** s4 L181; ADR 0004 L15; CLAUDE.md L30, L35 and L55.
- **Problem:** DuckDB's iceberg and httpfs extensions download automatically at first use. They are outside `uv.lock`, digest pinning, the SBOM and the licence check, and they make tests touch the network.
- **Why it matters:** This breaks the supply-chain and hermetic-test rules and makes behaviour depend on whatever extension version is current.
- **Proposed fix:** Install pinned extensions at image build and through a CI cache step, set `autoinstall_known_extensions=false`, and list the extensions in the SBOM.

**A17 (major)**
- **Location:** s4 L193-198; ADR 0004 L3, ADR 0008 L3, ADR 0003; s16 M0 L818-819.
- **Problem:**
  - The spikes have no pass or fail criteria and no timebox ("if support is sufficient").
  - S3 says "confirm before M3" under a heading that says "required in M0".
  - ADRs 0004 and 0008 use the non-standard status "Accepted (pending ...)", and 0003 is not marked pending S4.
  - The M0 done-criterion "ADRs 0001 to 0012 accepted or amended" is already true today, so it tests nothing.
  - Spike ADRs have no numbers.
- **Why it matters:** The riskiest bets can "pass" on judgement, and building starts on unproven foundations.
- **Proposed fix:**
  - Set 0003, 0004 and 0008 to Proposed.
  - Give each spike a timebox of 2 days or less and runnable exit criteria:
    - S1: partitioned and sorted append and overwrite through PyIceberg; a DuckDB read through Lakekeeper with MinIO credentials; snapshot properties round-trip.
    - S2: branch write, branch read, and publish under a concurrent commit.
    - S3: dbt reads Iceberg and `k2e publish` commits the result.
    - S4: peak RAM under budget.
  - Record the results as ADRs 0013-0016 and name them in the M0 done-criteria.

**A18 (major)**
- **Location:** s14 L778-790; ADR 0012; s16 M7 L867.
- **Problem:**
  - The AWS table omits Marquez, the OTel collector and Prometheus (or replacements), the catalog build runner, the dbt runner, the Airflow triggerer and secret storage.
  - "Behind CloudFront or an ALB": CloudFront needs a stable origin, so an ALB (a fixed monthly charge) is likely required.
  - With no NAT and public subnets, every task needs a public IPv4 address, which is charged.
  - "Scheduled scale-down of non-serving tasks" stops Airflow, which must be running at release times.
  - There is no cost model.
- **Why it matters:** The budget cannot be checked until Terraform already exists, and the freshness SLO conflicts with scale-down.
- **Proposed fix:** Put a cost model (component, size, hours, $) in the M7 ADR before writing any Terraform. Evaluate the simplest option first: one small EC2 host running the same compose file, plus S3 and CloudFront, with secrets in SSM Parameter Store. (Verify prices.)

**A19 (major)**
- **Location:** s10.4 L614, s11.3 L649-650, s10.1 (`/v1/lineage`), s13 L761, s14; ADR 0009 L14-15.
- **Problem:** The lineage explorer is said to draw "graph from Marquez, from series to landing payload", but s11.3 says series-level lineage is something "generic tools don't provide", and payload lineage is just the `payload_id` column. The source for `/v1/lineage` is unspecified. Marquez sits in the optional `up-obs` profile and is missing from the AWS table, yet the catalog (M5) depends on it.
- **Why it matters:** The feature cannot work as described, and there are two lineage stores to run.
- **Proposed fix:** Serve `/v1/lineage` from `gold.product_series_lineage` plus `payload_id`. Make Marquez an optional sink for job-level OpenLineage events, or drop it in v1 and use the file transport.

**A20 (major)**
- **Location:** s1.3 L52, s10.2 L597, M6 L862; CLAUDE.md L30.
- **Problem:** "Agent accuracy 90%+" describes a model plus the server, but no model, temperature, run count or grader is defined. "Run in CI against fixtures" needs an LLM API key and network access, which contradicts "tests never hit the network".
- **Why it matters:** The measure cannot be falsified and the CI run is non-deterministic, costs money and needs a secret.
- **Proposed fix:**
  - In CI: deterministic tool-level tests, where each golden question maps to expected tool calls and values, with no LLM.
  - Separately: a scheduled LLM eval with a pinned model, 3 runs, a numeric-tolerance grader and committed results.

**A21 (major)**
- **Location:** s7.3 L475-476, s7.1 L430-436, s17 L880; ADR 0003 L13; CLAUDE.md L27 and L29-30.
- **Problem:**
  - Calendars are ingested from three HTML pages "as datasets with contracts", but no archetype parses HTML. Each would need an unlisted adapter with fixtures.
  - Deferrable sensors put release-detection logic inside Airflow trigger code, which cannot run from the CLI (rule 4), and need a triggerer process.
  - The ABS-Beta risk mitigation falls back to a "spreadsheet archetype" that does not exist.
- **Why it matters:** This is hidden adapter work in M2, a rule violation, and a mitigation that cannot be used.
- **Proposed fix:**
  - In v1, calendars are hand-maintained YAML validated by lint, plus the fallback poll.
  - Add `k2e probe <dataset>` (signals a new release through its exit code), called by a standard sensor in reschedule mode.
  - Drop deferrable sensors in v1.
  - Add an `abs_xlsx` archetype with a milestone, or reword the mitigation.
  - Verify whether ABS publishes a machine-readable calendar.

**A22 (major)**
- **Location:** s7.1 L432, s16 M6 L860-862; ADR 0007 L20.
- **Problem:** The `sdmx` adapter and its "quirks in the Source contract" are designed in M1 against ABS only. OECD, IMF and BIS are first touched in M6, where the done-criterion forbids Python changes. Their API versions and quirks are unknown; IMF may now use SDMX 3.0 (needs verification).
- **Why it matters:** The success measure is likely to fail by construction, in the second-to-last week.
- **Proposed fix:** Record one golden fixture each from OECD, IMF and BIS in M0, and make the M1 sdmx tests parse them.

**A23 (major)**
- **Location:** s4 L182, s5.3 L297, s8.3 L518, s16 M3 L842; there is no dbt ADR.
- **Problem:** Invariant 4 must be a hypothesis property test, but product logic lives in dbt models, so every generated example would need a dbt run (seconds each). Section 8.3 already re-implements every formula in Python for reconciliation. The result is two implementations, and the property test probably covers the copy rather than the shipped code.
- **Why it matters:** The test that guards the headline invariant may not test production code, and every formula is maintained twice.
- **Proposed fix:** Either implement products as pure Arrow or DuckDB SQL functions in `k2e` (one implementation, property-testable, no dbt in v1), or make the property test run the dbt-compiled SQL in-process. Record the choice in an ADR.

**A24 (major)**
- **Location:** absent everywhere (s6, s11, s16).
- **Problem:** There is no Iceberg table maintenance: per-release small appends to shared tables, snapshots accumulating, no snapshot expiry, compaction or orphan-file cleanup. Expiring snapshots interacts with time travel and with rollback.
- **Why it matters:** Metadata and small files grow without limit, slowing reads (see A12) and raising S3 request costs.
- **Proposed fix:** Add `k2e maintain`: expire snapshots older than N days while keeping tagged publish snapshots, compact weekly, and remove orphan files. Schedule it as a DAG with a runbook in the orchestration milestone.

**A25 (major)**
- **Location:** s16 L819, L836, L860-862, L867, L869-871; s1.3 L45-46 and L51; ADR 0010 L16 compared with s12.4 L733.
- **Problem:** Several done-criteria and success measures cannot be checked:
  - M0's "ADRs accepted" is already true.
  - M2's "run on schedule" needs real releases over the network.
  - M6's "record time taken" has no protocol.
  - "New archetype under 1 day" is measured nowhere.
  - M7's "within budget" needs a full billing month.
  - M8 has no done-criteria.
  - "Lighthouse 90+ across categories" names no pages, device or run count. ADR 0010 says CI enforces it, but CI stage 7 has no Lighthouse step.
- **Why it matters:** Milestones can be declared done arbitrarily, or never.
- **Proposed fix:**
  - M2: done when DAGs run end to end against a simulated calendar and a fixture server.
  - Onboarding protocol: start at `k2e new dataset`, stop at the merged PR, record the time in the PR template.
  - M7: done when the 7-day Cost Explorer forecast is within budget.
  - Lighthouse: a named page set, mobile, median of 3 runs, in CI.
  - Write done-criteria for M8.

**A26 (major)**
- **Location:** s1.3 L47, s11.2 L640, s5.3 L304; ADR 0008 L24.
- **Problem:** s1.3 says "queryable within 60 minutes of publication", while s11.2 says "published within 60 min, release calendar time vs VintagePublished". Neither defines:
  - a measurement window;
  - a denominator (unannounced releases found by a 6-hourly poll cannot meet 60 minutes);
  - where the product SLA (PT90M) sits.

  On a laptop the SLO measures uptime. "Within the 60-minute SLO" in ADR 0008 cannot be falsified. Possible lag of the ABS API behind the website needs verification.
- **Why it matters:** SLO burn alerts in M4 have no defined input.
- **Proposed fix:** SLI = announced releases with (publish time minus calendar time) of 60 minutes or less, divided by all announced releases, over a rolling 28 days. Measure it only once the platform is always on. Track unannounced releases separately and add the product SLO row.

**A27 (major)**
- **Location:** s10.2 L586, s14 L784, s10.1 L582; ADR 0011 L13.
- **Problem:** The MCP transport (stdio or streamable HTTP), hosting and auth are undefined, yet M7 deploys MCP on Fargate. A hosted MCP server calling the public API from one egress IP shares a single per-IP rate limit across all agents.
- **Why it matters:** This is an extra service, an auth question and a throttling bug.
- **Proposed fix:** Amend ADR 0011: in v1, MCP is a stdio package users run locally (`uvx k2e-mcp`) that calls the public API. No hosted task.

**A28 (major)**
- **Location:** s4 L170; CLAUDE.md L32; ADR 0001 L12; ADRs 0003 L8 and L19, 0004, 0006, 0007, 0009, 0011, 0012.
- **Problem:**
  - Section 4 says "Each has an ADR", but these have none: dbt, PostgreSQL as the shared metadata DB, pandera (which needs pandas or polars; verify whether it supports Arrow), GitHub Actions, the chart library, Pagefind and the MCP SDK.
  - ADR 0004 picks Lakekeeper with no comparison against other REST catalogs.
  - These ADRs list no alternatives: 0006 (none against ODCS), 0007 (none against dlt or Singer), 0009 and 0012 (none against a single host).
  - ADRs 0004, 0009 and 0011 bundle independent decisions, and 0009 also defines a gold table.
  - None of the ADRs use the MADR headings that 0001 mandates.
  - ADR 0003 justifies Airflow by "target roles", a goal that s1.1 does not state and that goal 8 ("light to develop") contradicts.
- **Why it matters:** Rule 9 is already broken, and the main trade-offs look unjustified.
- **Proposed fix:**
  - Add ADRs for dbt, Postgres, the Lakekeeper selection and the validation library.
  - Add alternatives sections to 0006, 0007 and 0012.
  - Split 0004 into table format, catalog and query engine.
  - Add a goal: "demonstrate industry-standard platform tooling".

**A29 (minor)**
- **Location:** s5.5 L327, s8.1 L506, M3 L842, M4 L848, M5 L853-854, M6 L860.
- **Problem:** Several items are ordered before what they depend on:

  | Item | Needs | Problem |
  |---|---|---|
  | Drift test (M1) and warnings (M2) | `ops.incidents` | Incidents arrive in M4 |
  | M3 "revision-aware chart" | Revision viewer | Viewer arrives in M5 |
  | Status page (M4) | Catalog | Catalog arrives in M5 |
  | Datasets onboarded by hand (M2) | Scaffolder | Scaffolder arrives in M6 |
  | Publish (M2) "triggers exports" | Exports | Exports arrive in M5 |
- **Why it matters:** Each of these means building twice or faking it.
- **Proposed fix:** A minimal incidents table and `k2e incidents` in M1; the revision chart component built in the products milestone; the scaffolder in M2, used to onboard M2's datasets.

**A30 (minor)**
- **Location:** s11.2 L641, s1.3 L48, s16.
- **Problem:** "0 blocking-check bypasses", measured from `ops.check_results`, cannot be falsified, because a bypass leaves no record. Invariants 6 and 7 appear in no milestone's done-criteria.
- **Why it matters:** The correctness claim cannot be shown.
- **Proposed fix:** Publish requires a passing `check_results` row that references the exact audit snapshot id. A nightly job counts main snapshots with no matching pass. Add invariant 6 to the WAP milestone and invariant 7 to the lineage milestone.

**A31 (minor)**
- **Location:** s3.3 #8 L163; CLAUDE.md L33; s11.1.
- **Problem:** "Metrics ... with shared correlation IDs (run_id, dataset_id, vintage_id)" implies metric labels with unbounded cardinality. Short-lived task processes cannot be scraped by Prometheus.
- **Why it matters:** Prometheus cardinality blows up, or metrics go missing.
- **Proposed fix:** Correlation IDs go on logs, traces and lineage only. Metric labels are limited to dataset_id, source, stage and severity. Push metrics through OTLP to the collector.

**A32 (minor)**
- **Location:** s6.1 L339-340, s6.6 L410, s11.3 L649, s4 L184, s7.4 L482, s13 L759-770, s4 L197; CLAUDE.md L11-19; DESIGN L8.
- **Problem:** Names and lists disagree:
  - `gold.product_series` vs `gold.product_series_lineage`.
  - `silver.series_breaks` and the `ops.*` tables are missing from the layers table.
  - "Platform registry" is never defined.
  - `vintage_origin` appears in no schema.
  - `make seed`, `k2e publish` and `k2e products backfill` are missing from the command lists.
  - `make down` and `make lint` are missing from s13.
  - The repo is called `k2-economics` in the docs but the folder is `k2-economics-platform`.
- **Why it matters:** An AI agent will invent the missing pieces inconsistently.
- **Proposed fix:** One table inventory (name, layer, store, owner module, rebuildable) and one command list that both documents reference.

**A33 (minor)**
- **Location:** s5.4 L309, s10.1 L578, s3.2.
- **Problem:** Generated files are "never committed except where noted", but nothing is noted, while the OpenAPI spec is "generated and committed". Airflow and dbt need build outputs at runtime, but nothing says who runs `contracts build` in the images.
- **Why it matters:** Generated files will drift, or the runtime will fail.
- **Proposed fix:** List the committed outputs (openapi.json), run `k2e contracts build` at image build, and have CI check that the build is reproducible.

**A34 (minor)**
- **Location:** s3.2 L107-152.
- **Problem:** The container diagram contradicts the prose:
  - Postgres, the single point of failure behind four databases, is missing.
  - Airflow has arrows only to the adapters, not to quality, dbt or publish.
  - Marquez has no link to the catalog or API.
  - The release calendar and the catalog rebuild trigger are missing.
  - Only the adapters and the API emit to OTel.
- **Why it matters:** The diagram hides the main single point of failure and the event path.
- **Proposed fix:** Redraw it.

**A35 (minor)**
- **Location:** CLAUDE.md L17, L43 and L49; s12.4 L727-735; s12.3 L721.
- **Problem:** The local and CI checks differ:
  - `make lint` (ruff, mypy, eslint, tsc) differs from pre-commit, which adds prettier, yamllint and gitleaks.
  - There are no make targets for integration, dbt or web tests, so workflow step 5 cannot catch failures in CI stages 5-7.
  - The coverage floor covers `packages/` only, excluding the API and MCP.
- **Why it matters:** Checks pass locally and fail in CI, and the serving code has no coverage floor.
- **Proposed fix:** `make lint` runs `pre-commit run --all-files`; add a `make ci` that mirrors CI; extend coverage to `services/`.

**A36 (minor)**
- **Location:** s13 L772, s4 L198, s3.3 #9 L164.
- **Problem:** "Core stack under 4 GB" has no measurement method. It covers Airflow 3 (API server, scheduler, DAG processor, triggerer), Postgres, MinIO, Lakekeeper, the API and the web app (needs verification). The "separate services for realistic runs" profile is never defined, and "same images locally and on AWS" ignores that the topology differs.
- **Why it matters:** The budget cannot be checked.
- **Proposed fix:** Measure peak `docker stats` RSS during `make e2e` and make it S4's exit criterion. Define the extra profile or drop it.

**A37 (minor)**
- **Location:** s10.1 L582, s1.2 L37, s5.5 L326, s10.1 L565 with s10.4 L617, s4 L187, s10.3 L601, s12.4 L737.
- **Problem:** Several features cost more than they serve:
  - Optional API keys contradict the "no user accounts" non-goal and need key storage.
  - The side-by-side contract-version serving window has no mechanism and no consumers.
  - There are two search engines (Pagefind and `/v1/series?q=` with no index).
  - The chart library is left as "Observable Plot or ECharts".
  - XLSX is exported for every vintage, which risks the XLSX row limit.
  - release-please is used with nothing published.
- **Why it matters:** Each adds cost against no stated goal.
- **Proposed fix:** Drop API keys and side-by-side serving (keep deprecation headers). Make API search a simple filter on `silver.series`. Pick one chart library. Export XLSX only for latest and under a row cap. Drop release-please.

**A38 (minor)**
- **Location:** s10.1 L582, s12.5 L744-745, s14 L790.
- **Problem:** Every public request triggers S3 reads. The CDN cache policy is undefined. Per-IP rate limiting behind CloudFront needs trusted `X-Forwarded-For` handling. Bulk-download egress is unbounded. Budget alarms alert but do not stop spending. Auth for Lakekeeper on AWS is unspecified.
- **Why it matters:** The cost target and the catalog are exposed to scraping.
- **Proposed fix:**
  - CDN caching for exports and immutable responses.
  - Rate limiting keyed on the CloudFront client-IP header.
  - A hard-stop action at 100% of budget, such as scaling the API to 0.
  - Lakekeeper reachable only inside the security group.

**A39 (minor)**
- **Location:** CLAUDE.md L39 and L59; s6.3 L361; s3.3 #1 L156 compared with s12.1 L674.
- **Problem:**
  - "Acceptance criteria from the current milestone" assumes a task backlog and a current-milestone marker that do not exist.
  - The schema is labelled "(simplified)", yet changing it needs owner approval, so every column the agent adds triggers a question.
  - `k2e-core` holds both ports and Iceberg IO, which contradicts the hexagonal core.
- **Why it matters:** The agent workflow stalls or improvises.
- **Proposed fix:** Track milestones and tasks in GitHub milestones. Finalise the silver schema as an M1 deliverable with one sign-off. Move Iceberg IO to a storage adapter package.

**A40 (minor)**
- **Location:** s17 L877-885.
- **Problem:** The risk register is missing:
  - permanent vintage gaps (A3);
  - review bandwidth for AI-generated code;
  - young dependencies (Airflow 3, Lakekeeper, PyIceberg branches, DuckDB Iceberg);
  - dependency conflicts (A15);
  - publisher blocking or terms of use for automated access;
  - public-endpoint cost amplification (A38);
  - the timeline itself (A5).
- **Why it matters:** The largest real risks have no mitigation.
- **Proposed fix:** Add these rows, each with an owner and a trigger.

## Proposed milestone outline (about 18 weeks, solo with an AI agent, with review time budgeted)

- **M0 Foundations (1.5 wk):**
  - Work: scaffold, core compose stack, CI stages that have content, contract models with lint, diff and a compiler skeleton, observability baseline (A7), licence-gated golden fixtures for ABS, RBA, APRA, OECD, IMF and BIS, sizing table, open question 1 answered.
  - Done when: `make bootstrap up test` passes on a clean machine; spikes recorded as ADRs 0013-0016 with pass or fail; stack RAM measured.
- **M0.5 Landing capture (0.5 wk, needs owner approval):**
  - Work: `k2e land` with an ingest ledger, writing to a versioned, Object-Locked bucket on an always-on host.
  - Done when: 7 consecutive days are captured with no gaps; a restore is tested.
- **M1 ABS CPI slice (2 wk):**
  - Work: sdmx adapter (international fixtures parse), ledger states, bronze and silver writes, temporal library, archive CPI vintages, minimal API plus benchmark, one chart page, minimal incidents, drift detection.
  - Done when: as-of answers are correct across archived and live vintages; invariants 1, 2, 3, 5 and 8 pass as property tests; p95 is measured against the target; the drift fixture opens an incident; `make e2e` is green.
- **M2 Quality, WAP, publish (1.5 wk):**
  - Work: generated checks, WAP per S2, concurrency model, snapshot-based events with `k2e downstream run`, rollback by retraction.
  - Done when: a broken fixture is blocked (invariant 6 property test); two concurrent dataset publishes both succeed; the retraction runbook has been executed.
- **M3 RBA, APRA and inputs for two products (2 wk):**
  - Work: `rba_table`, `apra_xlsx`, codelists, the scaffolder used for every dataset, calendar YAML.
  - Done when: every input for real rates and labour pulse publishes through the CLI only; onboarding time is recorded under the protocol.
- **M4 Orchestration (1 wk):**
  - Work: DAG factory, release-time schedules with `k2e probe`, fallback poll, assets, maintenance and nightly rebuild-check DAGs.
  - Done when: a simulated calendar on a fixture server drives ingest, publish and the product run with no manual step; the rebuild-check diff is empty.
- **M5 Products, first two (2 wk):**
  - Work: product runtime, point-in-time recompute, backfill, reconciliation, revision-aware chart.
  - Done when: the invariant 4 property test runs the shipped transform code; UC2 is answerable through the API.
- **M6 Full API, observability backends, lineage (1.5 wk):**
  - Work: all `/v1` endpoints, schemathesis, Prometheus, Grafana, alerts, lineage from platform tables, status page.
  - Done when: a late release and a blocking failure both alert and appear on the status page; `/v1/lineage` reaches `payload_id` from a product series (invariant 7).
- **M7 Catalog (2 wk):**
  - Work: everything in s10.4, plus exports with manifests.
  - Done when: Lighthouse 90+ on the named pages (mobile, median of 3); axe is clean; Playwright passes for UC1-3.
- **M8 Agents and scale-out (1 wk):**
  - Work: stdio MCP, tool-level tests in CI, nightly LLM eval, OECD, IMF and BIS onboarded through YAML.
  - Done when: UC4 passes as a CI test; UC5 passes in the eval; three international datasets need no Python diff.
- **M9 AWS (1.5 wk):**
  - Work: cost-model ADR first, then Terraform (landing in a separate state), deploy, backups.
  - Done when: 14 days of running; the cost forecast is within budget; the restore drill passes; SLOs are measured from here on.
- **M10 Launch hardening (1 wk):**
  - Done when: the README quickstart works on a clean machine; every runbook has been exercised once; the benchmark is published.
- **v1.1:** housing affordability and household credit stress.

## Questions only the owner can answer

1. May an always-on landing capture (small S3 cost) start before M7, despite the "ask before AWS" rule? If not, do you accept permanent vintage gaps?
2. Will the repo be public? That decides whether fixtures can be committed before each licence is confirmed.
3. Is the 6-week timebox fixed (then cut to two products) or is the scope fixed (then about 18 weeks)?
4. Is demonstrating Airflow, Iceberg, Fargate and Terraform an explicit goal? If not, cron plus the CLI and a single host are simpler.
5. Which use cases must run on real history, and do archived CPI and Labour Force vintages exist?
6. Is MCP a local stdio package or a hosted server? Which model and budget define "agent accuracy"?
7. Is the AWS budget a hard ceiling (which needs an automatic stop) or an alarm? Are single-AZ, single-host and a 24 h RPO acceptable?
8. Will you approve per-dataset silver and gold tables (a schema change) to make WAP and rollback per dataset?
9. Who reviews AI-generated PRs, and how many hours a week?
10. Can products depend on other products in v1 (open question 3)?

## Claims that need external verification

- PyIceberg: branch writes, cherry-pick or publish to main, snapshot summary properties, retry on commit conflict.
- DuckDB Iceberg: reads through Lakekeeper with MinIO credentials, reading refs other than main, write support, offline extension install.
- Airflow 3: standalone RAM, whether a triggerer is required, constraint conflicts with FastAPI, pydantic and dbt.
- Whether pandera supports pyarrow tables.
- The s7.1 ABS facts (API URL, Beta status, CPI collection change, base period), ABS API lag behind website release times, and whether a machine-readable ABS calendar exists.
- API versions of IMF, OECD and BIS (SDMX 2.1 or 3.0) and their rate limits.
- Licence terms for ABS (API and spreadsheets), the RBA text quoted in s15, APRA, and the international sources.
- Availability of product inputs: an ABS dwelling-values series, household disposable income, and APRA MADIS granularity.
- AWS prices for Fargate, ALB, public IPv4, RDS t4g.micro, VPC endpoints and CloudFront egress; the claim that MWAA was rejected on cost.
- The current Lighthouse category set; the XLSX row limit against actual dataset sizes.
