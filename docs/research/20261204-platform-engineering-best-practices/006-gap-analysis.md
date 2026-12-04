# Gap analysis: best practice against the K2 Economics design

- Date: 2026-12-04
- Practice: research
- Status: Awaiting owner approval
- Author: Opus agent (gap analysis); the lead session verifies before anything is changed
- Inputs: `001-questions.md`; `002-data-engineering.md` (DE-001 to DE-044), `003-reliability-operations.md` (RO-001 to RO-060), `004-delivery-supply-chain.md` (DS-001 to DS-054), `005-developer-user-experience.md` (UX-001 to UX-057), 215 claims in all; `docs/DESIGN.md` v0.2; `docs/PLAN.md`; `CLAUDE.md`; `docs/README.md`; `docs/adr/0001` to `0020`; `docs/plans/20261204-v1-implementation-plan/001-decision-brief.md` (O1 to O11); `.claude/skills/*/SKILL.md` (skimmed)
- Links: proposals here change DESIGN.md, PLAN.md, ADRs, CLAUDE.md and skills only after the owner approves a bundle (section 7)

## 1. Scope and method

Purpose, as the owner stated it: a principal-level engineering showcase on GitHub and a dependable public economic data service that stands comparison with FRED and ALFRED, DBnomics, OECD, IMF and Our World in Data. Constraints: one owner plus AI coding agents, AWS under 150 USD a month, gates not dates (O1).

- Every ranked practice in files 002 to 005 (70 items) was classified as met, gap, or deliberately not adopted. The appendix lists each one and where it went. Duplicates across files are merged into one gap.
- A gap is listed only when a claim marked confirmed or partly supports it. Rows that also lean on an unconfirmed claim, or on a fact outside the research, say so.
- "Met" means designed in DESIGN, PLAN or an ADR. Nothing is built yet (current milestone M0), so every "met" becomes true only when its PLAN test passes.
- Cost: S is under a day of agent work and no new runtime component; M is days, or a new dev-time dependency; L is a new runtime component, recurring cost or scope growth. No gap below is L.
- Rank: value for the stated purpose divided by cost; ties go to the gap whose absence does more harm.
- Section and task ids are as of 2026-12-04. A concurrent naming pass may rename a few items; the substance does not change.

## 2. Where we already match or exceed best practice

| Practice | Evidence in our docs | Claims |
|---|---|---|
| Revisions kept with explicit time semantics, append-only record history, past answers reproducible. We add system time ("as served at S"), which ALFRED's single real-time window does not expose | DESIGN 6.3, 6.4, 6.5 inv 8; ADR 0005, 0013; O7 | DE-013, DE-020, DE-021, UX-003 |
| `vintage_from` never earlier than evidence, with its precision recorded; history limits stated (`before-history-start`, `unknown` first release for backfill) | DESIGN 6.3, 6.4, 7.5; O4 | UX-008 (partly), DE-017 |
| Write-audit-publish on Iceberg branches, plus a ledger precondition and a nightly count of unaudited publishes | DESIGN 8.2; ADR 0008; M3.4, M3.10 | DE-028 |
| Idempotent steps keyed on content, thin orchestration, everything runs without Airflow | DESIGN 3.3, 7.3; ADR 0003, 0018; M5.2 `test_dag_files_have_no_business_logic` | DE-040, RO-010 |
| Contract semver with a CI-enforced bump; removed or retyped fields are major | DESIGN 5.7; ADR 0006; M0.6 | DE-024, DE-037, DS-042 |
| All five data observability pillars covered: freshness SLI, blocking checks, `row_count_change`, source drift, `/v1/lineage`; staleness watchdog at twice the capture interval | DESIGN 5.7, 8.1, 11.2, 11.3; M1.5, M1.8 | RO-012, RO-009, RO-016 |
| Metric hygiene: label allowlist enforced by test, base units, OTLP push for short-lived jobs, dashboards and alert rules as code with `promtool` tests | DESIGN 11.1; ADR 0009; M0.7, M7.5 | RO-029, RO-030, RO-031, RO-032 |
| Restore drills that query the restored data (rebuild diff, `k2e verify publishes`, recorded as-of answers); RPO per item; derived data rebuilt rather than backed up | DESIGN 11.5, 14; ADR 0019; M1.9, M10.6 | RO-035, RO-036 |
| Landing protected by versioning, Object Lock (governance), conditional put and a role without delete | ADR 0017; M1.4, M1.7 | RO-038, RO-039, RO-040 |
| Licence, attribution and citation in every API response and export manifest, and a lint gate that blocks public serving without a confirmed licence. OWID metadata has no licence field | DESIGN 10.1, 10.3, 15; ADR 0006; M0.5 | UX-014, UX-015, UX-016, UX-052 |
| RFC 9457 errors, cursor pagination, ETag plus immutable caching for past system times, committed OpenAPI with breaking-change diff | DESIGN 10.1; ADR 0011; M7.2, M7.3 | UX-021, UX-022, UX-025, UX-026 |
| MCP with first-class as-of and vintage comparison; FRED's official connector defers vintages to ALFRED | DESIGN 10.2; ADR 0020 | UX-007 |
| Test pyramid with property tests against an independent oracle; property tests also satisfy Scorecard's Fuzzing check | DESIGN 12.3 | DS-047, DS-018 |
| Supply chain baseline: SHA-pinned actions, digest-pinned non-root images, SBOM and scan, secret scanning, Conventional Commits, release-please | DESIGN 12.4, 12.5; M0.2, M0.3 | DS-014, DS-022, DS-034, DS-043, DS-045 |
| Accessibility and performance measured in CI on a fixed page set | DESIGN 1.3 measure 9; ADR 0010 | UX-049, UX-050 (partly) |
| Scripted game day for every runbook | M11.1 | RO-011, RO-037 |

## 3. Gaps

Ranked by value for the stated purpose divided by cost. Tier counts: 8 must-have, 21 should-have, 4 nice-to-have.

