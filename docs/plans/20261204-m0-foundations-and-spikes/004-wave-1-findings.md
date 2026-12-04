# M0 wave 1: findings and their consequences

- Date: 2026-12-04
- Practice: work-plan
- Status: Draft (two wave 1 tasks still running; lead re-check of sources pending)
- Author: lead session, from the reports of the wave 1 agents (Opus and Sonnet)
- Links: [001-plan.md](001-plan.md), [PLAN.md](../../PLAN.md), research records listed below

This file is the single place that joins up what wave 1 found. Each finding lives in full in its own record; this file says what it means for the design and plan, what is still unverified, and who decides. It changes no decision by itself.

## Records produced in wave 1

| Task | Record | Result in one line |
|---|---|---|
| M0.1 | code: root workspace, `packages/k2e-contracts`, `packages/k2e-cli` | `uv run k2e --version` works; test written first |
| M0.3c | `docs/runbooks/001-repository-settings.md`, community files | Owner checklist B1 to B11; LICENSE hash-checked |
| M0.10 | `docs/research/20261204-archive-availability/001-findings.md` | ABS keeps dated past releases; RBA and APRA do not keep per-release vintages |
| M0.10b | `docs/research/20261204-third-sdmx-publisher/001-findings.md` | Eurostat recommended, ECB runner-up; OECD terms unreadable |
| M0.11 | `docs/research/20261204-sizing/001-findings.md` and `size.py` | Data is small; landing can be very large under the current capture design |
| pre-M0.12 | `docs/research/20261204-s3-stand-in-image/001-findings.md` | MinIO is no longer maintained; SeaweedFS recommended |
| OT1 input | `docs/research/20261204-abs-rba-licence-and-access-terms/001-findings.md` | ABS CC BY 4.0 for website material; RBA tables appear to be under Financial Data terms |
| M0.0 | ADR 0028 (YAML library) | pending |
| M0.17 | spike S5 (property tests on compiled dbt SQL) | pending |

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
  F3 --> ADRN["New ADR, 0034 or later"]
  F3 --> M012["PLAN M0.12 compose stack"]
  TP["Third publisher (M0.10b)"] --> F4["Eurostat"]
  F4 --> M94["PLAN M9.4"]
  TR["ABS and RBA terms"] --> F5["RBA per-series sources unknown"]
  F5 --> OT1["Owner task OT1"]
  F5 --> M09["PLAN M0.9a real fixtures"]
