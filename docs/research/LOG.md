# Research log

Append-only. One row per run and one row per status change. Never edit or delete a row.

| Date | Run | Title | Outcome or status | Links |
|---|---|---|---|---|
| 2026-12-04 | [20261204-publisher-and-tooling-facts/](20261204-publisher-and-tooling-facts/) | Publisher facts and tooling capability check | 15 items checked; 11 design-impacting surprises | [001-findings.md](20261204-publisher-and-tooling-facts/001-findings.md) |
| 2026-12-04 | [20261204-platform-engineering-best-practices/](20261204-platform-engineering-best-practices/) | Platform and data engineering best practices, gap analysis | 215 claims researched; 33 gaps (8 must-have); 25 load-bearing claims re-verified (20 hold, 4 corrected, 1 unverified); owner approved all 8 bundles; fold-in in progress | [006-gap-analysis.md](20261204-platform-engineering-best-practices/006-gap-analysis.md), [007-verification.md](20261204-platform-engineering-best-practices/007-verification.md), [008-owner-decisions.md](20261204-platform-engineering-best-practices/008-owner-decisions.md) |
| 2026-12-04 | [20261204-platform-engineering-best-practices/](20261204-platform-engineering-best-practices/) | Fold-in of approved gaps | Complete: G-01 to G-33 folded into DESIGN v0.3, PLAN and ADRs 0021 to 0027; lead spot-checks passed; standing AWS approvals and proposed targets left to the owner (PLAN open items 12 and 13) | [DESIGN.md](../DESIGN.md), [PLAN.md](../PLAN.md), [adr/](../adr/) |
| 2026-12-04 | [20261204-s3-stand-in-image/](20261204-s3-stand-in-image/) | S3 stand-in image for compose and CI (pre-M0.12) | Complete: MinIO community archived and source-only; recommend SeaweedFS, runner-up RustFS; ADR needed (rule 9), not written; non-root, digest and footprint unconfirmed | [001-findings.md](20261204-s3-stand-in-image/001-findings.md) |
