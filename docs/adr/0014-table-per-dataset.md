# 0014: One table per dataset and per product, unified by views

- Status: Accepted
- Date: 2026-12-04

## Context and problem statement

Silver and gold could each be one large table partitioned by dataset, or one table per dataset and per product. In Iceberg, branches, snapshots, commits and schema are per table, and our publish unit is one dataset or product vintage. Which physical layout?

## Decision drivers

- One publish touches one table, so write-audit-publish, the snapshot summary and the ledger line up one to one (0008, 0013).
- One writer per dataset and per product, enforced by a lease.
- Failures, maintenance, schema changes and rebuilds stay isolated to one dataset.
- Cross-dataset queries stay simple.

## Considered options

1. One silver table and one gold table, partitioned by dataset or product.
2. One table per dataset and per product, unified by views.
3. One table per series.

## Decision outcome

Chosen: option 2.

- Silver: `silver.obs_{source}_{dataset}` per dataset, for example `silver.obs_rba_f1` for `rba.f1`. Gold: `gold.{product}` per product. Bronze is also one table per dataset, `bronze.{source}_{dataset}`.
- Views `silver.observations` and `gold.product_observations` union the per-table rows. The contract compiler generates them as DuckDB views (`build/sql/`, DESIGN.md section 5.6), used by dbt and the API; they are not stored in the Iceberg catalog.
- Every per-dataset table has the row shape in 0013; the compiler fails if a contract would diverge from it.
- Partition spec and sort order are set at table creation; spike S1 settles the defaults.
- `product_observations` and `product_series_lineage` are reserved names in `gold`.

```mermaid
flowchart LR
  S1[("silver.obs_abs_cpi")]
  S2[("silver.obs_rba_f1")]
  SN[("silver.obs_{source}_{dataset}")]
  G1[("gold.real_rates")]
  GN[("gold.{product}")]
  V1["silver.observations<br/>generated DuckDB view"]
  V2["gold.product_observations<br/>generated DuckDB view"]
  USE["dbt models and the API"]
  S1 --> V1
  S2 --> V1
  SN --> V1
  G1 --> V2
  GN --> V2
  V1 --> USE
  V2 --> USE
```

With option 1, every publish competes for commits on one table, an audit branch carries every other dataset's data, and schema evolution couples all datasets. Option 3 creates thousands of tiny tables and commits.

## Consequences

Good:
- Branch, lease, snapshot summary and maintenance all match the publish unit.
- A broken dataset cannot block another dataset's publish.
- Schema evolution is per dataset.

Bad:
- Many catalog objects, and adding a dataset changes the views, so the compiler regenerates them.
- Cross-dataset queries union many Iceberg scans; planning time grows with the number of tables.
- Each new table must be registered with maintenance (`k2e maintain`) and backups.
