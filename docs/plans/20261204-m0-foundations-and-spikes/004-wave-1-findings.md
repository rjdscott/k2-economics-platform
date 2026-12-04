# M0 wave 1: findings and their consequences

- Date: 2026-12-04
- Practice: work-plan
- Status: Final
- Author: lead session, from the reports of the wave 1 agents (Opus and Sonnet)
- Links: [001-plan.md](001-plan.md), [PLAN.md](../../PLAN.md), research records listed below

This file is the single place that joins up what wave 1 found. Each finding lives in full in its own record; this file says what it means for the design and plan, what is still unverified, and who decides. It changes no decision by itself.

## Records produced in wave 1

| Task | Record | Result in one line |
|---|---|---|
| M0.1 | code: root workspace, `packages/k2e-contracts`, `packages/k2e-cli` | `uv run k2e --version` works; test written first |
| M0.3c | `docs/runbooks/001-repository-settings.md`, community files | Owner checklist: A1 to A3 verify only, B1 to B10 for the owner (B1, private vulnerability reporting, before the wave 1 pull request merges); LICENSE hash-checked |
| M0.10 | `docs/research/20261204-archive-availability/001-findings.md` | ABS keeps dated past releases; no RBA retention statement found (the RBA says tables may be withdrawn); APRA per-release vintages unconfirmed; Job Vacancies and WPI not checked |
| M0.10b | `docs/research/20261204-third-sdmx-publisher/001-findings.md` | Eurostat recommended, conditional on a person reading its API terms; ECB runner-up; OECD terms unreadable |
| M0.11 | `docs/research/20261204-sizing/001-findings.md` and `size.py` | Data is small; landing can be very large under the current capture design |
| pre-M0.12 | `docs/research/20261204-s3-stand-in-image/001-findings.md` | Partly complete: MinIO is no longer maintained; SeaweedFS recommended; Lakekeeper image and SeaweedFS image questions open (W1-3) |
| OT1 input | `docs/research/20261204-abs-rba-licence-and-access-terms/001-findings.md` | ABS CC BY 4.0 for website material; RBA tables appear to be under Financial Data terms |
| M0.0 | `docs/adr/0028-yaml-library.md`, `docs/research/20261204-yaml-library/001-findings.md` | ruamel.yaml recommended (Proposed, owner accepts) |
| M0.17 | `docs/spikes/20261204-s5-dbt-sql-property-tests/`, `docs/adr/0029-property-tests-compiled-temporal-sql.md`, code in `spikes/20261204-s5-dbt-sql-property-tests/` | Pass: E1 to E5 locally; E3 and E4 on two GitHub-hosted runs ([47261500233](https://github.com/rjdscott/k2-economics-platform/actions/runs/47261500233), [47265001066](https://github.com/rjdscott/k2-economics-platform/actions/runs/47265001066)); ADR 0029 sets 50 examples per property on pull requests |

## How the findings touch the design

```mermaid
flowchart LR
  SZ["Sizing (M0.11)"] --> F1["Landing cost: every ABS fetch is a new object"]
  F1 --> D74["DESIGN 7.4 capture"]
  F1 --> A17["ADR 0017 cost model"]
  F1 --> A18["ADR 0018 hash and fetch log"]
  AR["Archive availability (M0.10)"] --> F2["ABS past releases exist"]
  F2 --> OI2["PLAN open item 2"]
  F2 --> M215["PLAN M2.15 archive ingest"]
  S3["S3 stand-in (pre-M0.12)"] --> F3["MinIO unusable"]
  F3 --> S6["Spike S6 tournament, wave 2"]
  S6 --> ADRN["ADR 0034, owner accepts (OT8)"]
  ADRN --> M012["PLAN M0.12 compose stack"]
  TP["Third publisher (M0.10b)"] --> F4["Eurostat"]
  F4 --> M94["PLAN M9.4"]
  TR["ABS and RBA terms"] --> F5["RBA per-series sources unknown"]
  F5 --> OT1["Owner task OT1"]
  F5 --> M09["PLAN M0.9a real fixtures"]
```

## Findings that need a decision

### W1-1. Landing cost under always-on capture (must be settled before M1)

- Finding (sizing F-1, F-2): the ABS documentation states that `meta.id` changes with every request; `meta.prepared` was observed to differ in one earlier live test (the documentation only calls it the time the message was prepared). Either way no two responses are byte-identical. The landing key is the SHA-256 of the exact response bytes (DESIGN section 6.1, landing row), so every fetch stores a new full object.
- Checked by the lead against DESIGN.md: the landing key is the raw-byte hash; the example contract has `fallback_poll: "0 */6 * * *"`; the cheap `k2e probe` exists in the design but is built in M4.3, while capture starts in M1. The gap is real for M1 to M3.
- Size (estimates from documentation, not measured): Labour Force about 230 MB per full fetch (expected case; 2.3 GB high case). At one fetch every 6 hours that is about 1.8 TB over five years; hourly, about 100 TB. With probe-then-fetch the whole landing store is about 14 GB.
- Options:
  1. `k2e land` computes the canonical hash before writing and, when it equals the latest landed payload's canonical hash, writes only the fetch-log manifest (a recorded "seen unchanged") and no new object. Smallest change; keeps exact bytes for every distinct content.
  2. Bring `k2e probe` forward from M4.3 to M1 for ABS, and fetch in full only when the probe says new content is likely.
  3. Slow the per-source fallback poll (for example daily) and accept the remaining growth.
  4. Scope the Labour Force contract to the series the labour market pulse needs, which cuts the payload itself.
- Owner decision O35: ABS needs at most one fetch a day, so the ABS fallback poll becomes daily (option 3).
- Lead ruling 1 ([005-owner-decisions-wave-1-review.md](../20261204-v1-implementation-plan/005-owner-decisions-wave-1-review.md)): a daily poll alone still stores a new full copy every day, because every ABS response has a unique `meta.id`: about 230 MB a day for Labour Force, roughly 420 GB over five years (estimate). So a Proposed ADR amending 0017 and 0018, written in wave 2 and accepted by the owner, proposes the daily poll plus option 1: `k2e land` stores a payload only when its canonical hash differs from the latest stored payload of that dataset, and otherwise records the fetch in the fetch log as seen and unchanged. Option 4, scoping the Labour Force contract to fewer series, is not decided; it waits for real payload measurements. Option 2 stays in M4.
- To verify first: which fields vary between fetches (`meta.id`, `meta.prepared`, anything else). This needs two real payloads, so it waits for confirmed ABS terms.

### W1-2. ABS archives of past vintages exist (feeds PLAN open item 2)

- Finding (archive C-001, C-002, C-007): the ABS website keeps dated previous-release pages with downloads under CC BY 4.0; Labour Force lists releases back to December 1993. DESIGN's statement that publishers keep no archive is true of the ABS Data API only.
- A previous-release page shows its release date and time, so an archived vintage can carry a documented `vintage_from` with a precision flag, not only "first seen by the platform".
- Not yet known: whether the old files are complete and parseable; only CPI was confirmed to carry downloads. Old release URLs are not predictable and must be discovered from each dataset's release list.
- Consequence: real revision history for ABS from the first day is possible. This is the platform's main point of difference.
- Owner decision O36: a small spike, after the owner confirms ABS terms (OT1), checks that old release files are complete and parseable for CPI and Labour Force. The owner decides where archive ingest goes with that evidence. No plan change until then.
- RBA: no statement that dated versions are kept was found, and the RBA says tables may be withdrawn or discontinued at any time. That is not a confirmed absence, but nothing can be planned on, so RBA history is assumed to start at capture. The "Changes to Statistical Tables" page has an RSS feed worth capturing as metadata.
- APRA: back-series files exist from 2019; whether they are per-release vintages is unconfirmed (archive C-015), and whether they count as backfill or archive is decided at v1.1.
- Gap carried (peer review R-015): previous releases of Job Vacancies and WPI, two v1 inputs, were not opened, so M0.10 gives no yes or no for them. A person opens each release list before the owner decides open item 2.

### W1-3. Local S3 stand-in: MinIO is out (needs an ADR before M0.12)

- Finding: MinIO's repository states it is no longer maintained (archived 25 April 2026) and is distributed as source only; no community image is named.
- Recommendation in the record: SeaweedFS (Apache-2.0, maintained, documented versioning, Object Lock, conditional headers and multipart; a worked Iceberg example in DuckDB's documentation; named in Lakekeeper's documentation). Runner-up RustFS.
- Constraint: Lakekeeper warns that remote signing is unsafe on SeaweedFS, so the stack uses vended credentials.
- Gap: DuckDB's SeaweedFS example uses SeaweedFS's own embedded Iceberg REST catalog, not Lakekeeper over SeaweedFS storage. Lakekeeper with SeaweedFS storage and vended credentials is therefore untested by any documentation example and must be proven by running it (spike S6).
- Unconfirmed: image digests, non-root user, arm64, footprint, per-header conditional write support.
- Status: pre-M0.12 is partly complete (peer review R-005). Unanswered: whether the Lakekeeper image runs as non-root and exposes a health endpoint (the plan's second question); SeaweedFS image digests, non-root user and arm64; Lakekeeper on SeaweedFS storage with vended credentials.
- Owner decision O37: the stand-in is decided by research and a tournament of candidates, not by documentation alone, and the option of no local stand-in (real S3 only) is weighed seriously alongside them. The owner decides from the tournament record.
- Lead ruling 2 ([005-owner-decisions-wave-1-review.md](../20261204-v1-implementation-plan/005-owner-decisions-wave-1-review.md)), which replaces the earlier ruling that spike S1 would prove the combination: the tournament is its own spike, S6 (task M0.18, wave 2), with its own throwaway stack. Each candidate runs the same script: Lakekeeper catalog with vended credentials, PyIceberg append and branch operations, DuckDB read, conditional writes, versioning and Object Lock. The real-S3-only option is assessed on cost, offline development, continuous integration on fork pull requests and credentials. The record feeds ADR 0034. Order: S6, then ADR 0034 accepted by the owner (OT8), then M0.12 builds the compose stack, then S1 runs on that stack. No AWS resources are created. The three unanswered questions above are S6 exit criteria. The M0 plan (001-plan.md) carries the task, wave, spike and OT8 changes, and lists the matching PLAN.md change for the wave 2 pull request.

### W1-4. Third SDMX publisher: Eurostat (M9)

- Finding: Eurostat permits reuse of data and metadata with acknowledgement and allows modification if stated, with a mandatory disclaimer of Eurostat's non-responsibility on modified data; its Statistics API (JSON-stat) is stated open for public use, and the same page does not say this explicitly of the SDMX services. The ECB conditions free reuse on statistics (including metadata) being unmodified (confirmed verbatim on 2026-12-04), which may clash with a transform pipeline; its API terms pages could not be read.
- Constraint: use EU-only datasets; third-party and some non-EU data are excluded. Attribution cites the dataset DOI and access date.
- The choice is conditional: the evidence that Eurostat's terms permit automated access is only partly, so a person reads the Eurostat API terms before M9.4 (peer review R-015).
- OECD: every terms page returned 403. Licence, automated-access terms and the rate limit are unconfirmed; a person must read them before M9. BIS may block an IP address without notice and states no numeric limit, so capture treats a block as a pause.

### W1-5. ABS and RBA terms for real fixtures (owner task OT1)

- ABS: website material is CC BY 4.0. Whether that covers Data API output is unconfirmed (the API guide has no licence text). No key and no stated rate limit.
- RBA: statistical data is Excluded Material under Section 2 (not CC BY) and is governed by Section 5 (Financial Data terms); this is confirmed, not an inference, although the notice does not use the words "statistical tables". Reproduction is allowed without implied endorsement, attributed as "Source: Reserve Bank of Australia [year]" or "Source: RBA [year]". Extra Section 5 conditions: third-party content needs the third party's consent; no improper commercial exploitation (for example charging for access without saying the data is free on the RBA site); the RBA may withdraw or amend the data. The Cash Rate in F1 is under Section 4, with the same no-endorsement condition. Section 8 allows links "in a way that is fair and legal" but says you must not frame the site or link to it from a site you do not own, which matters for links in a public repository.
- RBA third-party series are unresolved: the per-series source rows are inside the table files, which agents may not download before terms are confirmed. Warning signs: an F1 Treasury Note series with no stated current source, and pre-2021 history removed from F2 "for commercial reasons".
- Pages a person must read: the ABS "Attributing ABS material" page; RBA copyright sections 4 to 6; the F1 and F2 source rows. The record ends with a checklist per publisher.
- Blocks only M0.9a (real fixture slices). Synthetic fixtures cover every test until then.

### W1-6. YAML library: ruamel.yaml (ADR 0028, owner accepts)

- Finding, from running each candidate: ruamel.yaml with its default loader is the only option that meets every driver with library defaults: YAML 1.2 scalars (PyYAML turns `NO` into `False` and `11:30` into `690`), duplicate keys as errors (PyYAML keeps the last value silently and can collapse `NO` and `no` into one key), line and column on every node for contract lint, safe loading, shipped types, no required dependencies, MIT licence.
- Rejected: PyYAML (the behaviours above); strictyaml (last release 2023, refuses the flow style DESIGN section 5 uses); pydantic-yaml (errors carry no line or column).
- Risks: ruamel.yaml appears to have one maintainer and its README warns that a packaging rule change may block future uploads; the pin `>=0.19.1,<0.20` covers the present.
- Consequences for later tasks: exact decimals in contracts are written as quoted strings, because an unquoted decimal loses digits before validation sees it (`123456789012.123456` became `123456789012.12346` in the test); M0.4 adds a `Decimal` validator that rejects floats, and DESIGN section 5.3's `max_abs` example needs quoted values. M0.2a adds a ruff rule banning `import yaml`, since PyYAML arrives indirectly through pre-commit and yamllint. DESIGN section 4 gains a YAML row once the ADR is Accepted.

### W1-7. Spike S5: property tests on compiled dbt SQL are fast enough, locally and on hosted runners, at 50 examples per property (ADR 0029, feeds ADR 0016)

- Question: can hypothesis drive the dbt-compiled temporal SQL on in-memory DuckDB against a naive Python replay fast enough to run on every pull request?
- Result, local machine (28 logical CPUs; versions pinned in the spike lock file): 200 examples per session in 3.7 to 6.7 seconds including one dbt compile (46 to 88 examples a second); the projected full suite for invariants 1 to 5 and 8 at 100 examples per property takes 21 to 27 seconds on fast cores and 38 to 39 seconds on four slow cores, against a 60 second budget.
- The tests have teeth: five seeded mutants of the temporal SQL (for example `system_from <= S` changed to `<`) are all killed. One mutant survived at first, which exposed a weak generator; each example now also checks "latest as served" at every recorded publish instant.
- Method findings worth keeping: compile dbt once per session in process; send each example's queries as one `UNION ALL` statement (1.4 to 1.6 times faster); single-core speed matters far more than core count; shrinking a failing example can take about a minute, so a red run can exceed the budget.
- Result, GitHub-hosted standard runner ([run 47261500233](https://github.com/rjdscott/k2-economics-platform/actions/runs/47261500233), `spikes.yml` on pull request 2): `nproc=4`, AMD EPYC 9V74; dbt compile 3.45 seconds; 200 examples, 0 failures, 18.55 ms per example; `session_seconds=7.584`, shell `real 0m7.937s`: E1 and E3 pass. Projected suite 36.9 seconds at 100 examples per property, largest PR count that fits 177: E4 passes. The `sys-visible` mutant is killed on the first example: E2 passes. The spike passes inside its timebox.
- Result, second hosted run ([run 47265001066](https://github.com/rjdscott/k2-economics-platform/actions/runs/47265001066), same workflow, head `139bd3c`): `nproc=4`, AMD EPYC 7763; dbt compile 4.61 seconds; 200 examples, 0 failures, 29.14 ms per example; `session_seconds=10.976`, shell `real 0m11.457s`; projected suite 56.3 seconds at 100 examples per property, largest PR count that fits 107. E1 to E4 pass again.
- What the hosted runs changed: the same runner label landed on two CPU models 1.6 times apart per example, and both compiles were slower than any local run. At 100 examples per property the slower runner leaves 3.7 of 60 seconds; at 50 it projects 33.0 seconds (22.1 on the faster one).
- ADR 0029 (Proposed, waiting only on owner acceptance, OT4), revised by lead ruling 3: 50 examples per property on pull requests, 1,000 nightly, boundary mutants for each temporal macro nightly; the PR count never goes below 50, and ADR 0016 is reopened if 50 does not fit. ADR 0016 stays Proposed; it also waits on spike S3.

## Findings that need no decision

- Data volume is small: about 13.7 million silver rows and under 1 GB after five years (expected case). The 300 ms p95 target is not threatened by volume.
- Daily RBA series reach about 5,100 rows, just over the 5,000-row boundary in the latency SLI; the M2.12 benchmark reports them separately.
- Bronze (about 34 GB) and exports (about 31 GB) outweigh silver, because every vintage exports the whole dataset.
- Daily RBA tables, the ledger and lineage tables produce many small files; `k2e maintain` compaction matters there.
- pnpm 9.15 predated the `minimumReleaseAge` (pnpm 10.16.0) and `strictDepBuilds` (pnpm 10.3.0) settings the plan wanted. After review R-011, wave 1 pins pnpm 12.22.0, the newest pnpm 12 release older than 14 days, and sets both in `pnpm-workspace.yaml` (`minimumReleaseAge: 20160`, 14 days in minutes, as Renovate; `strictDepBuilds: true`). The policy then rejected prettier 3.10.2, published on 3 December 2026, so prettier is pinned at 3.10.1. pnpm 12 records its own version, with integrity hashes, in `pnpm-lock.yaml`. `tests/repo/test_ci_policy.py::test_pnpm_policy` checks the pin and both settings; M0.3.2 adds its other policy tests to that file.
- ruff 0.17 formats Markdown; Markdown is excluded from `ruff format` in the root `pyproject.toml`. Only `spikes/` is excluded from ruff, because throwaway spike code is not product code; after review R-010 `docs/` is linted, which covers the sizing script.

## Verification status

- Sources re-opened on 2026-12-04 by an independent verifier; claims, verbatim evidence and corrections are in [005-wave-1-verification.md](005-wave-1-verification.md). The research records were corrected in place.
- One grade per finding (corrected after re-review R-021):
  - Fully supported: W1-2 ABS part; W1-5.
  - Supported with corrections: W1-3 (MinIO, the SeaweedFS licence and features and the Lakekeeper warning hold; the DuckDB example is SeaweedFS's own catalog, not Lakekeeper); W1-4 (the Eurostat, ECB and BIS terms hold; "open for public use" is stated for the Statistics API only, and the Eurostat disclaimer was added).
  - Partly supported: W1-1 (the per-request change is documented for `meta.id`; `meta.prepared` rests on one live test; the size figures are unmeasured estimates).
  - Unconfirmed: W1-2 RBA part. The quoted RBA text holds, but no retention statement was found, so "the RBA keeps no dated vintages" is unconfirmed, not supported (archive C-009 and C-012, review R-006).
  - Not re-opened: W1-2 APRA part. Not part of this check: W1-6 and W1-7, which rest on other records.
- Still unverified: the ABS "Attributing ABS material" page (did not render); whether `meta.prepared` or any other field varies per request; RBA F1 and F2 per-series sources; ABS Data API licence coverage and rate limits; OECD terms (403) and ECB Data Portal API terms (503); SeaweedFS per-header conditional writes, image digests, non-root user, arm64 and footprint; sizing numbers (estimates); the APRA claims (archive C-014 to C-018); whether the Labour Force archive entries carry downloads, and whether the December 2019 and later releases are complete; the RBA revision quotes of archive C-010 (8 October 2024 and 21 October 2021).
- Agent-reported test and lint results are re-run by the lead when the task branches are merged into the wave branch.
