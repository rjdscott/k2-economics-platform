# 0004: Iceberg on S3 with a REST catalog, DuckDB for queries

- Status: Proposed
- Accepted when: spikes S1 and S2 pass (exit criteria below and in 0008)
- Date: 2026-12-04

## Context and problem statement

We need open table storage with atomic commits, snapshot metadata we can annotate, branches for write-audit-publish and schema evolution, running the same on a laptop and on AWS at low cost. The API and dbt need fast SQL reads. Which table format, catalog, writer and query engine?

## Decision drivers

- Same catalog API locally and on AWS.
- One writer implementation, so commit behaviour and delete formats stay predictable.
- Branch writes and fast-forward for write-audit-publish (0008).
- Small local footprint.
- Known limits written down before we depend on them.

## Considered options

- Table format: Apache Iceberg; Delta Lake; DuckLake.
- REST catalog: Lakekeeper; Apache Polaris; Project Nessie; AWS Glue or S3 Tables Iceberg REST endpoints. Also considered: PyIceberg's SQL catalog (not REST).
- Writer: PyIceberg only; PyIceberg and DuckDB both writing.

## Decision outcome

Chosen: Iceberg format v2, Lakekeeper, PyIceberg as the only writer, DuckDB with the iceberg extension for reads.

- Raw payloads in S3 (MinIO locally), content-addressed (0018). Tables in Iceberg format v2.
- Only PyIceberg (0.12.x) writes Iceberg tables, through `k2e-storage`. DuckDB and dbt-duckdb only read. Mixed writers could produce delete files the other cannot read (PyIceberg cannot read equality deletes), and the append-only model (0013) needs no row-level deletes.
- Lakekeeper (0.15.x, Apache-2.0) is the catalog locally and on AWS. It is pre-1.0 and needs Postgres 15 or later (0019).
- DuckDB attaches to the REST catalog. The iceberg extension is pinned and pre-installed at image build, with auto-install off.

```mermaid
flowchart LR
  PYI["PyIceberg in k2e-storage<br/>the only writer"]
  LK["Lakekeeper<br/>Iceberg REST catalog"]
  PG[("Postgres<br/>lakekeeper database")]
  S3[("S3, MinIO locally<br/>Iceberg format v2 files")]
  DUCK["DuckDB with the iceberg extension<br/>reads only"]
  DBT["dbt-duckdb<br/>reads only"]
  API["API"]
  PYI -->|"commits"| LK
  PYI -->|"writes data and metadata files"| S3
  LK --- PG
  DUCK -->|"attaches the REST catalog"| LK
  DUCK -->|"reads files"| S3
  DBT --> DUCK
  API --> DUCK
```

Delta Lake is mature but has no table branches for write-audit-publish. DuckLake is newer and read by fewer engines. Polaris and Nessie are JVM services with more memory and operational weight than Lakekeeper's single binary; Nessie's cross-table branching is more than we need. Glue or S3 Tables would make local and AWS differ. A SQL catalog would make DuckDB read metadata files by path, without catalog discovery.

Known limits (checked 4 December 2026; re-checked in the spikes):
- PyIceberg 0.12.0 supports partition spec and sort order on create, `append`, `overwrite(filter)`, `delete(filter)`, `upsert`, branch writes and `fast_forward_branch`, with configurable commit retry. It has no cherry-pick and cannot read equality deletes.
- The DuckDB 2.0.x iceberg extension reads and writes through a REST catalog and time-travels by snapshot id or timestamp. It is labelled experimental; reading a named branch is unconfirmed; concurrency behaviour is undocumented.
- Lakekeeper branch and ref operations through its REST API are unconfirmed.
- dbt-duckdb 1.11 cannot materialise to Iceberg through a REST catalog (0016).

Spike S1 exit criteria: a partitioned, sorted PyIceberg append; DuckDB reads it through Lakekeeper on MinIO; custom snapshot summary properties round-trip. Spike S2 is defined in 0008; if branch support fails, its fallback applies.

## Consequences

Good:
- Same API and storage layout locally and on AWS.
- One write path to test, observe and secure.

Bad:
- A pre-1.0 catalog and an experimental reader: upgrades are deliberate and pinned, and re-registering tables from metadata files is the recovery path (0019).
- DuckDB extension upgrades need an image rebuild.
- No component may use DuckDB to write, even where it would be convenient.
