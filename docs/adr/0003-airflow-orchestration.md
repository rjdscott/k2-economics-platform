# 0003: Apache Airflow 3 for orchestration, kept thin

- Status: Proposed
- Accepted when: spike S4 passes (exit criterion below)
- Date: 2026-12-04

## Context and problem statement

Ingestion follows publisher release calendars, with a fallback poll for unannounced releases. Products recompute when an input publishes; exports and the catalog rebuild after each publish. All of this must also run without an orchestrator, and the local core stack must fit a laptop. Which orchestrator, and how thin?

## Decision drivers

- Demonstrating Airflow at depth is a project goal: DESIGN.md section 1.1, goal 9 ("Demonstrate industry-standard platform tooling at depth: Airflow, Iceberg, dbt, OpenTelemetry, OpenLineage and Terraform"). On technical merit alone a lighter scheduler would do.
- No business logic in the orchestrator; every step runs from the `k2e` CLI.
- Downstream work is event-driven without a message broker (0015).
- One writer per dataset and per product.
- Local peak memory of the core and `airflow` compose profiles together under 4 GB.

## Considered options

1. Airflow 3 with deferrable sensors and triggers.
2. Airflow 3 with probe-based sensors in reschedule mode.
3. Dagster: asset-native, lighter locally, good lineage fit.
4. Prefect: lightest, less common in target environments.
5. Cron plus the `k2e` CLI only.

## Decision outcome

Chosen: option 2, Airflow 3.x, kept thin.

- A DAG factory generates DAGs from compiled contract specs. DAG files hold no business logic; every task calls a `k2e` command.
- Release detection: `k2e probe <dataset>` asks the publisher whether a new vintage is available and signals the answer with its exit code. A standard Airflow sensor in reschedule mode runs it from the calendar due time (`Calendar` contracts, 0006). No deferrable triggers in v1, so no triggerer is deployed. The fallback poll stays.
- Downstream DAGs are scheduled on Airflow assets. The asset updater, an outbox consumer, records asset events from `ops.outbox` (0015). Airflow never decides what was published.
- Concurrency: `max_active_runs=1` per DAG, and every write holds the per-dataset or per-product Postgres advisory-lock lease, which the CLI obeys too (0019). Vintages apply strictly in order.
- The OpenLineage provider is enabled.
- Airflow runs in its own image built from Airflow constraints (0002). Its metadata database is disposable (0019).
- Components: api-server, scheduler, dag-processor and LocalExecutor; no triggerer. Airflow joins the compose stack in M5 as its own profile `airflow`. The core profile has no Airflow: `make e2e` runs on the core profile, and `make e2e-airflow` adds the `airflow` profile.

```mermaid
flowchart LR
  SPECS["Compiled DAG specs"]
  FACTORY["DAG factory"]
  REL["release__{dataset_id}<br/>sensor in reschedule mode runs k2e probe"]
  POLL["poll__{dataset_id}<br/>fallback cron or landing asset"]
  INGEST["k2e ingest"]
  OUTBOX[("ops.outbox")]
  ASSETS["Airflow assets<br/>recorded by the asset updater"]
  DOWN["Downstream DAGs<br/>k2e downstream run"]
  SPECS --> FACTORY
  FACTORY --> REL
  FACTORY --> POLL
  FACTORY --> DOWN
  REL -->|"exit 0"| INGEST
  POLL --> INGEST
  INGEST -->|"publish, events sync"| OUTBOX
  OUTBOX --> ASSETS
  ASSETS -->|"schedule"| DOWN
```

Option 1 adds a triggerer and async trigger code to save worker slots we do not need at this scale. Option 3 fits the problem well and is the closest alternative; it loses only on goal 9 (DESIGN.md section 1.1). Option 4 offers less to demonstrate. Option 5 lacks retries, run history and asset scheduling.

Spike S4 exit criterion: peak `docker stats` memory of the core stack plus Airflow (the components above), while a DAG runs the S1 append and read, stays under 4 GB. S4 evidence in M0 is enough to accept this ADR. M5 re-measures during `make e2e-airflow` as a done-criterion, and a failure there reopens this ADR. If either measurement fails, this ADR returns to review with the measured figure; the options then are a smaller Airflow deployment, a revised memory target, or option 3.

## Consequences

Good:
- The orchestrator is replaceable: the `k2e` CLI and `k2e downstream run` cover everything without it.
- Reschedule-mode sensors hold no worker slot while waiting.

Bad:
- Airflow is the heaviest part of the local stack; its docs recommend 4 GB or more.
- Release detection latency includes the sensor poke interval, which counts against the 60-minute freshness SLI (0009).
- Airflow and CLI runs must stay equivalent, which holds only while DAG tasks do nothing but call `k2e` commands.
