# Spike log

Append-only. One row per spike and one row per status change. Never edit or delete a row.

| Date | Run | Title | Outcome or status | Links |
|---|---|---|---|---|
| 2026-12-04 | [20261204-s5-dbt-sql-property-tests](20261204-s5-dbt-sql-property-tests/001-charter.md) | S5, property-testing compiled dbt SQL | Chartered; timebox 2026-12-04 to 2026-12-06; charter reviewed by an independent Opus agent | Decides [0016](../adr/0016-dbt-owns-silver-and-gold.md) with S3; result ADR 0029 |
| 2026-12-04 | [20261204-s5-dbt-sql-property-tests](20261204-s5-dbt-sql-property-tests/002-results.md) | S5, property-testing compiled dbt SQL | Running: E1, E2, E4 and E5 pass locally; E3 (hosted runner) pending, run by the lead through `spikes.yml` on the S5 PR | Result ADR [0029](../adr/0029-property-tests-compiled-temporal-sql.md), Proposed; decides [0016](../adr/0016-dbt-owns-silver-and-gold.md) with S3 |
| 2026-12-04 | [20261204-s5-dbt-sql-property-tests](20261204-s5-dbt-sql-property-tests/002-results.md) | S5, property-testing compiled dbt SQL | Pass: E1 to E5 pass locally; E1, E2, E3 and E4 pass on a GitHub-hosted standard runner ([run 47261500233](https://github.com/rjdscott/k2-economics-platform/actions/runs/47261500233): `nproc=4`, AMD EPYC 9V74, `session_seconds=7.584`, shell `real 0m7.937s`, compile 3.45 s, projected suite 36.9 s, `max_pr_examples_per_property` 177) | Result ADR [0029](../adr/0029-property-tests-compiled-temporal-sql.md), Proposed until OT4; decides [0016](../adr/0016-dbt-owns-silver-and-gold.md) with S3 |
