# 0011: Serving through REST, MCP and bulk downloads

- Status: Amended by 0020 and 0023
- Date: 2026-12-04

## Context and problem statement

Analysts, developers and AI agents need latest, as-of and as-served data with provenance. Serving must respect the temporal model (0013), the licence gate (0006) and a latency target, at low cost. Which interfaces, and with what rules?

## Decision drivers

- One serving path to secure and observe.
- As-of answers state their time semantics and their limits.
- Caches stay correct when corrections are published.
- Latency is measured, not assumed.
- A small v1 surface.

## Considered options

1. REST only.
2. REST plus a hosted MCP server, API keys and side-by-side contract versions.
3. REST, MCP on top of REST, and bulk exports; no keys and one contract version in v1.
4. Option 3 plus a Python SDK and a SQL endpoint in v1.

## Decision outcome

Chosen: option 3.

- FastAPI REST `/v1`, OpenAPI 3.1 committed and diffed in CI (oasdiff), RFC 9457 problem details, provenance and a citation in every response.
- Time parameters `as_of` (vintage) and `as_of_system`. A date-only `as_of` means the end of that day in Australia/Sydney; the resolved instant is echoed in provenance. An `as_of` before a series' `history_starts_at` (0013) returns an explicit problem response, not an empty result. First-release and compare answers return `unknown` when the earliest vintage has origin `backfill`.
- Caching: the ETag is a hash of the query and the latest `publish_id` of the dataset or product queried. Retrieval time goes in a response header, not the body, so equal answers are byte-identical.
- Exports at `exports/{dataset}/{vintage_id}/{publish_id}/`: Parquet and CSV with a Data Package v2 `datapackage.json` (resources with path, SHA-256, row count, schema and licences; vintage id, `publish_id`, contract version, attribution and resolved T and S as custom properties; `research/20261204-platform-engineering-best-practices#G-31`). XLSX only for the latest vintage and at 1,000,000 rows or fewer. The outbox consumer `exports` writes them (0015).
- No API keys in v1; rate limits per client IP, taken behind CloudFront from `CloudFront-Viewer-Address` with the port stripped (`research/20261204-platform-engineering-best-practices#G-05`). No side-by-side contract versions: a breaking change ships with a deprecation notice and an old-to-new key mapping (0006).
- API search is a filter over series metadata. Pagefind serves the catalog (0010).
- Latency SLI: server-side p95 under 300 ms, warm, single series of 5,000 rows or fewer, rolling 28 days. A scripted benchmark is part of the first vertical slice's done-criteria. If it misses, a read model is added (per-dataset Parquet sorted by `series_key`, written on publish; Iceberg stays the system of record) and recorded in a new ADR.
- MCP: a local stdio package over this API, decided in 0020.
- Python SDK and SQL endpoint deferred to v2; the OpenAPI spec allows generating an SDK later.

```mermaid
flowchart LR
  VIEWS["Views over Iceberg<br/>only rows with a ledger row"]
  API["FastAPI /v1<br/>provenance and citation in every response"]
  EXP["exports consumer<br/>Parquet, CSV, XLSX, datapackage.json"]
  MCP["Local stdio MCP package, 0020"]
  CAT["Catalog, 0010"]
  USERS["Users and agents"]
  VIEWS --> API
  VIEWS --> EXP
  MCP -->|"HTTPS"| API
  CAT -->|"React islands"| API
  API --> USERS
  EXP --> USERS
  CAT --> USERS
```

Option 1 leaves agents without a first-class interface. Option 2 adds hosting, key management and dual-version code paths before there are users who need them. Option 4 widens the surface before the core is proven.

## Consequences

Good:
- Agents and exports cannot bypass governance by reading tables directly.
- Corrections invalidate caches automatically through the ETag.

Bad:
- Derived intervals make as-of reads window-function heavy; meeting the latency SLI may need the read model.
- Without keys, abuse control is per IP only.
- Consumers of a breaking contract change must migrate at once, except that old series keys keep redirecting for the deprecation window (0023).
