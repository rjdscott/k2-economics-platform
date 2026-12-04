# 0005: Tri-temporal observation model

- Status: Amended by 0013
- Date: 2026-12-04

## Context and problem statement

Economic statistics are revised after release. Users need the latest values, values as first published, values as known at any past date (backtests free of look-ahead), and exactly what this platform served at any past instant, before and after our own corrections. Which time axes must every observation carry?

## Decision drivers

- Point-in-time correctness for backtests and products.
- "As served at system time S" is a hard requirement.
- Our own corrections (parser fixes, wrong vintage times) must not rewrite what we served.

## Considered options

1. Valid time only (latest values).
2. Valid time and vintage time (bitemporal).
3. Valid time, vintage time and system time (tri-temporal).

## Decision outcome

Chosen: option 3. Every observation has three axes:

1. Valid time: `period_start`, `period_end`, `freq`, the canonical first and last day of the period.
2. Vintage time: when the publisher made the value public (`vintage_from`, `vintage_seq`, `vintage_id`).
3. System time: when this platform published its record, through the publish ledger (`publish_id`).

How the axes are stored and queried is decided in 0013: rows are append-only, and `vintage_to` and `system_to` are derived in views, never stored. The invariants are listed in DESIGN.md section 6.5 and property-tested.

```mermaid
flowchart LR
  ROW["Observation"]
  VALID["Valid time<br/>period_start, period_end, freq"]
  VINTAGE["Vintage time<br/>vintage_from, vintage_seq, vintage_id"]
  SYSTEM["System time<br/>publish_id, through the publish ledger"]
  Q1["Which period the value describes"]
  Q2["Values as known at T<br/>first release, revisions, backtests"]
  Q3["What this platform served at S<br/>before and after our corrections"]
  ROW --> VALID --> Q1
  ROW --> VINTAGE --> Q2
  ROW --> SYSTEM --> Q3
```

DESIGN.md section 6.3 walks one observation through a revision and a correction on all three axes.

Option 1 cannot answer as-of questions. Option 2 cannot represent our own corrections without rewriting what we previously served.

## Consequences

Good:
- Revision viewers, first-release analysis and point-in-time products are first class.
- A correction leaves every earlier answer reproducible.

Bad:
- Every query resolves two time axes; the logic lives once, in shared temporal macros (0016).
- Vintage history starts when capture starts (0017), unless publisher archives are found.
