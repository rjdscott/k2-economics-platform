# 0024: Telemetry on OpenTelemetry semantic conventions

- Status: Accepted
- Date: 2026-12-04
- Amends: 0009

## Context and problem statement

0009 pushes metrics, traces and logs over OTLP and limits metric labels to `dataset_id`, `source`, `stage` and `severity`. DESIGN.md section 11.1 hand-wrote `k2e_http_request_duration_seconds{stage}` and `k2e_http_requests_total{stage,severity}`, while OpenTelemetry already defines a stable `http.server.request.duration` metric with a low-cardinality `http.route`. The Python OpenTelemetry logs SDK is still Development status, Airflow emits metrics through OpenTelemetry natively, and custom OpenLineage facets need a project prefix and an immutable `_schemaURL` (`research/20261204-platform-engineering-best-practices#G-27`). Which conventions govern telemetry names, attributes and transports?

## Decision drivers

- Stable, vendor-neutral conventions, so standard dashboards and backends work without mapping.
- Bounded metric cardinality (0009).
- No dependency on Development-status SDK components.
- One collection path per signal.
- Lineage consumers can resolve and validate our custom facets.

## Considered options

1. Own conventions throughout: hand-written `k2e_http_*` metrics within the label allowlist, logs exported over OTLP from the Python logs SDK, no naming rule for facets.
2. OpenTelemetry semantic conventions where they are stable, `k2e_*` names elsewhere, logs as JSON on stdout read by the Collector.
3. Option 2, but with logs exported over OTLP from Python now.

## Decision outcome

Chosen: option 2, because it uses stable conventions and avoids the Development-status logs SDK.

- HTTP server metrics come from the FastAPI OpenTelemetry instrumentation as the stable `http.server.request.duration` histogram, with the low-cardinality attributes `http.route` (the route template), `http.request.method` and `http.response.status_code`. These instrumentation attributes are a named exception to the metric label allowlist; the allowlist (`dataset_id`, `source`, `stage`, `severity`) still applies to every `k2e_*` metric, and its test names the exception.
- The hand-written `k2e_http_request_duration_seconds` and `k2e_http_requests_total` are dropped. Request counts come from the histogram's count, errors from `http.response.status_code`.
- The FastAPI instrumentation package is added by this ADR (CLAUDE.md rule 9).
- Logs stay structlog JSON on stdout with bound context, including `trace_id`. The OTel Collector reads them with its filelog receiver. Python does not export logs over OTLP while the Python logs SDK is Development status; a later ADR may revisit this once it is Stable.
- Airflow metrics use Airflow's own OpenTelemetry exporter, sending to the same Collector. Their names and attributes are Airflow's; the allowlist covers `k2e_*` metrics only.
- Custom OpenLineage facets are named `k2e_*` (for example the licence facet generated per DESIGN.md section 5.6) and carry an immutable `_schemaURL` pinned to a git tag of this repository, never a branch.
- The core Collector distribution (checked at v0.166.0) includes the host metrics receiver used in M10 (`research/20261204-platform-engineering-best-practices#G-21`), so no contrib build is needed.

Option 1 duplicates what the instrumentation provides under names no standard dashboard knows, and depends on the Development-status logs SDK. Option 3 takes the same SDK risk for no gain over stdout, which container runtimes and CI runners already capture.

## Consequences

Good:
- Standard HTTP dashboards and queries work as published.
- Less hand-written instrumentation to test and maintain.
- Logs still exist in the container runtime when the Collector is down.
- Facet schemas resolve from the public repository (0027) and never change meaning.

Bad:
- Two naming schemes: semantic-convention `http.*` metrics beside `k2e_*` metrics, and the allowlist test needs an exception list.
- The Collector needs read access to container log files and a parsing configuration that we own.
- Logs from GitHub Actions jobs, such as capture (0017), stay in the workflow run log and do not reach the log backend.
- Airflow metric names can change between Airflow releases.