| Gap id | Practice | What best practice says | Where we stand | Proposed change | Cost | Milestone | Tier | Needs ADR |
|---|---|---|---|---|---|---|---|---|
| G-01 | Respect publisher access terms, not only redistribution licences | IMF forbids automated bulk download and commercial reuse without permission (UX-014); OECD caps API downloads at 60 per hour and blocks VPNs (UX-012, partly: rests on a search summary); World Bank and DBnomics keep per-dataset terms (UX-020, UX-011) | Missing. The licence gate covers serving only (DESIGN 15, ADR 0006, M0.5). `Source` has no access-terms field. M0.9 records IMF fixtures and M9.4 onboards an IMF dataset with no terms check | DESIGN 5.1 and 15, M0.4, M0.5: add `Source.access_terms {automated_access: permitted, permission_required or forbidden; max_requests_per_hour; evidence; confirmed_on}`; `k2e contracts lint` and `k2e land` refuse a source without `permitted` plus evidence; set OECD politeness from its published limit; M9.4 confirms IMF terms before any capture | S | M0 | must-have | no |
| G-02 | Enforced human review and required checks on `main` | Scorecard counts human approvals only; bot reviews do not count (DS-017); rulesets enforce checks, review and no force push, with availability depending on plan (DS-024); CODEOWNERS makes owner approval a merge condition (DS-025); review agent PRs exactly like human ones (DS-051) | Met partly. "Owner review of every PR" is prose (DESIGN 17; PLAN "Human review"). Nothing enforces it, and the identity agents push under is unstated (GitHub does not let an author approve their own PR; outside the research, re-verify) | New task M0.3b: agents commit and open PRs as a bot identity (GitHub App or machine user); a ruleset on `main` requires the CI checks, one CODEOWNERS approval, linear history, no force push or deletion; `.github/CODEOWNERS` names the owner for `contracts/`, `transforms/macros/temporal/`, `infra/`, `.github/`, `docs/adr/`; a PR template carries the CLAUDE.md definition of done. Fallback if the plan lacks rulesets while private: Claude Code deny rules on pushing to `main` and on `gh pr merge` | S | M0 | must-have | yes |
| G-03 | Zero-exception rules enforced by tooling, not prose | Rules that must always hold belong in hooks, deny rules or CI; give the agent a check that proves done (DS-050, DS-051) | Met partly. Enforced: lint and types (M0.2), generated-file diff (DESIGN 12.4), licence gate (M0.5), no DAG logic (M5.2), fixture hygiene (M0.8). Prose only: rule 9 (ADR for a new dependency), rule 12 (digest pins, non-root), every "Ask before" item | DESIGN 12.4 gains a rule-to-check table: each CLAUDE.md rule and "Ask before" item names its enforcing check or says "review only". New CI checks: a dependency-manifest change needs a linked ADR; every `FROM` and compose `image:` has `@sha256:` and a non-root `USER`. `.claude/settings.json` deny rules for `terraform apply`, AWS write commands, `git push --force` and writes under `build/` | S | M0 | must-have | no |
| G-04 | Restore drills never attach a second writable catalog to live tables | Registering one `metadata.json` in more than one catalog can lose updates and corrupt tables (RO-043) | Missing. DESIGN 14 and M10.6 restore the `lakekeeper` dump and re-register tables in a fresh environment while production keeps writing to the same bucket | DESIGN 14, M10.6, `docs/runbooks/restore.md`: the drill environment gets read-only access to the production tables bucket, runs no scheduler and no `k2e maintain`, and writes rebuilds to a scratch bucket; a writable restore happens only after production is stopped; `test_platform_plan_policy` asserts the drill role cannot write production tables | S | M10 | must-have | no |
| G-05 | A published rate-limit contract for the public API | 429 is the standard response, may carry `Retry-After`, and caches must not store it (RO-058); public APIs publish limits and ask clients to back off (RO-059; FRED allows 120 a minute, UX-002); `RateLimit` headers are still a draft (UX-024); edge caching cuts origin load (RO-056) | Met partly. "Rate limited per IP" (DESIGN 10.1, 12.5; M7.2) with no limit, response, headers, or rule for which address counts behind CloudFront | DESIGN 10.1 conventions and M7.2 tests: state the per-IP limit; return a 429 problem with `Retry-After` and `Cache-Control: no-store`; document back-off in the API guide; key the limiter on the viewer address CloudFront forwards, never the edge address (header name is outside the research, re-verify) | S | M7 | must-have | no |
| G-06 | Keyless AWS access scoped to repo and branch | Trust policy needs `aud` `sts.amazonaws.com` and a `sub` scoped to repo and branch or environment; wildcards least recommended; repos created after 2026-07-15 may get ID-based subject claims (DS-039); temporary credentials, least privilege (DS-040) | Met partly. The capture role may only put and list under `landing/` (M1.7, DESIGN 12.5); the trust policy's `sub` is neither specified nor tested | M1.7: capture and operator roles trust only `main` of this repo (or a named environment); `test_landing_plan_policy` fails on a wildcard `sub` or a missing `aud`; record the subject format actually issued to this repo; prove it with one dispatched capture run | S | M1 | must-have | no |
| G-07 | Hardened GitHub Actions workflows | Read-only top-level `permissions`, writes per job; no `pull_request_target` or `workflow_run` with PR checkout (DS-016, DS-022); untrusted context through environment variables (DS-023) | Met partly. Actions pinned by SHA (M0.3); token permissions, banned triggers and injection-safe inputs unstated, although `capture.yml` holds an AWS role and `mcp-eval.yml` a model key | DESIGN 12.5 and M0.3: every workflow starts with `permissions: contents: read` and jobs raise only what they need; a small check in `make lint` fails on missing top-level permissions, `pull_request_target`, `workflow_run`, or `${{ github.event.* }}` inside `run:` | S | M0 | must-have | no |
| G-08 | Locked, delayed and scanned dependencies | `uv` `--locked` fails on a stale lock (DS-029); pnpm `minimumReleaseAge`, blocked build scripts, committed lockfile (DS-032); Renovate `config:best-practices` and a 14-day release age if automerging (DS-028); pinned pre-commit revs run in CI (DS-033); scan locked dependencies (DS-030, DS-014) | Met partly. Lockfiles and Renovate (DESIGN 12.5, M0.3); grype scans built images only (DESIGN 12.4 step 10, from M2), so the M1 capture code running on GitHub runners is never scanned | M0.2 and M0.3: `uv sync --locked` and `pnpm install --frozen-lockfile` in bootstrap and CI; Renovate `config:best-practices`, `minimumReleaseAge: "14 days"`, no automerge of majors; pnpm `minimumReleaseAge` and `strictDepBuilds`; pre-commit revs pinned by SHA; a PR job scans the locked Python and pnpm sets with grype (already adopted), or `pip-audit` on `uv export` output if grype cannot read `uv.lock` | S | M0 | must-have | no |
| G-09 | Safe Iceberg maintenance parameters | Expire snapshots, delete old metadata files, remove orphans only with a retention longer than any write (default 3 days) (DE-038, RO-044) | Met partly. `k2e maintain` expires, compacts and removes orphans under the dataset lease (DESIGN 11.5, M5.4, ADR 0019) with no retention values. `silver.series` and `gold.product_series_lineage` are appended under many dataset or product leases and `ops.publishes` under the ledger lease, so a dataset lease does not cover them; only the orphan retention protects their in-flight appends | DESIGN 11.5 and M5.4: orphan `older_than` at least 3 days; snapshot retention stated and longer than any audit or resume window; `write.metadata.delete-after-commit.enabled=true`; test that an in-flight append to `silver.series` survives `k2e maintain` | S | M5 | should-have | no |
| G-10 | Written RTO and a timed, recurring restore | Define RTO and RPO per workload (RO-035); restore periodically, validate content, time it against the RTO, automate it (RO-036); practise recovery regularly (RO-011) | Met partly. RPO per item (DESIGN 11.5) and a content-checking drill run once on AWS (M10.6); no RTO, no duration recorded, no repeat after M10 | DESIGN 11.5 gains an RTO column; `make restore-drill` prints elapsed time and fails over the RTO; a monthly scheduled workflow runs it against AWS backups in the G-04 scratch environment and appends to `docs/runbooks/LOG.md` | S | M10 | should-have | no |
| G-11 | ALFRED-grade vintage API | FRED and ALFRED: closed real-time window per observation, four `output_type` modes, a vintage date list, bounded vintages per request (DE-013 to DE-016, UX-003, UX-004); SDMX `updatedAfter` and `includeHistory` (DE-043); OECD points clients to a cheap "what changed" query (UX-012, partly) | Met partly, and ahead on system time. `as_of`, `as_of_system`, `vintage=first`, `/vintages` and `/revisions` exist (DESIGN 10.1), but rows carry no stated vintage fields, `/revisions` has no size cap, there is no "changed since" query, and no guide maps FRED or SDMX terms | DESIGN 10.1 and M7.1: each observation row carries `vintage_id`, `vintage_from`, `vintage_to`, `vintage_origin`; `/revisions` caps periods times vintages per page and paginates; `GET /v1/releases?since=<instant>` lists publishes after an instant. M8 guide "Coming from ALFRED or SDMX" maps `realtime_start`, `realtime_end`, `output_type` 1 to 4, `vintagedates`, `updatedAfter` and `includeHistory` to our parameters | S | M7 | should-have | no |
| G-12 | Cost model covers the items that bite small deployments | Each public IPv4 address costs $0.005 an hour (RO-051); CloudFront flat-rate plans have no overage and waive origin transfer (RO-055); plan for data transfer (RO-049); Budgets actions can target EC2 (RO-050, partly); cost data visible and owned (RO-048) | Met partly. Budgets alarms, no NAT gateway, CloudFront caching (DESIGN 14); the M10.1 scope omits IPv4, flat-rate plans and transfer | M10.1 cost-model ADR checklist adds: IPv4 addresses, flat-rate plan versus pay-as-you-go (a capped plan bounds the cost-amplification risk in DESIGN 17), transfer paths, cost allocation tags, and the Budgets EC2 action as the hard-stop option for open item 3 | S | M10 | should-have | no |
| G-13 | Severity levels and postmortem triggers set before incidents | Define metric-driven severity levels; when unsure pick the higher (RO-020); declare early (RO-017); postmortem criteria set in advance, including data loss and monitoring failure (RO-021) | Met partly. `ops.incidents.severity` has no defined values (DESIGN 6.1); the postmortem skill's triggers omit data loss and monitoring failure | DESIGN 11.4: SEV1 for `unaudited_publish`, `rebuild_mismatch`, `capture_gap` and any correction of public data; SEV2 for `slo_breach`, `blocked_vintage`, `source_drift`; SEV3 for `check_warning`. A postmortem is required for every SEV1, every capture gap (a permanently lost vintage) and every alert that failed to fire; the postmortem skill's trigger list is updated to match | S | now | should-have | no |
| G-14 | Every alert has a runbook | Each alert condition has a playbook entry (RO-010); every page is actionable (RO-023) | Met partly. Runbooks for drift, blocked vintage, correction, capture gap and restore (DESIGN 11.4, M11.1); none for the incident kinds `unaudited_publish`, `rebuild_mismatch`, `slo_breach` | M7.5: every rule in `ops/prometheus/rules/` has a `runbook_url` annotation; a unit test fails if it is missing or points to no file; add runbooks for unaudited publish, rebuild mismatch and late release | S | M7 | should-have | no |
| G-15 | Error budget policy with a named decider | Spent budget halts non-urgent releases; a single incident over 20% of the budget needs a postmortem (RO-006); a named owner settles disputes (RO-007); keep internal SLOs tighter than published ones (RO-003) | Missing. SLO targets exist (DESIGN 11.2) with no consequence when missed and no split between internal and published targets | DESIGN 11.2 gains a five-line policy: when a budget is spent, the next PRs are reliability work until it recovers (milestone work pauses); one incident over 20% of a budget needs a postmortem; the owner decides disputes; the status page shows looser targets than the internal ones | S | now | should-have | no |
| G-16 | Stated API versioning and deprecation policy | Deprecate in a minor before removing in a major (DS-042); GitHub serves old versions 24 months and signals with `Deprecation`, `Sunset`, then 410 (DS-046); `Deprecation` is RFC 9745 with a structured date and a `deprecation` link, `Sunset` is RFC 8594 and informational (UX-023); guidelines disagree on where the version goes, so state it (UX-026, UX-027); publish contract changelogs (DE-008, partly) | Met partly. Path `/v1` and oasdiff (DESIGN 10.1); 301 plus `Deprecation` for changed keys (DESIGN 5.7); no support window, header format, `Sunset`, notice link, or contract history for users | ADR amending 0011, then DESIGN 5.7 and 10.1: path versioning; a superseded major stays served for a stated window (for example 12 months); `Deprecation: @<epoch>` with `Link: <notice>; rel="deprecation"`, `Sunset` on scheduled removals, 410 after; the same for old keys under `key_mapping`; the catalog shows each dataset's contract version history from `k2e contracts diff` | S | now | should-have | yes |
| G-17 | Charts with text alternatives and data tables | Every chart has a text alternative (data table, description or both), an accessible data download and direct labels (UX-051); WCAG 2.2 AA (UX-049) | Met partly. WCAG 2.2 AA with axe and Lighthouse (DESIGN 1.3, 10.4; ADR 0010), but axe cannot judge chart alternatives and none are specified | DESIGN 10.4: every Observable Plot chart has a table view of its data, a one-sentence summary, a CSV link and direct series labels; Playwright in M2.13 and M8.2 asserts the table exists and matches the plotted point count | S | M2 | should-have | no |
| G-18 | MCP tools that follow the current spec | `outputSchema` with conforming `structuredContent` plus a text copy, deterministic tool order (UX-039); `isError` with actionable text (UX-040); stdio servers never write to stdout (UX-045); revision 2026-07-28 (UX-038) | Met partly. Six read-only tools with citations and deterministic tests (DESIGN 10.2, ADR 0020, M9.1); schemas, error style and stdout discipline unspecified | M9.1: every tool declares `outputSchema` and returns `structuredContent` with provenance fields; invalid input returns `isError` naming the parameter to change; logs go to stderr, and a test runs the server over stdio and fails on any non-JSON-RPC byte on stdout; the M9 update of ADR 0020 pins the spec revision | S | M9 | should-have | no |
| G-19 | Machine-readable dataset discovery | Google Dataset results need `name`, `description`, `distribution.contentUrl`, and recommend a `license` URL, `temporalCoverage`, `variableMeasured`, `version` and a sitemap (UX-030); FAIR claims are self-assessed (UX-031) | Missing. Catalog pages (DESIGN 10.4) carry no structured data or sitemap | M8.2: dataset and product pages embed schema.org `Dataset` JSON-LD generated from catalog JSON (licence URL from the contract, `distribution` from the latest export, `version` from the contract); Astro emits `sitemap.xml`; a contract test checks the required fields; a short FAIR self-assessment page against the 15 principles | S | M8 | should-have | no |
| G-20 | Burn-rate alerting where traffic allows it | Multiwindow, multi-burn-rate alerts: page at 14.4x (1 h, 5 min) and 6x (6 h, 30 min), ticket at 1x (3 days, 6 h) (RO-004); short window 1/12 of the long one (RO-005) | Met partly. "Alert rules cover SLO burn" with no windows (DESIGN 11.1, M7.5) | DESIGN 11.2 restates latency as a ratio (requests under 300 ms over all requests, 95%); M7.5 adds the workbook's two page rules and one ticket rule on it, with a minimum request count. Availability pages on two consecutive failed probes, because 5-minute probes are too few events for burn-rate windows; freshness alerts per late release (M7.7). `promtool test rules` covers each | S | M7 | should-have | no |
| G-21 | Saturation signals for the single host | The golden signals include saturation (RO-023); USE for machines beside RED for users (RO-032) | Missing. Metrics cover pipeline, data and HTTP (DESIGN 11.1); the M10 candidate is one EC2 host running Postgres, Lakekeeper, Airflow and the API (DESIGN 14), a single point of failure (ADR 0012) | M10: host metrics from the OTel collector already in the stack (receiver availability in the pinned build to verify); alerts on disk over 80% and sustained memory pressure, each with a runbook (G-14); one USE panel on the overview dashboard | S | M10 | should-have | no |
| G-22 | Terraform state with locking; plan on PR | Remote state with locking prevents concurrent runs (DS-036); speculative plan on PRs (DS-037); small state per layer (DS-038, partly) | Met partly. Separate `landing` and `platform` states (DESIGN 12.1, M1.7, M10.2); backend, locking and PR plan unstated; the owner applies by hand | M1.7: S3 backend with locking for both states (state bucket created once by the owner); a PR job runs `terraform plan` with a read-only OIDC role and posts the summary; apply stays manual by the owner | S | M1 | should-have | no |
| G-23 | Token-free package publishing | PyPI Trusted Publishing swaps API tokens for 15-minute OIDC tokens (DS-031) | Missing. DESIGN 10.2 tells users to run `uvx k2e-mcp`, which needs a PyPI release, yet no task publishes it | After the M11.5 visibility ADR, `release.yml` publishes `k2e-mcp` through Trusted Publishing with no stored token; until then M9 tests a locally built wheel and DESIGN 10.2 says so | S | M11 | should-have | no |
| G-24 | Community health files and a code licence | Community profile checks README, CODE_OF_CONDUCT, LICENSE, CONTRIBUTING, issue templates (DS-052, partly); SECURITY.md with contact and disclosure terms (DS-018); OSPS Baseline Level 1 needs an OSI or FSF licence and security contacts (DS-020, partly); CITATION.cff gives "cite this repository" (DS-053); leading repos link docs, contributing, licence and community (UX-057, partly) | Missing. Only `README.md` is planned (DESIGN 12.1, M11.2); no code licence is chosen anywhere; no SECURITY.md or CITATION.cff | The M11.5 visibility ADR also picks the code licence (data stays under publisher terms, fixtures under `ATTRIBUTION.md`); add LICENSE, SECURITY.md (private vulnerability reporting), CONTRIBUTING.md (points to CLAUDE.md and PLAN.md), CODE_OF_CONDUCT.md, issue templates and CITATION.cff; README: one-line purpose, badges, architecture diagram, the tested quickstart (M11.2) | S | M11 | should-have | no |
| G-25 | Independent repository security score | Scorecard's 20 checks (DS-015); Best Practices badge passing criteria (DS-019, partly); OSPS Baseline levels (DS-020, partly); CodeQL and dependency review free on public repos (DS-026, DS-027) | Missing | If the repo goes public at M11.5: Scorecard workflow with published results and a README badge; CodeQL, dependency review and push protection enabled; a self-assessment against OSPS Baseline Level 1 recorded with `/audit`; apply for the passing badge | S | M11 | should-have | no |
| G-26 | Build provenance on released artefacts | Artifact attestations give SLSA Build L2; L3 needs an isolated reusable build workflow (DS-006, DS-008); `id-token` and `attestations` write permissions (DS-009); consumers verify with `gh attestation verify`, and SBOMs can be attested (DS-010); Scorecard rewards provenance (DS-018) | Met partly. SBOM (syft) and scan (grype) on images (DESIGN 12.4, M10.3); no provenance, signature or verification | ADR "SLSA Build L2 target": M10.3 attests every pushed image and the `k2e-mcp` wheel and attests the SBOM; the deploy verifies with `gh attestation verify` before running an image | S | M10 | should-have | yes |
| G-27 | Telemetry on stable conventions | OTel `http.server.request.duration` is stable, with low-cardinality `http.route` (RO-024); database span conventions stable (RO-025); the Python OTel logs SDK is still Development (RO-028); Airflow emits metrics through OTel natively (RO-033); custom OpenLineage facets need a project prefix and an immutable `_schemaURL` (DE-031) | Contradicts. DESIGN 11.1 hand-writes `k2e_http_request_duration_seconds{stage}` and the label allowlist forbids the semconv attributes; ADR 0009 pushes logs over OTLP while DESIGN 11.1 writes JSON to stdout; the licence facet (DESIGN 5.6) has no naming rule | ADR amending 0009: HTTP server metrics come from the FastAPI OTel instrumentation with semconv attributes, a named exception to the label allowlist; logs stay structlog JSON on stdout and the collector picks them up, avoiding the Development-status SDK; Airflow metrics through its OTel exporter; custom facets named `k2e_*` with `_schemaURL` pinned to a git tag | S | now | should-have | yes |
| G-28 | One writer for CHANGELOG.md | release-please updates the changelog, tags and creates the release (DS-045); Keep a Changelog layout (DS-044) | Contradicts. DESIGN 12.4 has release-please write the changelog, and the `/changelog` skill also writes CHANGELOG.md | DESIGN 12.4: release-please owns CHANGELOG.md from the first release, with sections set to the Keep a Changelog groups (configuration to verify); `/changelog` becomes a check of the release PR | S | now | nice-to-have | no |
| G-29 | Documentation organised by user need | Four forms: tutorial, how-to, reference, explanation (UX-036); Material for MkDocs reaches end of life on 2027-05-05 (UX-037) | Met partly. Guides are listed (DESIGN 10.4, 12.6) with no structure or generator | DESIGN 12.6: `docs/guides/` and the catalog Guides section follow the four forms (tutorial: first as-of query; how-to: onboarding, backtesting; reference: OpenAPI and contract schema; explanation: DESIGN); rendered by the existing Astro catalog, so no docs generator is added | S | now | nice-to-have | no |
| G-30 | Readable quality evidence per vintage | Generated human-readable validation reports (DE-026) | Met partly. `ops.check_results` holds every check per audit snapshot (DESIGN 6.1); the catalog shows a badge only (DESIGN 10.4) | M8.2: the dataset page lists, per recent vintage, the checks run, outcomes and warnings, built by the catalog consumer; no new tool | S | M8 | nice-to-have | no |
| G-31 | Export metadata in an open packaging standard | Data Package v2 (Data Package, Data Resource, Table Schema) is current (UX-032); OWID's CSV, metadata JSON and ZIP set is the leading pattern (UX-015) | Met partly. `manifest.json` is a bespoke format (DESIGN 10.3) | M8.4: write the manifest as a Data Package v2 `datapackage.json` (resources with path, hash, row count, schema, licences), keeping vintage, resolved T and S and contract version as custom properties | S | M8 | nice-to-have | no |
| G-32 | Stateful property tests over the pipeline | Hypothesis stateful testing generates whole operation sequences and shrinks a failure to a short program (DS-048) | Met partly. Property tests cover data-level invariants (DESIGN 12.3); crash and resume paths are single integration tests (M3.4, M3.5) | M3: one `RuleBasedStateMachine` with rules land, ingest, crash at each ledger state, resume, publish, correct, maintain and rebuild, checking invariants 1, 2, 5, 6 and 8 against the replay oracle after each step; more examples in the nightly profile | M | M3 | should-have | no |
| G-33 | ODCS-compatible contract export | ODCS v3.2.0 is current and requires only `apiVersion`, `kind`, `id`, `version` (DE-001, DE-003); quality rule types and the SLA vocabulary `latency`, `frequency`, `retention` (DE-004, DE-005); the Data Contract Specification is deprecated after 2026 (DE-007); "ODCS compatible" has no conformance programme, so schema validity is the checkable claim (DE-010, unconfirmed) | Missing, deferred by ADR 0006 ("an ODCS export can be generated later if consumers ask for it") | ADR amending 0006: `k2e contracts build` writes `build/odcs/{id}.odcs.yaml` per dataset and product (schema; quality as `library` and `custom` rules; SLA as `latency` and `frequency`; temporal fields under custom properties); CI validates each against the pinned ODCS JSON Schema; the catalog links it; the claim is "validates against ODCS v3.2.0", not "compliant" | M | M8 | should-have | yes |

