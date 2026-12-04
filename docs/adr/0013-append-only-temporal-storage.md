# 0013: Append-only temporal storage with derived intervals and a publish ledger

- Status: Accepted
- Date: 2026-12-04
- Amends: 0005

## Context and problem statement

0005 decided that every observation has valid, vintage and system time. The first design stored `vintage_to` and `system_to` and closed intervals by updating rows. On Iceberg that means row-level deletes or file rewrites of published data, which breaks "published rows are never changed", needs delete files that PyIceberg cannot always read (0004), and ties "as served at system time S" to snapshot retention. How should the three axes be stored?

## Decision drivers

- "As served at S" is reproducible for any S, permanently.
- Published rows are never updated or deleted; corrections are forward-only.
- Storage grows with changes, not with the number of vintages.
- Query logic is written once in SQL and checked against a simple oracle (0016).
- Honest backfill: no fabricated history.

## Considered options

1. Stored intervals (`vintage_to`, `system_to` columns), closed by updates.
2. Full snapshot of the dataset per vintage.
3. Append-only change rows with derived intervals and a publish ledger.

## Decision outcome

Chosen: option 3.

Row shape (silver; gold uses the same): `series_key`, `period_start`, `period_end`, `freq`, `period_source`, `value` decimal(38,12) nullable and exactly as published, `unit_mult`, `obs_status`, `row_kind` (`value` | `withdrawn` | `retracted`), `vintage_id`, `vintage_from`, `vintage_seq`, `vintage_from_precision` (`exact` | `calendar` | `observed`), `vintage_origin` (`live` | `backfill` | `archive`), `publish_id`, `payload_id`, `fetch_id`, `row_hash`, `parser_version`, `contract_version`. Instants are UTC timestamptz with microseconds. There are no `_to` columns. The unit multiplier is applied at serving time.

