# ADR log

Append-only. One row when an ADR is written and one row per status change. Never edit or delete a row.

| Date | ADR | Title | Status | Links |
|---|---|---|---|---|
| 2026-12-04 | [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted | |
| 2026-12-04 | [0002](0002-monorepo-python-typescript.md) | Monorepo, Python and TypeScript | Accepted | |
| 2026-12-04 | [0003](0003-airflow-orchestration.md) | Airflow orchestration | Proposed, pending spike S4 | |
| 2026-12-04 | [0004](0004-iceberg-rest-catalog-duckdb.md) | Iceberg REST catalog and DuckDB | Proposed, pending spikes S1 and S2 | |
| 2026-12-04 | [0005](0005-tri-temporal-model.md) | Tri-temporal model | Accepted, amended by 0013 | [0013](0013-append-only-temporal-storage.md) |
| 2026-12-04 | [0006](0006-contract-first.md) | Contract-first | Accepted | |
| 2026-12-04 | [0007](0007-archetype-adapters.md) | Archetype adapters | Accepted | |
| 2026-12-04 | [0008](0008-quality-and-wap.md) | Quality and write-audit-publish | Proposed, pending spike S2 | |
| 2026-12-04 | [0009](0009-opentelemetry-openlineage.md) | OpenTelemetry and OpenLineage | Accepted | |
| 2026-12-04 | [0010](0010-hybrid-catalog-ui.md) | Hybrid catalog UI | Accepted | |
| 2026-12-04 | [0011](0011-serving-rest-mcp-downloads.md) | Serving through REST, MCP and downloads | Accepted, amended by 0020 | [0020](0020-mcp-local-stdio-and-eval-split.md) |
| 2026-12-04 | [0012](0012-local-first-aws-later.md) | Local first, AWS later | Accepted | |
| 2026-12-04 | [0013](0013-append-only-temporal-storage.md) | Append-only temporal storage | Accepted | Amends [0005](0005-tri-temporal-model.md) |
| 2026-12-04 | [0014](0014-table-per-dataset.md) | Table per dataset | Accepted | |
| 2026-12-04 | [0015](0015-event-driven-outbox-airflow-assets.md) | Event-driven outbox and Airflow assets | Accepted | |
| 2026-12-04 | [0016](0016-dbt-owns-silver-and-gold.md) | dbt owns silver and gold | Proposed, pending spikes S3 and S5 | |
| 2026-12-04 | [0017](0017-early-landing-capture.md) | Early landing capture | Accepted | |
| 2026-12-04 | [0018](0018-canonical-hash-fetch-log-ingest-ledger.md) | Canonical hash, fetch log and ingest ledger | Accepted | |
| 2026-12-04 | [0019](0019-postgres-metadata-and-operational-state.md) | Postgres metadata and operational state | Accepted | |
| 2026-12-04 | [0020](0020-mcp-local-stdio-and-eval-split.md) | MCP local stdio and eval split | Accepted | Amends [0011](0011-serving-rest-mcp-downloads.md) |
| 2026-12-04 | [0005](0005-tri-temporal-model.md) | Tri-temporal model | Amended by 0013 | [0013](0013-append-only-temporal-storage.md) |
| 2026-12-04 | [0011](0011-serving-rest-mcp-downloads.md) | Serving through REST, MCP and downloads | Amended by 0020 | [0020](0020-mcp-local-stdio-and-eval-split.md) |
| 2026-12-04 | [0021](0021-code-licence.md) | Apache-2.0 for code | Proposed, pending owner acceptance before the first public push | |
| 2026-12-04 | [0022](0022-review-enforcement.md) | Enforced review with a bot identity, ruleset and CODEOWNERS | Accepted | |
| 2026-12-04 | [0023](0023-api-versioning-and-deprecation.md) | API versioning and deprecation policy | Accepted | Amends [0011](0011-serving-rest-mcp-downloads.md) |
| 2026-12-04 | [0024](0024-telemetry-semantic-conventions.md) | Telemetry on OpenTelemetry semantic conventions | Accepted | Amends [0009](0009-opentelemetry-openlineage.md) |
| 2026-12-04 | [0025](0025-slsa-build-level-2.md) | SLSA Build Level 2 with artifact attestations | Accepted | |
| 2026-12-04 | [0026](0026-odcs-export.md) | ODCS export of contracts | Accepted | Amends [0006](0006-contract-first.md) |
| 2026-12-04 | [0027](0027-public-repository.md) | Public repository from the start | Accepted | Amends [0012](0012-local-first-aws-later.md), [0017](0017-early-landing-capture.md) |
| 2026-12-04 | [0006](0006-contract-first.md) | Contract-first | Amended by 0026 | [0026](0026-odcs-export.md) |
| 2026-12-04 | [0009](0009-opentelemetry-openlineage.md) | OpenTelemetry and OpenLineage | Amended by 0024 | [0024](0024-telemetry-semantic-conventions.md) |
| 2026-12-04 | [0011](0011-serving-rest-mcp-downloads.md) | Serving through REST, MCP and downloads | Amended by 0020 and 0023 | [0023](0023-api-versioning-and-deprecation.md) |
| 2026-12-04 | [0012](0012-local-first-aws-later.md) | Local first, AWS later | Amended by 0027 | [0027](0027-public-repository.md) |
| 2026-12-04 | [0017](0017-early-landing-capture.md) | Early landing capture | Amended by 0027 | [0027](0027-public-repository.md) |
| 2026-12-04 | [0021](0021-code-licence.md) | Apache-2.0 for code | Accepted by owner decision O15 | [kick-off decisions](../plans/20261204-v1-implementation-plan/002-owner-decisions-kickoff.md) |
| 2026-12-04 | [0022](0022-review-enforcement.md) | Enforced review with a bot identity, ruleset and CODEOWNERS | Accepted; amended in place by owner decision O19 (interim state: no bot yet, required approval off until M11 at the latest), with the O16 and O17 flow | [kick-off decisions](../plans/20261204-v1-implementation-plan/002-owner-decisions-kickoff.md) |
| 2026-12-04 | [0007](0007-archetype-adapters.md) | Archetype adapters | Accepted; amended in place by owner decisions O23 (IMF out of v1) and O24 (synthetic fixtures, `make test-private`) | [kick-off decisions](../plans/20261204-v1-implementation-plan/002-owner-decisions-kickoff.md) |
| 2026-12-04 | [0027](0027-public-repository.md) | Public repository from the start | Accepted; amended in place by owner decisions O20 (repository URL as contact, no mailbox) and O24 (synthetic fixtures, `make test-private`) | [kick-off decisions](../plans/20261204-v1-implementation-plan/002-owner-decisions-kickoff.md) |
| 2026-12-04 | [0028](0028-yaml-library.md) | ruamel.yaml for contracts and repository tooling | Proposed, pending owner acceptance (OT4) | [research](../research/20261204-yaml-library/001-findings.md) |
| 2026-12-04 | [0029](0029-property-tests-compiled-temporal-sql.md) | Property tests of compiled temporal SQL: harness and example budget | Proposed, pending S5 E3 and E4 on the GitHub-hosted runner and owner acceptance (OT4) | Spike [S5](../spikes/20261204-s5-dbt-sql-property-tests/002-results.md); feeds [0016](0016-dbt-owns-silver-and-gold.md) |
| 2026-12-04 | [0029](0029-property-tests-compiled-temporal-sql.md) | Property tests of compiled temporal SQL: harness and example budget | Proposed, pending owner acceptance (OT4) only: S5 E3 and E4 passed on the GitHub-hosted runner (run 47261500233); hosted figures and mutant wording updated after peer review R-004 and R-014 | Spike [S5](../spikes/20261204-s5-dbt-sql-property-tests/002-results.md); [wave 1 review](../reviews/20261204-m0-wave-1/001-review.md) |
| 2026-12-04 | [0029](0029-property-tests-compiled-temporal-sql.md) | Property tests of compiled temporal SQL: harness and example budget | Proposed, revised before acceptance after a second hosted S5 run (47265001066, projected 56.3 s at 100): 50 examples per property on pull requests, 1,000 nightly, mutants nightly; fallback restated (lead ruling 3, re-review R-017) | Spike [S5](../spikes/20261204-s5-dbt-sql-property-tests/002-results.md); [owner decisions and rulings](../plans/20261204-v1-implementation-plan/005-owner-decisions-wave-1-review.md) |
| 2026-12-04 | [0028](0028-yaml-library.md) | ruamel.yaml for contracts and tooling | Accepted by the owner (O43) | |
| 2026-12-04 | [0029](0029-property-tests-compiled-temporal-sql.md) | Property tests on compiled temporal SQL | Accepted by the owner (O43) | |
| 2026-12-04 | [0035](0035-store-landed-response-on-change.md) | Store a landed response only when it changes outside its volatile fields | Proposed, pending owner acceptance on its pull request | Amends [0015](0015-event-driven-outbox-airflow-assets.md), [0017](0017-early-landing-capture.md), [0018](0018-canonical-hash-fetch-log-ingest-ledger.md); [sizing](../research/20261204-sizing/001-findings.md) F-1, F-2; finding [W1-1](../plans/20261204-m0-foundations-and-spikes/004-wave-1-findings.md); O35 and lead ruling 1 in [owner decisions and rulings](../plans/20261204-v1-implementation-plan/005-owner-decisions-wave-1-review.md) |
| 2026-12-04 | [0034](0034-local-object-store.md) | RustFS as the local object store for compose, tests and CI | Proposed, pending owner acceptance on its pull request (OT8); amends 0004, 0012 and 0017 ("MinIO locally") | Spike [S6](../spikes/20261204-s6-s3-stand-in-tournament/002-results.md); research [20261204-s6-s3-stand-in-candidates](../research/20261204-s6-s3-stand-in-candidates/001-findings.md) |
| 2026-12-04 | [0028](0028-yaml-library.md) | ruamel.yaml for contracts and tooling | Accepted by the owner (O43); this row adds the links the earlier Accepted row left out (wave 2 review R-023) | [owner decisions O43 and O44](../plans/20261204-v1-implementation-plan/006-owner-decisions-wave-2-start.md); [research](../research/20261204-yaml-library/001-findings.md) |
| 2026-12-04 | [0029](0029-property-tests-compiled-temporal-sql.md) | Property tests on compiled temporal SQL | Accepted by the owner (O43); this row adds the links the earlier Accepted row left out (wave 2 review R-023) | [owner decisions O43 and O44](../plans/20261204-v1-implementation-plan/006-owner-decisions-wave-2-start.md); spike [S5](../spikes/20261204-s5-dbt-sql-property-tests/002-results.md) |
| 2026-12-04 | [0035](0035-store-landed-response-on-change.md) | Store a landed response only when it changes outside its volatile fields | Proposed, revised before acceptance after the wave 2 review: manifests record each volatile value's offset and length and its span in the blob, so the read path is a splice that runs no finder (R-009); forms live in `k2e-core` (R-018); a base is used only while under 365 days old, for Object Lock cover (R-017); 0013 and 0009 stated as not amended (R-019); golden rebuild and finder-free property tests added | [wave 2 review](../reviews/20261204-m0-wave-2/001-review.md) |
| 2026-12-04 | [0035](0035-store-landed-response-on-change.md) | Store a landed response only when it changes outside its volatile fields | Proposed, revised again before acceptance after the wave 2 re-review (R-034): a response byte-identical to its base is seen with no age test, so the rule converges and an unchanged table raises no daily `PayloadLanded`; that fetch keeps its blob's Object Lock retention and costs no blob; a missing base blob stores on both paths of the diagram; every hash, length and offset is over the body as landed, identity encoding requested, a content-coded body landed as received and stored | [re-review](../reviews/20261204-m0-wave-2/003-rereview.md); [wave 2 findings](../plans/20261204-m0-foundations-and-spikes/007-wave-2-findings.md) |
| 2026-12-04 | [0034](0034-local-object-store.md) | Local object store | Accepted (owner decision O45); acceptance edits to DESIGN, PLAN and ADRs 0004, 0012, 0017 follow in wave 3 | [owner decisions](../plans/20261204-v1-implementation-plan/007-owner-decisions-wave-2-review.md) |
| 2026-12-04 | [0035](0035-store-landed-response-on-change.md) | Store a landed response only when it changes outside its volatile fields | Accepted as revised (owner decision O46); acceptance edits and the status lines of ADRs 0015, 0017, 0018 follow in wave 3 | [owner decisions](../plans/20261204-v1-implementation-plan/007-owner-decisions-wave-2-review.md) |