## 4. Deliberately not adopted

Over-engineering is a defect. These practices appear in the research and are rejected for this project, with the reason.

| Practice | Claims | Reason |
|---|---|---|
| Author contracts in ODCS instead of our format | DE-001 to DE-003 | ADR 0006: ODCS has no archetype ingest, vintages, completeness scope, calendars or product alignment. The export in G-33 gives the interoperability without living in custom extensions |
| datacontract CLI `breaking` and `changelog`; ODPS | DE-008 (partly), DE-009 (partly) | `k2e contracts diff` already encodes our key-dimension rules; the CLI's ODCS version and ODPS's relation to ODCS are unconfirmed |
| dbt model contracts, dbt unit tests, dbt source freshness | DE-023, DE-024, DE-025 (partly) | Silver models come from one template with a fixed row shape (ADR 0014) and are property-tested against the oracle, which is stronger than example unit tests; bronze is written by Python, so freshness comes from calendars and the ledger |
| Great Expectations or Soda; dynamic-threshold anomaly monitors | DE-026, DE-027, RO-014 (partly) | ADR 0008 keeps one engine per layer generated from contracts; publisher data arrives on a calendar in small, predictable volumes, so fixed contract thresholds suffice |
| Data diff tooling on PRs | DE-030 (unconfirmed) | No primary source; `k2e rebuild --diff`, golden snapshots and derived fixtures cover change review |
| SDMX dissemination endpoints | DE-042 to DE-044, UX-035 | A second API surface for one person to keep correct; publishers already serve SDMX. G-11's guide explains the equivalents |
| DCAT 3 export, Croissant, DOIs | UX-029, UX-033 (partly), UX-034 (partly) | No harvester or ML consumer identified; schema.org JSON-LD (G-19) covers search; DOIs need a registration process. Revisit if a harvester or citation request appears |
| Official Python and R clients; embeddable charts | UX-009, UX-016, UX-017, UX-018 (partly) | ADR 0011 defers SDKs; Parquet and CSV exports, OpenAPI and code snippets cover the need; embeds are outside v1 |
| Hosted remote MCP and an MCP Registry listing | UX-007, UX-046 (partly) | O11 keeps MCP local; registry GA is unconfirmed |
| OpenAPI 3.2; IETF `RateLimit` headers as a requirement | UX-028, UX-024 | FastAPI generates 3.1 and we use none of 3.2's additions; the headers are a draft, and 429 with `Retry-After` is the stable contract (G-05) |
| AWS WAF rate-based rules | RO-057 | Recurring cost not checked; app-level limits behind CloudFront caching come first; the cost-model ADR may revisit |
| OpenSLO files | RO-008 (partly) | No stability statement; the SLO table and `k2e slo report` suffice |
| Formal incident roles; third-party status page | RO-018, RO-019, RO-060 (unconfirmed) | One operator, and RO-019 allows combined roles; `/v1/status` and the status page exist |
| Postgres WAL archiving and point-in-time recovery | RO-041, RO-042 | The registry changes slowly; ADR 0019 accepts a 24-hour RPO and lost check results are re-run |
| Chaos experiments in CI | RO-037 | The scripted game days in M11.1 give most of the value at this scale |
| Separate production or operational readiness review | RO-045 to RO-047 | Gates are our readiness review; M10 and M11 done-criteria cover failover, monitoring, security and rollout |
| Prometheus Pushgateway | RO-031 | OTLP push to the collector already handles short-lived jobs |
| Separate cosign signing; SLSA Build L3 | DS-011, DS-008 | GitHub attestations already sign through Sigstore (G-26); L3 adds an isolated reusable build workflow with little benefit before there are outside consumers |
| Checkov or another IaC scanner; dbt slim CI | DS-035, DS-041 (partly), DS-049 (partly) | Plan-policy tests (M1.7, M10.2) check the rules that matter; the dbt project is small enough to build fully on fixtures |
| PR-size and branch-age gates; a DORA dashboard | DS-001, DS-003, DS-004 | One task, one PR (PLAN) and `/retro` measures (PRs merged, rework, escaped defects) already track batch size and instability; a size gate would block fixture and generated-file PRs |
| REUSE headers; NIST SSDF mapping | DS-054, DS-021 (partly) | Per-source `ATTRIBUTION.md` and the M11.4 licence review cover mixed licences; an SSDF mapping has no reader. Reconsider REUSE if the repo goes public |
| Metadata platform with glossary terms (DataHub, OpenMetadata) | DE-035, DE-036 (partly) | The catalog is generated from contracts; a metadata platform is a new runtime component |
| ECS Fargate | RO-053 | ADR 0012 evaluates one EC2 host first |