- Change-only: a row is appended only when its `row_hash` differs from the current row for (`series_key`, `period_start`). `row_hash` covers a versioned field list: value in base units as a canonical decimal string, conformed `obs_status`, conformed unit including base period, and `row_kind` (DESIGN.md section 6.3, storage rule 2). Presentation-only changes (for example a `unit_mult` change with the same base-unit value) are not revisions. A base-period change is a `rebase`: its payload must cover all open periods or the vintage blocks, and rebases are excluded from `revision_magnitude`.
- Row kinds: `withdrawn` means the publisher removed the observation; only a full payload can imply it (0018). `retracted` is a platform correction meaning this vintage did not change this key after all.
- Vintage time: `vintage_from` is the earliest instant the value is known to have been public, never earlier: the exact publisher timestamp; else the calendar scheduled time, only if the run is the first vintage after that calendar entry, was first observed after the scheduled time, and no fetch between the scheduled time and the run returned the previous content; else the latest `received_at` among the run's data fetches. A dataset's vintages are monotonic in (`vintage_from`, `vintage_seq`): `vintage_seq` is per dataset and is one more than the highest earlier `vintage_seq` when an earlier vintage has the same `vintage_from` at whole-second precision, else 0. The full rule is DESIGN.md section 6.3. Vintage ID is `{dataset_id}@{vintage_from as YYYYMMDDTHHMMSSZ}-{vintage_seq}`. A fetch run forms at most one vintage, published in one commit.
- System time is publish time. `k2e publish` writes the rows to the table's audit branch, runs the checks, fast-forwards `main`, then appends one row to the ledger `ops.publishes` (Iceberg: `publish_id`, `dataset_id`, `kind` (`vintage` | `correction`), `vintage_id`, `published_at`, `snapshot_id`, `audit_snapshot_id`, `check_run_id`). That ledger append is the publish act (0008). Ledger appends hold the global `ledger` lease, and `published_at` is read from the clock under that lease immediately before the append commits, so `published_at` values strictly increase and publishes are totally ordered. `published_at` is the `system_from` of every row with that `publish_id`. Rows on `main` without a ledger row are invisible to every query, so a row's `system_from` is also the instant it became visible. A crash between the fast-forward and the ledger append resumes idempotently from ingest-ledger state `audited` (0018). Snapshot summaries also carry `k2e.publish_id`, `k2e.dataset_id`, `k2e.vintage_id` and `k2e.kind`, for forensics only; they are not the source of publish time.
- Derived intervals, within a system slice: `vintage_to` is the next `vintage_from` for (`series_key`, `period_start`), ordered by (`vintage_from`, `vintage_seq`). `system_to` is the `published_at` of the next row for the same (`series_key`, `period_start`, `vintage_from`, `vintage_seq`).
- Query order: system slice (default now), then vintage as of T, then row kind. A `retracted` row removes its fact at the system-slice step, so the key's previous vintage applies again; it is not a filter after vintage selection. Latest and as-of results then keep only `value` rows, so they exclude `withdrawn`; revision history keeps `withdrawn` (DESIGN.md section 6.4).
- Honest backfill: rows in the first vintage that contains their series key get `vintage_origin = backfill` and `vintage_from` = the instant the platform first observed them. A series' `history_starts_at` is its earliest `vintage_from`; an as-of before it is an explicit problem response (0011).
- Corrections have one path: recompute the chain from landing for the affected keys, diff against the current system slice, and append `value` or `retracted` rows in a publish of kind `correction`. A vintage-time correction is a `retracted` row at the old (`vintage_from`, `vintage_seq`) plus a `value` row at the new one. Snapshot rollback is allowed only on an audit branch that was never published.
- Reconform: an attribute-only contract change (for example a new optional attribute or a changed code mapping) is a system-time reconform. It is published as kind `correction` with `k2e correct`, appends superseding `silver.series` rows, and appends observation rows only where `row_hash` changes. It never creates a new vintage (DESIGN.md sections 5.7 and 8.3; `audits/20261204-design-docs#D20`).
- Rebuild equivalence: the current system slice, projected to (`series_key`, `period_start`, `vintage_from`, `vintage_seq`, `period_end`, `freq`, `value`, `unit_mult`, `obs_status`, `row_kind`), equals a rebuild from landing plus the fetch log (DESIGN.md section 6.4). Retracted facts are not in the projection, because the system slice already removes them and a rebuild expresses "no change" by writing nothing. System timestamps and superseded slices are not rebuildable and are backed up (0019).
- Invariants 2, 3 and 8 (DESIGN.md section 6.5) are property-tested against a naive full-snapshot replay oracle (0016).

```mermaid
flowchart LR
  ROWS[("Append-only rows<br/>silver and gold tables")]
  LEDGER[("ops.publishes<br/>published_at per publish_id")]
  VIS["Visible rows<br/>only rows with a ledger row"]
  SLICE["System slice at S<br/>system_to derived, retracted facts removed"]
  ASOF["Vintage as of T<br/>vintage_to derived"]
  KIND["Row kind<br/>value rows for latest and as-of"]
  ROWS --> VIS
  LEDGER --> VIS
  VIS --> SLICE --> ASOF --> KIND
```

Option 1 rewrites published files and loses as-served history when snapshots expire. Option 2 is simple to query but stores every value once per vintage and turns revision analysis into diffs.

## Consequences

Good:
- Published data files are only ever added; expiring snapshots loses no system history once the ledger holds it.
- Every kind of correction, including to vintage time, leaves earlier answers reproducible.
- Storage grows with revisions only.

Bad:
- Every read derives intervals with window functions, and the ledger join is on the hot path; the latency benchmark in 0011 checks the cost.
- `ops.publishes` and system timestamps cannot be rebuilt from landing.
- Publishing takes two commits (the fast-forward, then the ledger append). Between them the rows sit on `main` but are invisible, which is safe, but a crash there must be resumed before the dataset's next vintage.
