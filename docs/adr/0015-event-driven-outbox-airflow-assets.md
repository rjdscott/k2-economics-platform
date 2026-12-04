# 0015: Event-driven pipeline with a Postgres outbox and Airflow assets

- Status: Accepted
- Date: 2026-12-04

## Context and problem statement

After a payload lands or a vintage publishes, other work follows: parse and publish, product recompute, exports, catalog rebuild and Airflow scheduling. Recording the publish in one store and the event in another is a dual write that can diverge on a crash. Everything must also run without Airflow. How are events produced and consumed?

## Decision drivers

- No dual write: one atomic act, everything else derived from it.
- At-least-once delivery to idempotent consumers.
- Runs without Airflow.
- No new infrastructure component.
- Event volume is small: tens a day.

## Considered options

1. A message broker (Kafka, RabbitMQ, NATS or SQS).
2. Airflow assets only.
3. A Postgres outbox derived from the publish ledger, with Airflow assets fed from it.

## Decision outcome

Chosen: option 3.

- The append of a row to the ledger `ops.publishes` is the atomic publish act (0013). `k2e events sync` derives outbox events idempotently from ledger rows, and `PayloadLanded` events from new fetch-log manifests (0018), because `k2e land` runs without Postgres (0017). It runs inline after each publish and as a periodic sweep, so a crash between the ledger append and the sync is repaired by the next sweep.
- Event types: `PayloadLanded` (keyed by `fetch_id`), `VintagePublished` and `CorrectionPublished` (keyed by `publish_id`, chosen by the ledger row's `kind`). The envelope is shaped like CloudEvents: `id`, `type`, `source`, `subject` (dataset or product id), `time`, `data`. Events are stored in Postgres `ops.outbox` (DESIGN.md section 6.1), whose `idempotency_key` (`{type}:{publish_id}` or `{type}:{fetch_id}`) is unique, so re-deriving an event is a no-op.
- Consumers: `airflow-assets`, which records asset events through the Airflow REST API so that ingest and product DAGs run; `exports` (0011); `catalog` (0010); and one `product:{name}` per product (the product id without its `product.` prefix, for example `product:real_rates`), which runs that product's point-in-time recompute. Each consumer records its progress in `ops.outbox_deliveries` and is idempotent on the event id.
- `k2e downstream run` consumes pending outbox events without Airflow, using the same consumer code, so product recomputes, exports and the catalog build all run without Airflow.
- Ordering: one writer per dataset and per product (lease, `max_active_runs=1`); vintages of a dataset apply strictly in order.

```mermaid
flowchart LR
  LEDGER[("ops.publishes<br/>the atomic publish act")]
  FETCH[("Fetch-log manifests")]
  SYNC["k2e events sync<br/>inline and periodic sweep"]
  OUTBOX[("ops.outbox<br/>unique idempotency_key")]
  AA["airflow-assets"]
  EXP["exports"]
  CAT["catalog"]
  PROD["product:{name}"]
  DELIV[("ops.outbox_deliveries")]
  LEDGER -->|"VintagePublished, CorrectionPublished"| SYNC
  FETCH -->|"PayloadLanded"| SYNC
  SYNC --> OUTBOX
  OUTBOX --> AA
  OUTBOX --> EXP
  OUTBOX --> CAT
  OUTBOX --> PROD
  AA --> DELIV
  EXP --> DELIV
  CAT --> DELIV
  PROD --> DELIV
```

A broker adds a service to run, secure and back up for tens of events a day, and publishing would still be a dual write to the table and the broker. Airflow assets alone make Airflow the record of what was published, while its metadata is disposable (0019), and leave no path without Airflow.

## Consequences

Good:
- No dual write. The outbox can be re-derived at any time from `ops.publishes` and the fetch log.
- One consumer implementation serves Airflow and the CLI.

Bad:
- Delivery is at least once, so every consumer must be idempotent and tested for it.
- Downstream latency includes the sync and sensor intervals.
- Postgres is on the critical path for downstream work, though not for publishing.