## 5. Conflicts with existing owner decisions

Flagged, not resolved.

- **O9 (repo private until M11).**
  - G-23: `uvx k2e-mcp` (DESIGN 10.2) needs a PyPI release, which publishes the MCP package's source before the visibility decision. The gap moves the release to M11; the owner could instead approve an earlier release of that package alone.
  - G-24, G-25: community files, Scorecard, the badge, and free CodeQL, dependency review and push protection (DS-026) only pay off, or are only free, on a public repo. They wait for M11.5.
  - G-02: rulesets on a private repo depend on the GitHub plan (DS-024); enforcing review before M11 may need a paid plan or the deny-rule fallback.
  - G-26: artifact attestations on a private repo were not checked and may depend on plan.
- **O1 (gates, not dates).** G-15 adds a stop condition: milestone work pauses while an error budget is spent. It adds no dates.
- **O8 (always-on capture through a scheduled GitHub Action).** Unchanged, but G-01 lets `k2e land` refuse a source and G-06 narrows the capture role's trust. A wrong `sub` stops capture, the costliest failure O8 guards against, so G-06 must be proven with a dispatched run.
- **O11 (local MCP, not hosted).** No gap proposes hosting. FRED's hosted connector (UX-007) is the comparison reviewers will draw; it stays under section 4.
- **M9 scope (decision brief section 4: OECD, IMF and BIS through YAML only).** If G-01 finds that IMF terms forbid automated access without permission (UX-014), the scale-out proof must swap IMF for another SDMX publisher or wait for permission.
- **Not owner decisions, but accepted ADRs or owner-controlled rules a fix would amend:** ADR 0006 (G-33); ADR 0009, brief item A8 and CLAUDE.md rule 10's label list (G-27); ADR 0011 (G-16); CLAUDE.md "Ask before anything touching AWS" and the runbooks README rule against AWS runs without approval (G-10 scheduled drill, G-22 read-only plan role: each needs one standing approval); CLAUDE.md itself (G-02, G-03 add a merge policy and a rule-to-check table).

