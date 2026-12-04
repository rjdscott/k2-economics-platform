# Review log

Append-only. One row per review and one row per verdict change. Never edit or delete a row.

| Date | Run | Title | Outcome or status | Links |
|---|---|---|---|---|
| 2026-12-04 | [20261204-m0-wave-1](20261204-m0-wave-1/001-review.md) | M0 wave 1, pull request 2 (`feat/m0-wave-1`, base `0d64ccc`, head `8bf7270`) | reject: 1 blocker (committed `.pyc` with a home-directory path), 6 major, 9 minor; S5 E3 passed on the hosted runner but is not yet recorded | [pull request 2](https://github.com/rjdscott/k2-economics-platform/pull/2); [M0 plan](../plans/20261204-m0-foundations-and-spikes/001-plan.md) wave 1; ADRs [0028](../adr/0028-yaml-library.md), [0029](../adr/0029-property-tests-compiled-temporal-sql.md) |
| 2026-12-04 | [20261204-m0-wave-1](20261204-m0-wave-1/003-rereview.md) | M0 wave 1, pull request 2, re-review of the fixes for R-001 to R-016 (base `8bf7270`, head `139bd3c`) | Verdict change, reject to approve with changes: R-001 to R-016 fixed except R-007 (owner action before merge); new R-017 major (second hosted S5 run, AMD EPYC 7763, projected suite 56.3 s, largest PR count 107, not recorded), R-018 to R-022 minor | [003-rereview.md](20261204-m0-wave-1/003-rereview.md); [002-fixes.md](20261204-m0-wave-1/002-fixes.md); [pull request 2](https://github.com/rjdscott/k2-economics-platform/pull/2) |
