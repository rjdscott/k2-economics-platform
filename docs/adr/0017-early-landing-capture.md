# 0017: Early always-on landing capture

- Status: Amended by 0027
- Date: 2026-12-04

## Context and problem statement

Publishers keep no vintage history. The ABS Data API exposes no past vintages, and RBA revisions overwrite the published file. A release not captured while it is current is lost for good. The full platform reaches AWS only in M10 (0012). How do we start capturing now, cheaply and safely?

## Decision drivers

- Real revision history from the earliest possible date, for the product story and the signature use cases.
- Raw payloads are evidence: immutable and protected from accidental deletion.
- Few moving parts: no database, no orchestrator.
- Cost of cents a month, approved in advance.

## Considered options

Runner:
1. Scheduled GitHub Action with an OIDC role.
2. AWS Lambda with EventBridge Scheduler.
3. A small always-on EC2 host.
4. Cron on a developer machine.

## Decision outcome

Chosen: option 1. Right after foundations (M1), a scheduled GitHub Action runs `k2e land --due` against a dedicated S3 bucket.

- `k2e land <dataset>` fetches, writes the payload to `landing/{source}/{dataset}/{sha256}.{ext}` and writes the fetch-log manifest (0018). It needs S3 only, not Postgres. It writes with a conditional put (`If-None-Match`), so an existing object is never rewritten.
- The bucket is versioned and uses Object Lock in governance mode with a default retention of 10 years. No runtime role holds delete or governance-bypass permissions. Compliance mode is rejected because it would block removal even if a licence problem required it.
- The bucket has its own Terraform root and state, with `prevent_destroy`. This ADR is the cost model for it; the cost-model ADR in 0012 covers everything else.
- The workflow `.github/workflows/capture.yml` runs hourly. Each run calls `k2e land --due`, which lands every dataset whose fallback poll has fired since its latest fetch, or whose calendar entry was scheduled within the last 3 hours (DESIGN.md section 7.4). It lists only the current and previous month's fetch-log prefixes (`fetches/{yyyy}/{mm}/`, 0018), so its cost does not grow with history. The OIDC role may only write under `landing/`. A watchdog workflow, which opens a GitHub issue labelled `capture-gap` on failure, and a CloudWatch alarm on the bucket detect a stopped capture (DESIGN.md sections 7.4 and 14). From M5, `nightly_ops` repeats the check and records `capture_gap` incidents.
- Local runs use captured payloads by syncing the bucket into MinIO with read-only credentials. Captured payloads are parsed and published once the pipeline exists (M2 onward), in fetch order.
- A restore drill (read back a payload version and verify its SHA-256 against its manifest) is part of M1's done-criteria.

```mermaid
flowchart LR
  CRON["capture.yml<br/>hourly"]
  PUBS["Publishers"]
  LAND["k2e land --due<br/>S3 only, no Postgres"]
  BUCKET[("Landing bucket<br/>versioned, Object Lock governance, 10 years")]
  WD["Watchdog workflow<br/>capture-gap issue"]
  CW["CloudWatch alarm"]
  LOCAL["Local MinIO"]
  CRON -->|"OIDC role, write under landing/ only"| LAND
  PUBS --> LAND
  LAND -->|"conditional put, fetch-log manifest"| BUCKET
  WD -->|"checks freshness"| BUCKET
  BUCKET -.-> CW
  BUCKET -->|"sync with read-only credentials"| LOCAL
```

Cost: a sample ABS CPI response is about 1 MB. Assuming 10 datasets at 5 fetches a day and 1 MB each, storage grows by about 1.5 GB a month. At about US$0.025 per GB-month that is roughly 4 cents in month 1, rising linearly to about 45 cents by month 12, because nothing is deleted. Request charges are under 2 cents a month. Hourly runs are about 730 short runs a month, most of which land nothing; the repository is public (0027), where standard GitHub-hosted runners are free, and M1 confirms this (`docs/PLAN.md` open item 1).

Lambda needs its own packaging and deploy path for one job. An always-on host costs dollars a month and needs patching. Developer-machine cron misses releases whenever the machine sleeps.

## Consequences

Good:
- Revision history starts at M1, not M10.
- Capture survives platform rebuilds, redesigns and teardown.

Bad:
- GitHub's scheduler is best-effort and can start late. Capture tolerates delay, but a late fetch gives a later `vintage_from`.
- Until calendars exist (M4), captured vintages have `vintage_from_precision = observed`, up to one fallback poll interval after the true release.
- ABS raw bytes never repeat (`meta.prepared` changes on every request), so every ABS fetch stores a new object; storage grows with fetch frequency, not with change.
- AWS spend and a second operating mode start before the hosting decision.