## 6. Claims the lead must re-verify before adoption

Most load-bearing first. Each line gives the claim, the gap it carries and what to check.

1. UX-014 (G-01): IMF terms on automated download and reuse, and whether a permission route exists.
2. UX-012 (G-01): OECD's 60-per-hour limit; marked partly because the OECD pages returned 403.
3. RO-043 (G-04): two catalogs on one `metadata.json`; also whether Lakekeeper can register a table read-only.
4. DS-024 (G-02): ruleset availability for a private repo on the owner's GitHub plan.
5. DS-017 (G-02): bot reviews do not count; confirm how a bot-authored PR with an owner approval scores.
6. DS-050 (G-03): current Claude Code hook and deny-rule syntax.
7. DS-039 (G-06): the subject claim format issued to a repo created after 2026-07-15.
8. RO-058 (G-05): RFC 6585 wording that caches must not store 429.
9. DS-016 (G-07): Scorecard Token-Permissions and Dangerous-Workflow definitions.
10. DS-029 (G-08): `uv sync --locked` behaviour.
11. DS-032 (G-08): pnpm `minimumReleaseAge` and `strictDepBuilds` defaults in the pinned pnpm version.
12. DS-028 (G-08): what `config:best-practices` contains today.
13. DS-030 (G-08): pip-audit input formats (`uv.lock` is not listed); with DS-014, whether grype reads `uv.lock`.
14. RO-044 (G-09): orphan-removal retention guidance and the Iceberg default.
15. RO-036 (G-10): restore-testing practice and the "assuming a backup exists" anti-pattern.
16. RO-055 (G-12): CloudFront flat-rate plan terms, which the source warns may change.
17. RO-004 (G-20): the burn-rate table, and how it scales to a 95% latency ratio.
18. RO-006 (G-15): the example error budget policy.
19. RO-020 (G-13): severity guidance.
20. RO-028 (G-27): Python OTel logs SDK maturity.
21. DE-014 (G-11): FRED `output_type` meanings.
22. UX-023 (G-16): RFC 9745 header format.
23. UX-039 (G-18): `outputSchema` and `structuredContent` rules in MCP revision 2026-07-28.
24. DS-008 (G-26): attestations give SLSA Build L2; availability on private repos.
25. DE-001 (G-33): ODCS v3.2.0 is current (the release page shows no year).

