# 0007: Archetype adapters for ingestion

- Status: Accepted
- Date: 2026-12-04

## Context and problem statement

Onboarding must scale. Many publishers share a shape: SDMX REST APIs (ABS, OECD, BIS, ECB, Eurostat), CSV tables with metadata header rows (RBA), wide workbooks (APRA). How should ingestion code be organised so that a new dataset is configuration, not code?

## Decision drivers

- A new dataset on a known archetype is YAML only, in under an hour.
- Parsing is pure and covered by golden fixtures of real publisher payloads.
- Our landing, fetch log and vintage semantics (0017, 0018) must be kept, not replaced by a tool's state model.
- The scale-out claim is tested early, not first at the end.

## Considered options

1. One adapter per source.
2. dlt (dlthub) sources and pipelines.
3. Singer taps (Meltano ecosystem).
4. Own archetype adapters behind one port, configured by contracts.

## Decision outcome

Chosen: option 4.

- One `SourceAdapter` port, one implementation per archetype, in `k2e-adapters`. Fetching is IO; parsing is a pure function from payload bytes to an Arrow table.
- v1 archetypes: `sdmx` (ABS, then OECD, BIS and a third SDMX publisher, ECB or Eurostat; the IMF is out of v1 scope, owner decision O23) and `rba_table` (RBA statistical tables: CSV with metadata rows Title, Description, Frequency, Type, Units, Source, Publication date, Series ID). `apra_xlsx` ships in v1.1 with the products that need it. `ckan` and `rest_json` come later.
- Source quirks live in `Source` and `Dataset` contracts. The `sdmx` adapter assumes no SDMX version beyond what fixtures show: the live ABS response is SDMX-JSON 2.0 from a .Stat v8 backend.
- A new archetype is one adapter plus golden fixtures. `k2e new dataset` scaffolds the contract, fixture recording and tests.
- Golden fixtures for OECD, BIS and the third SDMX publisher are committed in M0 as synthetic fixtures (the publisher's published structure, made-up values, `synthetic: true` in the sidecar) unless a publisher's licence is confirmed to permit redistribution (the fixture rule in 0027, as changed by owner decision O24). They are parse-tested with the first `sdmx` parser work (M2), and their parse tests run from then on, so the M9 scale-out proof is not tested for the first time at the end. Every adapter also has at least one test against real payloads from the S3 landing bucket, run by `make test-private` with the owner's credentials and never in CI on pull requests.

```mermaid
flowchart LR
  CONTRACTS["Source and Dataset contracts<br/>per-source quirks"]
  PORT["SourceAdapter port<br/>discover, probe, fetch, parse, release_info"]
  SDMX["sdmx<br/>ABS, OECD, BIS, ECB or Eurostat"]
  RBA["rba_table<br/>RBA statistical tables"]
  APRA["apra_xlsx<br/>v1.1"]
  SHELL["k2e-cli shell<br/>writes landing and the fetch log"]
  ARROW["Arrow table in source codes<br/>pure parse"]
  CONTRACTS --> PORT
  PORT --> SDMX
  PORT --> RBA
  PORT --> APRA
  SDMX -->|"fetch records"| SHELL
  RBA -->|"fetch records"| SHELL
  APRA -->|"fetch records"| SHELL
  SDMX --> ARROW
  RBA --> ARROW
  APRA --> ARROW
```

dlt and Singer bring their own incremental state, schema inference and destination models. We would still own landing, the fetch log, canonical hashing and vintage detection, and still write the SDMX and RBA table sources, so they add a dependency without removing work. Option 1 does not scale.

## Consequences

Good:
- Onboarding time is a measurable platform metric.
- The `sdmx` adapter meets four publishers' payloads early, while it is cheap to change.

Bad:
- We maintain SDMX parsing ourselves, including format differences between publishers.
- Synthetic international fixtures can drift from the real format; the real-payload tests in `make test-private` catch that, but only when the owner runs them.
