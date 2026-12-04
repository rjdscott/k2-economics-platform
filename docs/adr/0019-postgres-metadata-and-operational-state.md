# 0019: PostgreSQL for metadata and operational state

- Status: Accepted
- Date: 2026-12-04

## Context and problem statement

Several components need transactional state: Airflow's metadata, Lakekeeper's catalog pointers, and the platform registry (ingest ledger, outbox and its deliveries, check results, incidents, leases). Some state can be rebuilt from landing and some cannot. Where does each item live, and how is it protected?

## Decision drivers

- Transactions, unique constraints and advisory locks for idempotency and leases.
- One database server to run locally inside the 4 GB budget.
- Every item has a known store, rebuild story, backup and RPO.
- Lakekeeper needs Postgres 15 or later.

## Considered options

1. SQLite per component.
2. Operational state in Iceberg tables.
3. One Postgres instance per component.
4. One PostgreSQL 16 server with one database per component.

## Decision outcome

Chosen: option 4. Databases: `k2e` (platform registry), `lakekeeper`, `airflow`, and `marquez` only when the optional `up-obs` sink runs.

- Leases are session-level advisory locks: one per dataset (`dataset:{id}`) or product (`product:{id}`), taken by CLI commands and Airflow tasks alike, including `k2e maintain`, plus the global `ledger` lease held for each append to `ops.publishes`. `ops.leases` shows the holder; the lock is the authority. A crashed holder releases its lock with its session. No transaction-mode connection pooler sits in front of the server, because it would break session locks.
- `ops.publishes` stays in Iceberg (0013): its rows are the publish acts and the system time of every published row, so it must outlive Postgres.
- Nightly `pg_dump` (the `nightly_ops` DAG, from M10) of `k2e` and `lakekeeper` to S3 `backups/postgres/{database}/{date}.dump` in a versioned bucket.

```mermaid
flowchart LR
  subgraph SERVER["One PostgreSQL 16 server"]
    K2E[("k2e<br/>ingest ledger, outbox, deliveries,<br/>check results, incidents, leases")]
    LKDB[("lakekeeper<br/>catalog pointers")]
    AFDB[("airflow<br/>disposable")]
    MQ[("marquez<br/>up-obs only")]
  end
  LEDGER[("ops.publishes<br/>stays in Iceberg")]
  BACKUP[("S3 backups/postgres/{database}/{date}.dump")]
  K2E -->|"nightly pg_dump, from M10"| BACKUP
  LKDB -->|"nightly pg_dump, from M10"| BACKUP
```

This table matches DESIGN.md section 11.5, which is authoritative:

| Item | Store | Rebuildable | Backup | RPO |
|---|---|---|---|---|
| Landing payloads and fetch-log manifests | S3 landing bucket, versioned, Object Lock | No | Object Lock and versioning (0017); own Terraform state with `prevent_destroy` | 0 for acknowledged writes |
| Iceberg data and metadata (bronze, silver, gold) | S3 tables bucket, versioned | Current slice yes, from landing plus fetch log (0013); system history no | S3 versioning, noncurrent versions kept 30 days | 0 for committed snapshots |
| `ops.publishes` | Iceberg, same bucket | No: `published_at` exists only here | As Iceberg data | 0 for committed snapshots |
| Lakekeeper catalog pointers | Postgres `lakekeeper` | Yes, re-registered from metadata files | Nightly `pg_dump` | 24 hours, 0 after re-registration |
| Platform registry: `ops.ingest_ledger`, `ops.outbox`, `ops.outbox_deliveries`, `ops.check_results`, `ops.incidents`, `ops.leases` | Postgres `k2e` | Partly: outbox events from the ledger and fetch log (0015); ingest states by idempotent re-runs; check results and incidents no | Nightly `pg_dump` | 24 hours |
| Airflow metadata | Postgres `airflow` | Disposable | None | Not applicable |

A restore drill is a done-criterion of M10 (0012).

SQLite cannot be shared safely by Airflow, Lakekeeper and concurrent `k2e` processes. Iceberg has no unique constraints or locks, and every small update would be a commit. One server per component costs memory the core stack does not have.

## Consequences

Good:
- One server to run, monitor and back up.
- Losing Postgres loses at most a day of check results and incidents; everything else is rebuilt or re-registered.

Bad:
- Postgres is a shared failure point for Airflow, the catalog and the registry.
- After a restore, ledger rows inside the RPO window reference a `check_run_id` with no row. The nightly correctness job (0008) counts them, and their checks are re-run against their `audit_snapshot_id`.
- `ops` names both an Iceberg namespace (`ops.publishes`) and a Postgres schema; docs always say which store they mean.
