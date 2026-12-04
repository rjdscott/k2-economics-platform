# 0018: Canonical content hashing, fetch log and ingest ledger

- Status: Accepted
- Date: 2026-12-04

## Context and problem statement

Re-ingesting the same content must be a no-op, and new vintages must be detected reliably. Raw bytes cannot do this: ABS puts the request time (`meta.prepared`) in every response, and HTTP `Last-Modified` is date-only for ABS and RBA. Ingestion must resume after a crash at the stage that failed, and a rebuild needs each fetch's context, not only its bytes. How do we identify payloads, detect vintages and track progress?

## Decision drivers

- Idempotency on content, not bytes (DESIGN.md invariant 1).
- Rebuilds reproduce vintage times, so fetch context is stored with the payload (invariant 5).
- Resume at the failed stage; never redo a terminal one.
- Capture runs without Postgres (0017).

## Considered options

1. Raw byte hash as the vintage test.
2. HTTP validators and publisher release metadata.
3. Canonical content hash of the parsed table, a fetch log in object storage, and an ingest ledger in Postgres.

## Decision outcome

Chosen: option 3.

- Landing key `landing/{source}/{dataset}/{sha256}.{ext}`. The SHA-256 of the raw bytes (`payload_id`) is storage identity only.
- Fetch log: append-only manifest objects next to the blobs, one per fetch, at `landing/{source}/{dataset}/fetches/{yyyy}/{mm}/{fetch_id}.json`, where `{yyyy}/{mm}` is the UTC month of `received_at` so that `k2e land --due` lists only recent prefixes. Fields: `fetch_id`, `run_id`, `dataset_id`, request parameters, `received_at`, allowlisted response headers, `payload_id`, completeness (`full` | `partial`) and declared scope (key filter and period window), the resolved calendar entry, and the structure (DSD) id, version and structure `payload_id`. Structure messages are landed like data.
- Canonical content hash: SHA-256 over a fetch run's parsed bronze rows for its declared scope, sorted by series key and period, values as canonical decimal strings, volatile header fields excluded. The canonical form is versioned with the parser. A run ends as `unchanged` without running dbt when the dataset's latest `published` run has the same scope, parser version, contract version and hash, and no correction has been published for the dataset since (DESIGN.md section 7.3). The comparison base is always the latest published run, never a rejected, unchanged or unpublished one. Every other run goes through change detection (0013), which is exact; if it yields no rows to append, the run also ends as `unchanged`.
- Completeness: only a full payload can imply `withdrawn` for keys missing inside its scope. Incremental datasets also get a periodic full fetch, weekly by default. The incremental watermark is the publisher-side update time minus a declared overlap (default 24 hours), advanced only on publish.
- Ingest ledger, the table `ops.ingest_ledger` in the Postgres database `k2e`, keyed by (`fetch_id`, `parser_version`, `contract_version`), with states `landed`, `parsed`, `audited`, `published`, `unchanged` and `rejected`. Terminal states (`published`, `unchanged`, `rejected`) are skipped; any other state resumes at the failed stage. A fetch stays `audited` until its `ops.publishes` row exists, so a crash between the fast-forward of `main` and the ledger append resumes there: the fast-forward is skipped if already done, and the ledger row is appended once, keyed by `publish_id` (0013). A new parser or contract version is a new key, which is how a rejected fetch is reprocessed after a fix.
- All payloads of one fetch run (`run_id`) form at most one vintage and publish in one commit.

```mermaid
flowchart TB
  BYTES["Response bytes of one fetch"]
  BLOB[("landing/{source}/{dataset}/{sha256}.{ext}<br/>payload_id, storage identity only")]
  MANIFEST[("Fetch-log manifest<br/>fetches/{yyyy}/{mm}/{fetch_id}.json")]
  LEDGER["ops.ingest_ledger row<br/>fetch_id, parser_version, contract_version"]
  BRONZE["Parsed bronze rows of the run"]
  HASH{"Scope, versions and canonical hash equal the<br/>latest published run, with no correction since?"}
  UNCH["unchanged"]
  CHANGE["Change detection, 0013"]
  BYTES --> BLOB
  BYTES --> MANIFEST
  MANIFEST --> LEDGER
  LEDGER --> BRONZE
  BRONZE --> HASH
  HASH -->|"yes"| UNCH
  HASH -->|"no"| CHANGE
```

The ingest-ledger states and their transitions are drawn in DESIGN.md section 7.3.

Option 1 treats every ABS fetch as new. Option 2 has date-only precision and says nothing about content.

## Consequences

Good:
- Polling as often as we like is safe.
- The fetch log makes rebuilds and lineage independent of Postgres.
- Crash recovery is mechanical.

Bad:
- Every fetch is parsed before we know it is unchanged.
- Changing the canonical form changes every hash, so it needs a parser version bump.
- The fetch log is many small objects.
