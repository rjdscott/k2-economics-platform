# 0008: Contract-generated quality checks with write-audit-publish

- Status: Proposed
- Accepted when: spike S2 passes (exit criteria below)
- Date: 2026-12-04

## Context and problem statement

Consumers must never see partial or invalid data, and published data is never rolled back (0013). Checks should come from one source of truth and leave evidence tied to exactly what was published. How do we check data and gate publication?

## Decision drivers

- Only audited data is published, provably (DESIGN.md invariant 6).
- One check engine per layer, generated from contracts.
- Mistakes are corrected forward, never by rollback.
- Works with PyIceberg as the only writer (0004).

## Considered options

- Checks: Soda Core or Great Expectations; pandera everywhere; dbt tests everywhere; pandera at bronze with dbt tests at silver and gold.
- Publication: per-table Iceberg audit branch, fast-forward, then ledger append; audit tables copied into published tables; direct append to `main` without branches, made visible by the ledger append.

## Decision outcome

Chosen: pandera at bronze, generated dbt tests at silver and gold, and a per-table audit branch with fast-forward followed by the ledger append. Direct append without branches is the fallback if S2 fails.

- Bronze: pandera validates the parsed Arrow table before the bronze append. A blocking failure stops the vintage.
- Silver and gold: generated dbt tests, including `value_or_status` (value is non-null unless `obs_status` is in the conformed suppressed set or `row_kind` is not `value`), uniqueness on (`series_key`, `period_start`, `vintage_from`, `vintage_seq`, `publish_id`) plus invariant 2, `revision_magnitude` in absolute units (percentage points for percent units; rebases excluded), `series_discontinued` from full payloads only, and `row_count_change` over current rows in the reconstructed vintage scope.
- Severity: `blocking` stops the publish; `warning` publishes, opens an incident in `ops.incidents` and flags the vintage.
- `k2e publish`, holding the table's lease:
  1. Appends the staged rows (0016) to an audit branch of the table.
  2. Runs the checks against the audit snapshot, read by snapshot id, and records the result in `ops.check_results` with that snapshot id.
  3. If blocking checks pass, fast-forwards `main` to the audit snapshot.
  4. Appends one row to the ledger `ops.publishes`, carrying `check_run_id` and `audit_snapshot_id`. That append is the publish act (0013); until it exists the rows on `main` are invisible.
- Precondition: a ledger row may only be written when `ops.check_results` holds a passing blocking result for its `audit_snapshot_id`. Correctness SLO: the count of ledger rows without such a result, checked nightly, target 0.
- A blocked vintage halts later vintages of the dataset until resolved. An audit branch that was never published may be discarded. Published data is never rolled back; fixes use the correction path (0013).
- Fallback if S2 fails: append to `main` directly, without a branch, and audit by snapshot id. Nothing else changes: the rows stay invisible until the ledger append, which is still the publish act and still needs a passing result.

```mermaid
flowchart LR
  PARSED["Parsed Arrow table"]
  PANDERA{"pandera bronze<br/>checks pass?"}
  BRONZE["Bronze append"]
  STAGED["Rows staged by dbt"]
  AUDIT["Append to the table's audit branch"]
  CHECKS["Generated dbt tests on the audit snapshot<br/>result in ops.check_results"]
  PASS{"Blocking checks pass?"}
  FF["Fast-forward main"]
  LEDGER["Append the ops.publishes row<br/>the publish act"]
  BLOCK["Blocked vintage<br/>no ledger row"]
  PARSED --> PANDERA
  PANDERA -->|"yes"| BRONZE
  PANDERA -->|"no"| BLOCK
  BRONZE --> STAGED --> AUDIT --> CHECKS --> PASS
  PASS -->|"yes"| FF --> LEDGER
  PASS -->|"no"| BLOCK
```

Soda and Great Expectations would restate contract facts in a second format. pandera cannot check silver and gold where SQL builds them; dbt tests cannot check bronze before it is written.

Spike S2 exit criteria: PyIceberg branch write; audit read from DuckDB by snapshot id; fast-forward of `main`; defined behaviour when another commit lands on `main` first; Lakekeeper ref support.

## Consequences

Good:
- Every publish (ledger row) links to its check evidence, and bypasses are counted, not assumed absent.
- Quality results are consistent and visible in the catalog.

Bad:
- Two check engines to generate and maintain.
- A blocking failure stops the dataset until someone acts.
- Publish latency includes the audit run, inside the 60-minute freshness SLI.