Facts used above that no claim covers, so they need new research before adoption: the header CloudFront uses to forward the viewer address (G-05); that GitHub blocks authors approving their own PRs (G-02); host metrics in the pinned OTel collector build (G-21); release-please section configuration for Keep a Changelog groups (G-28).

## 7. Suggested approval bundles

| Bundle | What the owner gets | Gaps | Cost | Recommendation |
|---|---|---|---|---|
| B1 Enforced review and agent guardrails | Every always-true rule is enforced by CI, rulesets or Claude Code settings, and no agent change reaches `main` without the owner's approval | G-02, G-03, G-07, G-08, G-28 | M | Recommend, in M0 |
| B2 Publisher terms and AWS access | Capture respects each publisher's access terms, and the only AWS write path is locked to this repo's `main` with locked Terraform state | G-01, G-06, G-22 | M | Recommend, before M1 capture starts |
| B3 Data safety in recovery and maintenance | Restores and maintenance cannot corrupt or lose data, restore time is measured against a written target, and pipeline sequences are property-tested | G-04, G-09, G-10, G-32 | M | Recommend |
| B4 Data SLOs, alerting, incidents and cost | SLOs with consequences, actionable alerts that each link a runbook, defined severities, host saturation, standard telemetry and a cost model without surprises | G-12, G-13, G-14, G-15, G-20, G-21, G-27 | M | Recommend |
| B5 Public API contract and ALFRED-style vintage API | An API a FRED or ALFRED user can adopt quickly, with published rate limits and a deprecation policy | G-05, G-11, G-16 | M | Recommend |
| B6 Agent and catalog user experience | Spec-conformant MCP tools, accessible charts, datasets findable in search, readable quality evidence and standard export metadata | G-17, G-18, G-19, G-29, G-30, G-31 | M | Recommend |
| B7 Public release and provenance | A code licence, community files, a Scorecard result, token-free PyPI releases and verifiable build provenance | G-23, G-24, G-25, G-26 | M | Recommend if M11.5 makes the repo public; otherwise only the licence choice and G-26 |
| B8 ODCS-compatible contract export | Each contract also published as a schema-valid ODCS v3.2.0 document for tools that speak the standard | G-33 | M | Recommend at low priority (M8 or later); reject if no consumer is expected |

