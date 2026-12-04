# Spike log

Append-only. One row per spike and one row per status change. Never edit or delete a row.

| Date | Run | Title | Outcome or status | Links |
|---|---|---|---|---|
| 2026-12-04 | [20261204-s5-dbt-sql-property-tests](20261204-s5-dbt-sql-property-tests/001-charter.md) | S5, property-testing compiled dbt SQL | Chartered; timebox 2026-12-04 to 2026-12-06; charter reviewed by an independent Opus agent | Decides [0016](../adr/0016-dbt-owns-silver-and-gold.md) with S3; result ADR 0029 |
| 2026-12-04 | [20261204-s5-dbt-sql-property-tests](20261204-s5-dbt-sql-property-tests/002-results.md) | S5, property-testing compiled dbt SQL | Running: E1, E2, E4 and E5 pass locally; E3 (hosted runner) pending, run by the lead through `spikes.yml` on the S5 PR | Result ADR [0029](../adr/0029-property-tests-compiled-temporal-sql.md), Proposed; decides [0016](../adr/0016-dbt-owns-silver-and-gold.md) with S3 |
