# 0009: OpenTelemetry and OpenLineage for observability and lineage

- Status: Amended by 0024
- Date: 2026-12-04

## Context and problem statement

Operators need pipeline, data and serving health. Users need lineage from a product series back to raw payloads. Steps run in Airflow, from the CLI, and as short-lived scheduled jobs (0017). How do we emit and serve these signals without making the catalog depend on an extra service?

## Decision drivers

- Signals exist from the first pipeline step, not retrofitted.
- Vendor-neutral, the same locally and on AWS.
- Bounded metric cardinality.
- Short-lived processes still deliver their metrics.
- User-facing lineage does not depend on a stalled project.

## Considered options

1. Prometheus scrape for metrics, Marquez as the lineage store behind the catalog.
2. A vendor APM agent.
3. OpenTelemetry with OTLP push, OpenLineage events to any sink, user-facing lineage served from platform tables.

## Decision outcome

Chosen: option 3.

- Baseline in M0, before any backend: structlog JSON logs with bound context (`run_id`, `dataset_id`, `vintage_id`, `trace_id`), the OpenTelemetry SDK, the OpenLineage client with file transport, and a test helper, `assert_emits_signals`, that asserts a step emits all four signals. Tests for new pipeline steps use the helper.
- Labels on `k2e_*` metrics are limited to `dataset_id`, `source`, `stage` and `severity`; HTTP server metrics come from OpenTelemetry instrumentation with semantic-convention attributes, a named exception (0024). `run_id` and `vintage_id` go on logs, traces and lineage only.
- Metrics and traces are pushed over OTLP to a collector. Logs are JSON on stdout, read by the collector's filelog receiver (0024). Backends, dashboards and alert rules (Prometheus and Grafana locally, as code in `ops/`) arrive in M7. The AWS backend is chosen in the cost-model ADR (0012).
- OpenLineage events come from Airflow (provider), dbt and `k2e` emitters. Marquez is an optional sink in the `up-obs` profile.
- `/v1/lineage` is served from `gold.product_series_lineage`, the `payload_id` on every row and the fetch log (0018). The catalog's lineage view uses that endpoint.
- SLIs are computed from platform data: freshness (announced releases published within 60 minutes of calendar time, divided by all announced releases, rolling 90 days, measured once the platform is always on; unannounced releases tracked separately; products within 90 minutes of the triggering input's calendar time), correctness (0008) and API latency (0011).

```mermaid
flowchart LR
  STEP["Pipeline step<br/>a k2e command"]
  LOGS["structlog JSON on stdout<br/>run_id, dataset_id, vintage_id, trace_id"]
  OTLP["OTLP metrics and traces"]
  OL["OpenLineage event"]
  COL["OTel collector"]
  BACK["Prometheus and Grafana<br/>from M7"]
  FILE["File transport<br/>Marquez optional"]
  TEST["assert_emits_signals<br/>log, span, metric, lineage event"]
  STEP --> LOGS
  STEP --> OTLP
  STEP --> OL
  LOGS -->|"filelog receiver"| COL
  OTLP --> COL
  COL --> BACK
  OL --> FILE
  TEST -.->|"asserts all four"| STEP
```

Scraping misses short-lived CLI and GitHub Actions processes. Marquez's last release was 0.50.0 in October 2024; building the catalog on it would tie a core feature to a stalled project. A vendor agent ties us to one backend and costs money.

## Consequences

Good:
- Every step is observable from day one, and tests prove it.
- Lineage works with the core stack alone.
- Bounded cardinality keeps metric backends cheap.

Bad:
- With no collector running, exporters are disabled by settings, so local runs have no metrics until `make up-obs`.
- We own series-level lineage storage and its API.
- Per-vintage detail lives in logs and traces, not in metrics.