Order if every recommended bundle is approved:

1. Now, doc-only: G-13, G-15, G-16, G-27, G-28, G-29 (DESIGN, ADR and skill text; no code exists yet to change).
2. M0: B1, plus G-01's contract field and lint rule, so the guardrails and the access-terms gate exist before the first pipeline code.
3. M1, before the first real capture: G-06 and G-22.
4. M2 to M9: G-17 (M2), G-32 (M3), G-09 (M5), G-05, G-11, G-14, G-20 (M7), G-19, G-30, G-31, G-33 (M8), G-18 (M9).
5. M10 and M11: B3's restore items, G-12, G-21, G-26, then B7 after the visibility ADR.

## Appendix: every ranked practice and where it went

| File and rank | Practice (short) | Outcome |
|---|---|---|
| 002 #1 | Revisions with ALFRED vocabulary | Met; vocabulary and payload gaps in G-11 |
| 002 #2 | Two time axes, append-only history | Met (three axes) |
| 002 #3 | Contracts in ODCS | G-33 (export); authoring in ODCS not adopted |
| 002 #4 | Write-audit-publish | Met |
| 002 #5 | Layered quality testing | Met; anomaly monitors not adopted |
| 002 #6 | Idempotent, interval-addressed, thin orchestration | Met |
| 002 #7 | OpenLineage facets | Met; custom facet naming in G-27 |
| 002 #8 | Iceberg maintenance | G-09 |
| 002 #9 | Schema evolution, breaking change is major | Met |
| 002 #10 | Data as a product with trust signals | Met (owner, tags, SLA, status); G-30 |
| 002 #11 | SDMX output | Not adopted; mapping guide in G-11 |
| 002 #12 | Contract changelogs and breaking checks | Met (`k2e contracts diff`); user-facing history in G-16 |
| 002 #13 | Data Docs style reports | G-30 |
| 002 #14 | Data diffing on PRs | Not adopted |
| 003 #1 | Freshness and correctness SLOs, staleness alert | Met; consequences in G-15 |
| 003 #2 | Tested restore against RTO and RPO | Met partly; G-10 |
| 003 #3 | Versioned S3, Object Lock, rehearsed Iceberg recovery | Met; G-04 |
| 003 #4 | PostgreSQL recovery plan | Met (`pg_dump`); WAL archiving not adopted |
| 003 #5 | Cost guardrails | Met partly; G-12 |
| 003 #6 | Public API protection | G-05; WAF not adopted |
| 003 #7 | Standard instrumentation | Met partly; G-27 |
| 003 #8 | Burn-rate alerts, error budget policy | G-20, G-15 |
| 003 #9 | Small-team incident process | G-13; formal roles not adopted |
| 003 #10 | Runbook for every alert | G-14 |
| 003 #11 | Lineage and run telemetry | Met; G-27 |
| 003 #12 | Data observability beyond tests | Met; dynamic monitors not adopted |
| 003 #13 | Operational readiness review | Not adopted (gates) |
| 003 #14 | Game days | Met (M11.1); recurring restore in G-10 |
| 003 #15 | Public status page | Met |
| 003 #16 | OpenSLO | Not adopted |
| 003 #17 | Chaos automation | Not adopted |
| 004 #1 | Ruleset with human review | G-02 |
| 004 #2 | Short branches, small PRs | Met (one task, one PR); size gates not adopted |
| 004 #3 | Hardened Actions | G-07 |
| 004 #4 | Secret scanning, update bot, CodeQL, dependency review | Met partly (gitleaks, Renovate); G-08, G-25 |
| 004 #5 | Locked, audited dependencies | G-08 |
| 004 #6 | Agent guardrails enforced mechanically | G-03, G-02 |
| 004 #7 | Container hygiene | Met |
| 004 #8 | Keyless cloud access | G-06 |
| 004 #9 | Release automation | Met; G-28 |
| 004 #10 | Provenance and SBOM | G-26; cosign and L3 not adopted |
| 004 #11 | Test pyramid | Met; G-32; slim CI not adopted |
| 004 #12 | Terraform practice | G-22; Checkov not adopted |
| 004 #13 | Community health files | G-24 (CODEOWNERS and PR template in G-02) |
| 004 #14 | Scorecard, badge, Baseline | G-25 |
| 004 #15 | API deprecation policy | G-16 |
| 004 #16 | PyPI Trusted Publishing | G-23 |
| 004 #17 | CITATION.cff | G-24 |
| 004 #18 | REUSE | Not adopted |
| 004 #19 | DORA metrics | Not adopted |
| 004 #20 | NIST SSDF mapping | Not adopted |
| 005 #1 | As-of queries first class | Met; G-11 |
| 005 #2 | Licence and attribution per series | Met |
| 005 #3 | OpenAPI, problem details, pagination, caching, rate limits | Met; G-05 |
| 005 #4 | MCP server quality | Met partly; G-18 |
| 005 #5 | Bulk downloads with metadata | Met; G-31 |
| 005 #6 | Accessible, fast UI | Met; G-17 |
| 005 #7 | schema.org and DCAT markup | G-19; DCAT not adopted |
| 005 #8 | Diataxis docs, quickstart, changelog, deprecation | G-29, G-16; tested quickstart met (M11.2) |
| 005 #9 | Versioning and deprecation policy | G-16 |
| 005 #10 | Release calendar and "what changed" | Met (`/v1/releases`); `since` in G-11 |
| 005 #11 | Official clients | Not adopted (ADR 0011) |
| 005 #12 | FAIR self-assessment | G-19 |
| 005 #13 | Repository first impression | G-24 |
| 005 #14 | DOIs | Not adopted |
| 005 #15 | Data Package and Croissant | G-31; Croissant not adopted |
| 005 #16 | SDMX dissemination | Not adopted |
| 005 #17 | Embeds | Not adopted |
| 005 #18 | MCP Registry and hosted endpoint | Not adopted (O11) |
| 005 #19 | Status page and freshness per dataset | Met |