```

## Findings that need a decision

### W1-1. Landing cost under always-on capture (must be settled before M1)

- Finding (sizing F-1, F-2): every ABS Data API response carries a fresh `meta.prepared` value, so no two fetches are byte-identical. The landing key is the SHA-256 of the exact response bytes (DESIGN section 6.1, landing row), so every fetch stores a new full object.
- Checked by the lead against DESIGN.md: the landing key is the raw-byte hash; the example contract has `fallback_poll: "0 */6 * * *"`; the cheap `k2e probe` exists in the design but is built in M4.3, while capture starts in M1. The gap is real for M1 to M3.
- Size (estimates from documentation, not measured): Labour Force about 230 MB per full fetch (expected case; 2.3 GB high case). At one fetch every 6 hours that is about 1.8 TB over five years; hourly, about 100 TB. With probe-then-fetch the whole landing store is about 14 GB.
- Options:
  1. `k2e land` computes the canonical hash before writing and, when it equals the latest landed payload's canonical hash, writes only the fetch-log manifest (a recorded "seen unchanged") and no new object. Smallest change; keeps exact bytes for every distinct content.
  2. Bring `k2e probe` forward from M4.3 to M1 for ABS, and fetch in full only when the probe says new content is likely.
  3. Slow the per-source fallback poll (for example daily) and accept the remaining growth.
  4. Scope the Labour Force contract to the series the labour market pulse needs, which cuts the payload itself.
- Lead recommendation: 1 and 4 together; 2 stays in M4. Option 1 changes what ADR 0018 says the landing store holds and the cost model in ADR 0017, so it needs an ADR amendment and the owner's decision (AWS cost).
- To verify first: that `meta.prepared` is the only field that varies between fetches (needs two real payloads, so it waits for confirmed ABS terms).

### W1-2. ABS archives of past vintages exist (feeds PLAN open item 2)

- Finding (archive C-001, C-002, C-007): the ABS website keeps dated previous-release pages with downloads under CC BY 4.0; Labour Force lists releases back to December 1993. DESIGN's statement that publishers keep no archive is true of the ABS Data API only.
- A previous-release page shows its release date and time, so an archived vintage can carry a documented `vintage_from` with a precision flag, not only "first seen by the platform".
- Not yet known: whether the old files are complete and parseable; only CPI was confirmed to carry downloads. Old release URLs are not predictable and must be discovered from each dataset's release list.
- Consequence: real revision history for ABS from the first day is possible. This is the platform's main point of difference, so it is worth a small check (a person, or a spike after ABS terms are confirmed) before the owner decides whether archive ingest joins M2 or becomes its own milestone.
- RBA: no dated vintages; history starts at capture. The "Changes to Statistical Tables" page has an RSS feed worth capturing as metadata. APRA back-series are restated whole series: backfill, not archive.

### W1-3. Local S3 stand-in: MinIO is out (needs an ADR before M0.12)

- Finding: MinIO's repository states it is no longer maintained (archived 25 April 2026) and is distributed as source only; no community image is named.
- Recommendation in the record: SeaweedFS (Apache-2.0, maintained, documented versioning, Object Lock, conditional headers and multipart; a worked Iceberg example in DuckDB's documentation; named in Lakekeeper's documentation). Runner-up RustFS.
- Constraint: Lakekeeper warns that remote signing is unsafe on SeaweedFS, so the stack uses vended credentials.
- Unconfirmed: image digests, non-root user, arm64, footprint, per-header conditional write support.
- Consequence: a new ADR (0034 or later) drafted in wave 2, accepted by the owner (OT8), before the compose stack is built in wave 4. Spike S1 should run against the chosen image, since it tests Iceberg writes.

### W1-4. Third SDMX publisher: Eurostat (M9)

- Finding: Eurostat permits reuse of data and metadata with acknowledgement and allows modification if stated; its API is stated open for public use. The ECB conditions free reuse on statistics being unmodified, which may clash with a transform pipeline; its API terms pages could not be read.
- Constraint: use EU-only datasets; third-party and some non-EU data are excluded. Attribution cites the dataset DOI and access date.
- OECD: every terms page returned 403. Licence, automated-access terms and the rate limit are unconfirmed; a person must read them before M9. BIS may block an IP address without notice and states no numeric limit, so capture treats a block as a pause.

### W1-5. ABS and RBA terms for real fixtures (owner task OT1)

- ABS: website material is CC BY 4.0. Whether that covers Data API output is unconfirmed (the API guide has no licence text). No key and no stated rate limit.
- RBA: statistical tables appear to fall under the "Financial Data" terms rather than CC BY (an inference). Reproduction is allowed without implied endorsement, attributed as "Source: Reserve Bank of Australia [year]".
- RBA third-party series are unresolved: the per-series source rows are inside the table files, which agents may not download before terms are confirmed. Warning signs: an F1 Treasury Note series with no stated current source, and pre-2021 history removed from F2 "for commercial reasons".
- Pages a person must read: the ABS "Attributing ABS material" page; RBA copyright sections 4 to 6; the F1 and F2 source rows. The record ends with a checklist per publisher.
- Blocks only M0.9a (real fixture slices). Synthetic fixtures cover every test until then.

## Findings that need no decision

- Data volume is small: about 13.7 million silver rows and under 1 GB after five years (expected case). The 300 ms p95 target is not threatened by volume.
- Daily RBA series reach about 5,100 rows, just over the 5,000-row boundary in the latency SLI; the M2.12 benchmark reports them separately.
- Bronze (about 34 GB) and exports (about 31 GB) outweigh silver, because every vintage exports the whole dataset.
- Daily RBA tables, the ledger and lineage tables produce many small files; `k2e maintain` compaction matters there.
- pnpm 9.15 predates the `minimumReleaseAge` and `strictDepBuilds` settings the plan wanted; the CI task (M0.3.2) pins a newer pnpm or records why not.
- ruff 0.17 formats Markdown; Markdown is excluded from `ruff format` in the root `pyproject.toml`.

## Verification status

- No lead re-check of sources has been done yet for the research records. Before any of W1-1 to W1-5 changes DESIGN.md, PLAN.md or an ADR, the lead re-opens the sources for the claims each rests on (research skill, step 4).
- Several quotes were obtained through a fetch tool that summarises pages; the wording is provisional until re-read.
- Sizing numbers are estimates from publisher documentation. The record lists ten quantities to measure from real payloads once terms are confirmed.
- Agent-reported test and lint results are re-run by the lead when the task branches are merged into the wave branch.
