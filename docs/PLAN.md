# K2 Economics Platform: Implementation Plan

| | |
|---|---|
| Status | Active |
| Date | 4 December 2026 |
| Companion docs | `docs/DESIGN.md`, `docs/adr/`, `CLAUDE.md` |

**Current milestone: M0**

Kick-off (owner decision O26): once owner decisions O15 to O26 and the diagrams are applied and committed as the root commit (O16), run `/work-plan` for M0 and start building the M0 tasks that need nothing from the owner.

## How to use this file

This file turns the design into an ordered list of PR-sized tasks with gates. It is the plan of record: CLAUDE.md workflow step 1 starts here.

- **Lead session.** Read the current milestone. Pick the lowest-numbered task whose dependencies are merged and hand it to an implementer agent with its task text, its test and the rules it cites. Hand the PR to a reviewer agent before asking for human review.
- **One task, one PR.** Each task is one logical change with one Conventional Commit. The named test is written first and fails before the implementation lands (CLAUDE.md rule 2).
- **Human review.** Review time is scarce. Humans read the test, the contract and any ADR first; the reviewer agent checks the rest against the CLAUDE.md definition of done. The owner merges every PR (principle 9).
- **Gates.** A milestone is done when every done-criterion passes on `main`, as recorded by `/gate` (see Records). The gate PR moves the "Current milestone" marker and updates the README status line to name the milestone just passed; from M0 every gate also checks that `test_community_files` and `make repo-check` pass, so the public README stays true.
- **Changing the plan.** Edit this file by PR and say why in the commit message.

**Records.** Each run of a practice writes `docs/<practice>/YYYYMMDD-slug/NNN-slug.md` and appends a line to that practice's `docs/<practice>/LOG.md`. ADRs stay flat as `docs/adr/NNNN-slug.md` (skill `/adr`); runbooks are evergreen `docs/runbooks/NNN-slug.md` (skill `/runbook`). Conventions: `docs/README.md`.

- Before a milestone's first task, the lead expands it into task briefs with `/work-plan`, recorded under `docs/plans/YYYYMMDD-mN-slug/`.
- Spikes run with `/spike`, recorded under `docs/spikes/YYYYMMDD-sN-slug/`; the result decision is an ADR.
- Research tasks run with `/research`, recorded under `docs/research/YYYYMMDD-slug/`.
- A milestone closes with `/gate`, which runs every done-criterion and records the evidence under `docs/gates/YYYYMMDD-mN-slug/`; the gate PR moves the marker. A `/retro` follows, under `docs/retros/YYYYMMDD-mN-slug/`.
- Reviewer agents use `/peer-review`; sessions hand over with `/handoff`; real incidents get a `/postmortem`; proposals needing owner approval (for example a brief P2 amendment) go through `/rfc`.

**Conventions**

- Task ids look like `M2.4`. A task depends on every earlier task in its milestone unless it is marked `[P]`, in which case it lists `Needs:` and can run in parallel with other unblocked tasks.
- Test types: unit, property (hypothesis), golden (recorded payloads, syrupy snapshots), contract, integration (testcontainers or compose), dbt, API, e2e (including Playwright), eval.
- Ids written "O12", "O13" and "O14" are owner decisions recorded in `docs/research/20261204-platform-engineering-best-practices/008-owner-decisions.md`; "O15" to "O26" are owner decisions recorded in `docs/plans/20261204-v1-implementation-plan/002-owner-decisions-kickoff.md`; "O27" to "O30" are owner decisions recorded in `docs/plans/20261204-v1-implementation-plan/003-owner-decisions-m0-plan.md`; "O31" to "O34" in `docs/plans/20261204-v1-implementation-plan/004-owner-decisions-wave-1.md`; "O35" to "O42" in `docs/plans/20261204-v1-implementation-plan/005-owner-decisions-wave-1-review.md`; "O43" and "O44" in `docs/plans/20261204-v1-implementation-plan/006-owner-decisions-wave-2-start.md`; gaps are cited as `research/20261204-platform-engineering-best-practices#G-NN`.
- "Rule N" is CLAUDE.md non-negotiable rule N. "Inv N" is invariant N in DESIGN section 6.5. Ids written "brief O8", "brief T5", "brief Q2", "brief P3", "brief A12" and "brief AM1" cite items of the decision brief and its amendments at `docs/plans/20261204-v1-implementation-plan/001-decision-brief.md`; the same content is recorded in DESIGN.md and ADRs 0013 to 0020. Audit findings are cited only as `audits/YYYYMMDD-slug#ID`, never by a bare id.
- Commands, make targets and tables used here are defined in DESIGN.md (the command table in section 13; tables in sections 6.1 and 11.5). Appendix A lists the task that introduces each.

## 1. Principles of the plan

1. **Gates, not dates (brief O1).** No estimates. A milestone ships when its done-criteria pass. The only durations are the 2-day spike timeboxes.
2. **Protect non-rebuildable state first.** Publishers keep no vintage history, so raw capture (M1) starts as soon as the minimum foundations exist and runs from then on.
3. **Thin vertical slice before breadth.** One dataset end to end (M2) and the gate around it (M3) before more sources, orchestration or products.
4. **Nothing is built before the spike that de-risks it.** Write path, write-audit-publish, the dbt write path, the Airflow footprint and property-testing compiled SQL are settled in M0.
5. **Test first, always.** Temporal logic is proven by property tests against a naive replay oracle, not by examples alone.
6. **Every milestone ends in a runnable demo command** listed in the overview table.
7. **Criteria are checkable now.** No done-criterion waits for a real publisher release or a billing month. Fixture servers, simulated calendars, derived fixtures and cost forecasts stand in.
8. **Small, independently verifiable PRs.** Each task names the test that proves it, so a reviewer can verify it without context from other PRs.
9. **Every change through a pull request (O16, O17).** The documents go to `main` as one root commit, pushed to `origin`. After that, every change goes through a feature branch and a PR: agents create branches, commit, push branches and open PRs; the owner reviews and merges every PR. Agents never merge, never push to `main`, and never change repository settings or visibility. The owner squash-merges every PR; agents never force push, and update a stale branch by merging `main` into it (O30).

## 2. Milestone overview

| Id | Name | Depends on | Demo | ADRs due |
|---|---|---|---|---|
| M0 | Foundations and spikes | none | `make bootstrap && make up && make ci`, then `make repo-check` | 0028 YAML library (M0.0); spike results S1 to S6 as 0029 to 0034 (numbers reserved, section 4); 0003, 0004, 0008, 0016 leave Proposed; 0021 (code licence) already Accepted (O15) |
| M1 | Always-on landing capture | M0.0 to M0.9 only | `uv run k2e landing verify --freshness --integrity` against the capture bucket | None: 0017 (Accepted) is the runner, schedule, Object Lock and landing cost-model decision (brief AM5); a change to it is a new ADR that amends 0017 |
| M2 | First vertical slice: ABS CPI from landing to an as-of API answer and one chart page | M0 | `make e2e`, then an as-of `curl` on `/v1/series/{key}/observations` | Read-model ADR only if `make bench` misses |
| M3 | Quality gate, write-audit-publish, publish ledger, events, corrections | M2 | `make e2e && uv run k2e verify publishes` prints 0 | None expected |
| M4 | RBA adapter and all inputs for the two v1 products; codelists; scaffolder; calendars | M3 | `uv run k2e new dataset ...`, then `make e2e` | None expected |
| M5 | Orchestration: DAG factory, probe sensors, assets from the outbox, maintenance, nightly rebuild check | M4 | `make e2e-airflow` | None expected |
| M6 | Products: real interest rates and labour market pulse | M5 | `uv run k2e downstream run --consumer product:real_rates`, then an as-of query | None expected |
| M7 | Full API, observability backends, lineage, status page | M6 (M7.1 to M7.3 may start after M3) | `make up-obs && make e2e`, then `curl /v1/status` | None expected |
| M8 | Catalog experience and bulk exports | M7 | `make e2e` with Lighthouse and Playwright journeys | XLSX library |
| M9 | Agents and scale-out proof: MCP, OECD, BIS and a third SDMX publisher through YAML only | M7, M4 | MCP client lists tools over stdio; latest eval result committed | One amending 0020 to record the pinned eval model and MCP specification revision |
| M10 | AWS | M8 | Deploy pipeline, then `make restore-drill` | Cost model with the DESIGN section 14 checklist (before any platform Terraform) |
| M11 | Launch hardening and the final fixture re-check | M9, M10 | Quickstart job on a clean runner | None expected |
| v1.1 | `apra_xlsx` adapter, housing affordability, household credit stress | M11 | `make e2e` with four products | XLSX reader only if the M8 library cannot read |

The "Depends on" column as a graph. A solid arrow means the milestone starts after the earlier one passes its gate; the two dashed arrows are the named exceptions.

```mermaid
flowchart LR
  M0["M0 Foundations and spikes"]
  M1["M1 Landing capture"]
  M2["M2 ABS CPI slice"]
  M3["M3 Quality gate and WAP"]
  M4["M4 RBA and v1 inputs"]
  M5["M5 Orchestration"]
  M6["M6 Products"]
  M7["M7 API, observability, status"]
  M8["M8 Catalog and exports"]
  M9["M9 MCP and scale-out"]
  M10["M10 AWS"]
  M11["M11 Launch hardening"]
  V11["v1.1 APRA and two products"]
  M0 -.->|"M0.0 to M0.9 merged"| M1
  M0 --> M2 --> M3 --> M4 --> M5 --> M6 --> M7 --> M8 --> M10
  M3 -.->|"M7.1 to M7.3 may start"| M7
  M7 --> M9
  M4 --> M9
  M9 --> M11
  M10 --> M11
  M11 --> V11
```

## 3. Milestones

### M0: Foundations and spikes

**Goal.** A public repository where every change reaches `main` through a pull request the owner merges (O16, O17), `make ci` mirrors CI, contracts validate and diff, every pipeline step can prove it emits all four signals, the core stack runs, and the five risky technology bets are settled.
**Out of scope.** Any pipeline step, any AWS resource, `web/` (arrives in M2), Airflow in compose (M5; S4 uses a throwaway override). Repository settings are applied by the owner, never by an agent (O13).

1. **M0.0 [P] YAML library ADR.** Needs: nothing. ADR 0028 (number reserved, section 4) chooses the YAML library for contracts and repository tooling, PyYAML with safe loading or ruamel.yaml, judged on YAML 1.1 coercions (an unquoted `NO` region code read as `false`, unquoted dates read as dates). It also states that no code imports the PyYAML that pre-commit and yamllint bring in transitively. Rule 9; the library enters with M0.2 (repository tooling) and M0.5 (the contract loader).
2. **M0.1 [P] Workspace.** Needs: nothing. uv workspace root, `packages/k2e-contracts`, `packages/k2e-cli` (entry point `k2e`), root pnpm workspace (prettier only for now), `.env.example`. Other packages are created by the first task that needs them; `k2e-core` arrives with M1.1. Test first: unit `test_k2e_version_runs`. Rule 8.
3. **M0.2 Make and pre-commit.** Targets `bootstrap`, `lint` (`pre-commit run --all-files`), `test`, `ci` (brief A18). Hooks: ruff, ruff-format, mypy `--strict`, yamllint, prettier, gitleaks, actionlint, commit message lint, and local hooks `adr-lint` (MADR headings and a valid status in every ADR), `workflow-check`, `image-check` and `dependency-adr-check` (DESIGN section 12.4). Hook revisions pinned by commit SHA; `make bootstrap` installs with `uv sync --locked` and `pnpm install --frozen-lockfile` (flags confirmed against the pinned uv and pnpm versions). Check: `make lint` fails on a seeded violation of each hook, passes when removed (`research/20261204-platform-engineering-best-practices#G-03`, `research/20261204-platform-engineering-best-practices#G-07`, `research/20261204-platform-engineering-best-practices#G-08`).
4. **M0.3 CI skeleton.** `.github/workflows/ci.yml` with jobs only where content exists: `clean-checkout`, which runs `make bootstrap && make ci` on a fresh runner (pre-commit, pytest with an 85% coverage floor over `packages/` and `services/`, commit lint, `uv lock --check`), and a scan of the locked Python and pnpm sets (grype if a test shows it reads `uv.lock`, otherwise `pip-audit` on `uv export` output). `codeql.yml`, `dependency-review.yml` (on pull requests, and on push to `main` comparing the commits before and after the push; if the action does not support push events, the task stops and reports) and `scorecard.yml` (weekly and on push to `main`, results published, README badge). Every workflow starts with `permissions: contents: read`; actions pinned by SHA. Renovate extends `config:best-practices` with `minimumReleaseAge: "14 days"` and no automerge of majors; pnpm sets `minimumReleaseAge` and `strictDepBuilds` (DESIGN section 12.5). Later tasks add jobs when they add content. Check: `clean-checkout` fails on a throwaway branch below the coverage floor; `workflow-check` fails on a seeded workflow without top-level `permissions` (`research/20261204-platform-engineering-best-practices#G-07`, `research/20261204-platform-engineering-best-practices#G-08`, `research/20261204-platform-engineering-best-practices#G-25`).
5. **M0.3b [P] Review enforcement and agent guardrails.** Needs: M0.1. `.github/CODEOWNERS` (owner on every path; `contracts/`, `transforms/macros/temporal/`, `infra/`, `.github/`, `docs/adr/` named), `.github/pull_request_template.md` carrying the CLAUDE.md definition of done, and `.claude/settings.json` deny rules (push to `main`, `gh pr merge`, `git push --force`, `terraform apply`, AWS write commands, repository settings and visibility changes, writes under `build/`). Agents create feature branches, commit, push branches and open PRs; the owner merges (O17). Until the bot identity exists (open item 9, M11.6), agents push as the owner's account and the ruleset's approval rules stay off (O19, ADR 0022 interim state). Test first: unit `test_claude_settings_deny` (every deny rule listed in DESIGN section 12.4 is present) and `test_rule_check_table` (every CLAUDE.md numbered rule and "Ask before" item has a row in the DESIGN section 12.4 table). ADR 0022 (`research/20261204-platform-engineering-best-practices#G-02`, `research/20261204-platform-engineering-best-practices#G-03`).
6. **M0.3c [P] Public repository files and owner checklist.** Needs: nothing. `LICENSE` (Apache-2.0, ADR 0021, Accepted by O15), `SECURITY.md` (GitHub private vulnerability reporting, no mailbox and no email address; O20), `CONTRIBUTING.md` (points to CLAUDE.md and this plan), `CODE_OF_CONDUCT.md`, `.github/ISSUE_TEMPLATE/`, `CITATION.cff`, and a README with purpose, status, badges, architecture diagram and a quickstart placeholder. Owner checklist runbook `docs/runbooks/NNN-repository-settings.md`, completing the minimal ruleset the owner applies at once (require a pull request, block force pushes, restrict deletions; O29): visibility public, the ruleset on `main` (required checks, linear history, no force push or deletion; the two approval rules, one CODEOWNERS approval and approval from someone other than the last pusher, stay off until the bot identity exists, O19), squash merge as the only merge method (O30), private vulnerability reporting, secret scanning with push protection, CodeQL through the advanced setup (`codeql.yml`) with default setup off, dependency review, Actions limited to pinned actions, and the Renovate GitHub App installed. Each required check is added only after its job's first green run, so no PR waits on a check that never reports. Test first: unit `test_community_files` (files exist; README links LICENSE, CONTRIBUTING.md and SECURITY.md). ADRs 0021, 0027 (`research/20261204-platform-engineering-best-practices#G-24`, `research/20261204-platform-engineering-best-practices#G-25`).
7. **M0.3d [P] `make repo-check`.** Needs: M0.2, M0.3c. `make repo-check` verifies each item of the M0.3c checklist read-only through `gh api`; until M11.6 it expects the approval rules off and reports them as the O19 interim state rather than failing. Test first: unit `test_repo_check` (recorded `gh api` responses; fails on each missing setting; passes with the approval rules off in the interim state). ADR 0022 (`research/20261204-platform-engineering-best-practices#G-25`).
8. **M0.4 [P] Contract models.** Needs: M0.1. Pydantic v2 models for `Source`, `Dataset`, `Codelist`, `Product`, `Calendar` in `k2e-contracts`, with brief fields: `Source.licence {id, url, confirmed, confirmed_on, evidence, redistribution}` (brief A9; `redistribution` is `permitted` or `not_permitted`, so the fixture precondition is machine-checkable, DESIGN section 5.2); `Source.access_terms {automated_access, max_requests_per_hour, evidence, confirmed_on}` (DESIGN section 5.2, `research/20261204-platform-engineering-best-practices#G-01`); Dataset `licence_override`, `third_party_content`, `ingest.completeness` and scope (brief T7), key dimension order (brief T13), `period_anchor`, `fiscal_year_start` (brief T12), `series_aliases` (brief P5), value bounds (brief T1), `serving.public`; Product inputs as `{as}.{alias}`, alignment (brief P3), outputs with id, unit, scale and description (brief P4, DESIGN section 9.1). JSON Schema exported to `contracts/schema/` and committed with a generated marker (DESIGN section 5.6). Test first: unit, one valid and one invalid example per kind. Rule 1.
9. **M0.5 [P] `k2e contracts lint`.** Needs: M0.0, M0.4. Schema validation plus cross-contract rules: references resolve, aliases unique, licence gate (`serving.public: true` needs a confirmed source licence and `third_party_content: false`), RBA statistical data uses `RBA-Financial-Data`, every source has `access_terms.automated_access: permitted` with evidence and `confirmed_on`, `politeness` stays within `max_requests_per_hour`, each calendar's id is a source id and its entries name only declared datasets of that source, each with an IANA timezone (DESIGN section 5.5). The other lint rules of DESIGN section 5.6 arrive with their first consumer: an incremental dataset declares `completeness: partial` (M4.4); input and output units match, splices are contiguous, no product depends on a product, and a public product needs every input dataset to pass the licence gate (M6.1). Test first: contract, one file per rule in `tests/contracts/invalid/` asserting its error code. Rule 11.
10. **M0.6 [P] Compiler skeleton and `k2e contracts diff`.** Needs: M0.3, M0.5. `k2e contracts build` loads and resolves all contracts and writes `build/` with a manifest; generators arrive with their first consumer. `k2e contracts diff --base <ref>` classifies major, minor and patch (any change to key dimensions, their order or codes is major, brief T13; for a `Source`, a change to `archetype`, `licence.id`, `licence.redistribution`, `access_terms.automated_access` or `access_terms.max_requests_per_hour` is major, a change to documentation fields (`confirmed_on` and `evidence` in `licence` and `access_terms` included) is patch and anything else is minor, DESIGN section 5.7) and fails when the bump is too low. CI job `contracts` runs lint, build and diff against `origin/main`, and fails if a committed generated file differs after the build. Test first: unit, table-driven classification cases. The seeded under-bumped contract of the done-criteria runs at the gate, on a throwaway branch, once M0.9 has put a contract on `main`.
11. **M0.7 [P] Observability baseline.** Needs: M0.1. `packages/k2e-observability` (structlog with bound `run_id`, `dataset_id`, `vintage_id`; OTel SDK traces and metrics, pushed through OTLP only when an endpoint is configured and otherwise written to the console, as the observability track in section 4 says; labels on `k2e_*` metrics limited to `dataset_id`, `source`, `stage`, `severity`, and every other step metric named `k2e_*` unless an OpenTelemetry instrumentation meter records it) and `packages/k2e-lineage` (each OpenLineage event appended as one JSON line to `K2E_LINEAGE_FILE`, without the OpenLineage client, so no ambient configuration applies). Pytest helper `assert_emits_signals(step)` asserts a log, a span, a metric and a lineage event with correlated ids. Test first: unit, the helper passes for a sample step, fails when any signal is missing, and a disallowed metric label raises. brief A8, rule 10.
12. **M0.8 [P] Fixture tooling and hygiene.** Needs: M0.1 for `k2e fixtures record`, which refuses to record until the precondition below is in place; `test_fixture_hygiene` also needs M0.4 and M0.5, because the precondition reads `Source` contracts through the M0.5 loader. `k2e fixtures record <source> <url> --name <name>` trims by request parameters (key filter, `lastNObservations`, period window) where the API allows, else by a recorded row filter; scrubs response headers to an allowlist; writes the bytes plus a sidecar (request, kept headers, trim). Synthetic fixtures (O24) are hand-made files with the publisher's real structure and made-up values; their sidecar has `synthetic: true` and names the published documentation they were built from (DESIGN section 12.5). Test first: unit for the scrubber; contract `test_fixture_hygiene` (allowlisted headers only, `ATTRIBUTION.md` per source, no file over 1 MB unless its sidecar says why, and the fixture precondition: a fixture without `synthetic: true` is real bytes, allowed only when its `Source` contract records a confirmed licence that permits redistribution (`licence.redistribution: permitted`) and confirmed access terms; a synthetic fixture's sidecar names its structure source; RBA `ATTRIBUTION.md` carries the attribution and no-endorsement notice). O13 (replaces brief O9), O24, rules 7 and 12.
13. **M0.9 [P] Golden fixtures.** Needs: M0.5, M0.8; the third publisher's synthetic fixture also needs M0.10b. First, Source contracts `abs` and `rba` with a confirmed licence and confirmed access terms, read by a person from each publisher's pages (fixture precondition, DESIGN section 12.5). Nothing is requested from a publisher and no real bytes are recorded, even locally, before its `Source` contract records those confirmations (DESIGN section 15); real bytes are never pushed to any branch before then, because pushing to this public repository publishes them. Then record ABS `CPI` 2.0.0 (data and structure), `CPI_Q` 1.0.0, `CPI_M` 1.2.0 (data and structure, for the drift test), Labour Force, Job Vacancies and WPI slices; RBA tables F1 and F2 (CSV, no table with third-party content). For OECD, BIS and the third SDMX publisher chosen in M0.10b, one synthetic dataflow fixture each (data and structure), built from the publisher's published documentation of the format and from the SDMX standard itself, not from a fetched structure message unless that publisher's licence permits redistribution, with `synthetic: true` in the sidecar; they do not wait for licence or access terms (O24), and their `Source` contracts are written when M9.4 onboards them. Record the format actually served; do not assume SDMX 2.1. Check: `test_fixture_hygiene` passes.
14. **M0.10 [P] Archive-availability research.** Needs: nothing. With `/research`: for every v1 and v1.1 input, find usable past vintages (for example ABS previous-release spreadsheets) with licence and evidence. Record under `docs/research/YYYYMMDD-archive-availability/` with a yes or no per dataset. Feeds brief A14 and open item 2.
15. **M0.10b [P] Third SDMX publisher.** Needs: nothing. With `/research`, recorded under `docs/research/YYYYMMDD-third-sdmx-publisher/`: choose the third SDMX publisher for M9, ECB or Eurostat (O23), whose licence permits redistribution and whose terms permit automated access, with evidence for both. Its synthetic fixture is built in M0.9; its `Source` contract is written when M9.4 onboards it, because lint needs access terms confirmed by a person (O24, `research/20261204-platform-engineering-best-practices#G-01`).
16. **M0.11 [P] Sizing table.** Needs: nothing. With `/research`, recorded under `docs/research/YYYYMMDD-sizing/`: per input dataset, series count, rows per full payload, vintages per year, projected change-only rows after five years, and the method. Built from published documentation and the synthetic fixtures: no request goes to a publisher before its `Source` contract records confirmed access terms (M0.9), and a figure that needs a full payload is marked as an estimate until then. Feeds S1 partitioning and the M2 benchmark.
17. **M0.12 [P] Compose core stack.** Needs: M0.2, and ADR 0034 Accepted (M0.18). `ops/compose/compose.yaml`: Postgres 16 (databases `k2e`, `lakekeeper`), the S3 stand-in of ADR 0034, Lakekeeper; images pinned by digest, non-root, healthchecks; `make up`, `make down`. Test first: integration `test_core_stack_healthy`. Rule 12.
Spikes M0.13 to M0.18 run with `/spike`, are recorded under `docs/spikes/YYYYMMDD-sN-slug/`, keep only their exit-criteria script (`spikes/YYYYMMDD-sN-slug/`) in the repo, and end in a result ADR written with `/adr` under its reserved number (section 4). M0.12 and the spikes S1 to S4 and S6 need Docker on the machine the agent runs on; S6 runs on its own throwaway stack.

18. **M0.13 [P] Spike S1, write path.** Needs: M0.11, M0.12. Timebox 2 days. Exit: `spikes/YYYYMMDD-s1-slug/run.py` creates a partitioned, sorted table with PyIceberg in Lakekeeper on the S3 stand-in of ADR 0034, appends twice with `k2e.*` snapshot summary properties, reads both snapshots through DuckDB attached to the REST catalog (by snapshot id and by timestamp) and asserts equality with the Arrow input and the summary round-trip. Result ADR.
19. **M0.14 [P] Spike S2, write-audit-publish.** Needs: M0.13. Timebox 2 days. Exit: script writes to a branch, reads the audit snapshot from DuckDB by snapshot id, fast-forwards `main`, records what happens when another commit lands on `main` first, and exercises Lakekeeper ref support. Fallback: no branches; rows land on `main` but stay invisible until their ledger row is appended, which is the publish act either way (brief AM1). Result ADR.
20. **M0.15 [P] Spike S3, dbt write path.** Needs: M0.13. Timebox 2 days. Exit: a dbt-duckdb 1.11 model reads an Iceberg table and stages rows to Parquet, and a prototype `k2e publish` commits them with PyIceberg; as evidence only, the same task is attempted with dbt v2 catalogs, confined to the spike sandbox. Result ADR; with S5, decides whether 0016 leaves Proposed (brief AM6).
21. **M0.16 [P] Spike S4, Airflow footprint.** Needs: M0.12, M0.13. Timebox 2 days. Exit: core stack plus Airflow 3.4 (api-server, scheduler, dag-processor, LocalExecutor, no triggerer because v1 has no deferrable sensors) runs a DAG doing the S1 append and read; `spikes/YYYYMMDD-s4-slug/measure.sh` samples `docker stats` and reports peak memory under 4 GB. This evidence is enough to accept ADR 0003; `make e2e` has no content yet, so M5 re-measures and a failure there reopens 0003. Result ADR.
22. **M0.17 [P] Spike S5, property-testing compiled dbt SQL.** Needs: nothing; spike code has its own environment. Timebox 2 days. Exit: a prototype `as_of` macro compiled by dbt and run by hypothesis on in-memory DuckDB matches a naive Python replay over at least 200 examples in under 60 seconds on a CI runner. The runner is `.github/workflows/spikes.yml`, triggered only by changes to the S5 spike directory and by `workflow_dispatch`, and removed after the M0 gate. Result ADR fixes example counts for PR and nightly profiles.
23. **M0.18 [P] Spike S6, S3 stand-in tournament.** Needs: nothing; its own throwaway stack, before M0.12 exists. Timebox 2 days. Exit: one unchanged script, `spikes/YYYYMMDD-s6-slug/run.py`, run against each candidate store on a spike-local stack (candidate, Postgres, Lakekeeper; images pinned by digest), creates a Lakekeeper warehouse with vended credentials, writes with PyIceberg, creates branch `audit` and moves `main` to it, reads the rows back with DuckDB, and checks conditional puts, versioning and Object Lock directly against the store; each image's digest, non-root user, health endpoint, arm64 availability and peak memory are recorded; the real-S3-only option is assessed on paper with no AWS resource (O37). Result ADR 0034, which the owner accepts before M0.12.

**Task dependencies.** Arrows follow the Conventions rule: a task without [P] depends on every earlier task in the milestone (drawn with the fewest arrows that imply it), and a [P] task depends only on its `Needs:`. The foundation tasks:

```mermaid
flowchart LR
  T00["M0.0 YAML library ADR [P]"]
  T01["M0.1 Workspace [P]"]
  T02["M0.2 Make and pre-commit"]
  T03["M0.3 CI skeleton"]
  T03b["M0.3b Review enforcement [P]"]
  T03c["M0.3c Public repository files [P]"]
  T03d["M0.3d make repo-check [P]"]
  T04["M0.4 Contract models [P]"]
  T05["M0.5 contracts lint [P]"]
  T06["M0.6 Compiler skeleton and diff [P]"]
  T07["M0.7 Observability baseline [P]"]
  T08["M0.8 Fixture tooling [P]"]
  T09["M0.9 Golden fixtures [P]"]
  T10["M0.10 Archive research [P]"]
  T10b["M0.10b Third SDMX publisher [P]"]
  T11["M0.11 Sizing table [P]"]
  T12["M0.12 Compose core stack [P]"]
  M1["M1 may start"]
  T00 --> T02
  T01 --> T02 --> T03 --> T06
  T01 --> T03b
  T03c --> T03d
  T02 --> T03d
  T00 --> T05
  T01 --> T04 --> T05 --> T06
  T01 --> T07
  T01 -->|"recorder"| T08
  T05 -->|"hygiene test"| T08
  T08 --> T09
  T10b -->|"third publisher fixture"| T09
  T02 --> T12
  T03b -.-> M1
  T03d -.-> M1
  T06 -.-> M1
  T07 -.-> M1
  T09 -.-> M1
```

M0.0, M0.1, M0.3c, M0.10, M0.10b, M0.11, M0.17 and M0.18 need nothing. The spikes, and the Proposed ADR each one decides (DESIGN section 4):

```mermaid
flowchart LR
  T11["M0.11 Sizing table"]
  T12["M0.12 Compose core stack"]
  S1["M0.13 S1 write path [P]"]
  S2["M0.14 S2 write-audit-publish [P]"]
  S3["M0.15 S3 dbt write path [P]"]
  S4["M0.16 S4 Airflow footprint [P]"]
  S5["M0.17 S5 property-testing compiled SQL [P]"]
  S6["M0.18 S6 S3 stand-in tournament [P]"]
  A34["ADR 0034 Local object store"]
  A3["ADR 0003 Airflow"]
  A4["ADR 0004 Iceberg, Lakekeeper, DuckDB"]
  A8["ADR 0008 Quality and WAP"]
  A16["ADR 0016 dbt owns silver and gold"]
  S6 -.->|"decides"| A34
  A34 -->|"Accepted before"| T12
  T11 --> S1
  T12 --> S1
  S1 --> S2
  S1 --> S3
  S1 --> S4
  S1 -.->|"decides"| A4
  S2 -.->|"decides"| A4
  S2 -.->|"decides"| A8
  S3 -.->|"decides"| A16
  S5 -.->|"decides"| A16
  S4 -.->|"decides"| A3
```

**Done-criteria**

- [ ] CI job `clean-checkout` runs `make bootstrap && make ci` on a fresh runner and passes.
- [ ] `pytest tests/contracts` passes: every file in `tests/contracts/invalid/` fails lint with its expected error, including the licence gate.
- [ ] Diff classification tests pass, and the `contracts` job fails on a seeded under-bumped contract (run at the gate on a throwaway branch, after M0.9).
- [ ] `assert_emits_signals` unit tests pass.
- [ ] `make up && pytest tests/integration/test_core_stack_healthy.py` passes.
- [ ] `test_fixture_hygiene` passes, including the precondition, for every committed fixture; real ABS and RBA fixtures exist; OECD, BIS and third-publisher fixtures exist, synthetic (`synthetic: true`) unless the publisher's licence is confirmed to permit redistribution (O24).
- [ ] `make lint` fails on a seeded violation of `workflow-check`, `image-check` and `dependency-adr-check`; `test_claude_settings_deny` and `test_rule_check_table` pass.
- [ ] `test_community_files` and `test_repo_check` pass, and `make repo-check` exits 0 against the repository once the owner has applied the checklist, with the approval rules off as the O19 interim state.
- [ ] CodeQL, dependency review and Scorecard workflows succeed on `main` (`gh run list --workflow <file> --branch main --limit 1`), and the Scorecard badge is in the README.
- [ ] `LICENSE` holds the Apache-2.0 text of ADR 0021 (Accepted, O15).
- [ ] the exit-criteria script in each `spikes/YYYYMMDD-sN-slug/` exits 0 for S1 to S5, or the result ADR records the adopted fallback; each spike has a record under `docs/spikes/`; result ADRs Accepted; 0003 (S4), 0004 (S1, S2), 0008 (S2) and 0016 (S3, S5) are Accepted or Amended.
- [ ] Archive-availability, sizing and third-SDMX-publisher records merged under `docs/research/`.

**Risks and fallbacks.** S1: if DuckDB cannot read through Lakekeeper, read an Arrow scan from PyIceberg into DuckDB, or use the PyIceberg SQL catalog; amend 0004. S2: fallback is ledger-gated visibility, a small change because brief AM1 already makes the ledger append the publish. S3: if it fails, the spike record says so and the owner decides, for example to revisit ADR 0016 (one option: `k2e` exports the needed snapshot to Parquet for dbt); dbt writing Iceberg, through dbt v2 catalogs or otherwise, would break rule 13 and is not a fallback agents may adopt, whatever the spike's sandbox comparison shows. S4: over 4 GB returns ADR 0003 to review before M5, with the options it lists (a smaller Airflow deployment, a revised memory target, or Dagster); `make e2e` runs on the core profile, which has no Airflow, either way (rule 4). S5: too slow means compile once per session, fewer examples on PRs, full count nightly. Repository settings not yet applied by the owner: `make repo-check` fails and the gate waits; the deny rules still stop agents pushing to `main`. A publisher's licence cannot be confirmed: its fixtures are synthetic (O24), so nothing waits.

### M1: Always-on landing capture

**Goal.** Raw payloads for every v1 input, every v1.1 ABS and RBA input, and APRA's monthly ADI statistics workbooks (stored, not served; O14) are captured on a schedule into a versioned, Object-Locked S3 bucket, within each publisher's recorded access terms, with an alert when capture stops (brief O8).
**Starts when** M0.0 to M0.9 are merged (YAML library ADR, scaffold, make, CI, review enforcement, public repository files, repository check, contract models, lint, diff, observability baseline, fixtures). It does not wait for compose or the spikes; integration tests use a MinIO testcontainer.
**Out of scope.** Postgres, parsing, Iceberg, calendars (manifests record no calendar entry until M4), any AWS resource beyond the landing bucket, its alarm and its roles.

1. **M1.1 Ids and manifest.** `k2e-core`: settings (pydantic-settings), `payload_id` (SHA-256 of raw bytes), `fetch_id` and `run_id` as UUIDv7 (DESIGN section 6.2), landing key `landing/{source}/{dataset}/{sha256}.{ext}`, `FetchManifest` with the brief T8 fields plus `run_id` (brief AM3). Test first: unit and property (key builder deterministic; manifest serialises canonically and round-trips).
2. **M1.2 [P] Fixture server.** Needs: M0.9. `tests/fixture_server/` on stdlib `http.server`: serves golden and derived fixtures with configurable headers, latency, failures and an injectable clock. Test first: unit.
3. **M1.3 Fetch side of archetypes.** `packages/k2e-adapters`: `sdmx` data and structure requests and `rba_table` file fetch, and a plain file fetch for APRA workbooks (no parsing until v1.1), built from contracts; timeouts, bounded retries with backoff and jitter, per-source rate limit never above `access_terms.max_requests_per_hour`, a User-Agent that names the project and carries the repository URL, with no email address (O20). Structure messages are fetched and landed like data. Test first: integration against the fixture server.
4. **M1.4 Landing store.** `packages/k2e-storage`: put-if-absent blob write; one manifest object per fetch at `landing/{source}/{dataset}/fetches/{yyyy}/{mm}/{fetch_id}.json`, `{yyyy}/{mm}` being the UTC month of `received_at` (brief AM3, DESIGN section 7.3), never overwritten. Test first: integration on MinIO with versioning and Object Lock: identical bytes twice give one blob and two manifests; a manifest overwrite is refused.
5. **M1.5 `k2e land`.** `k2e land <dataset>` and `k2e land --due` do fetch, landing write and manifest only, with no Postgres (brief A16); `--due` selects datasets as in DESIGN section 7.4, listing only the current and previous month's fetch-log prefixes. `k2e landing verify --freshness` checks the newest manifest per dataset is younger than twice its fallback poll interval; `--freshness` lists only the current and previous month's prefixes, like `--due`. `--integrity` checks every manifest's blob exists and hashes to its key. `k2e land` refuses a source whose access terms are not confirmed as `permitted`. Test first: integration (fixture server and MinIO), unit for `--due` selection and freshness with a simulated clock, unit `test_land_refuses_unconfirmed_access_terms`, `assert_emits_signals` for land.
6. **M1.6 [P] Capture contracts.** Needs: M0.5. Access terms recorded before any capture: Source `abs` (CC-BY-4.0) and `rba` (`RBA-Financial-Data`) from M0.9, with their access terms re-read and `confirmed_on` updated (a patch change, DESIGN section 5.7), and a new Source `apra` (CC-BY-4.0 with evidence) whose access terms are recorded first (O14); Dataset contracts for the capture list (the v1 datasets in DESIGN section 9.2 except `abs.building_approvals`, plus the v1.1 ABS and RBA inputs and the APRA monthly ADI statistics workbooks on archetype `apra_xlsx`, fetch only) with `ingest`, declared scope and a fallback poll, `serving.public: false`. Test first: contract (lint and diff pass, including the access-terms rule) (`research/20261204-platform-engineering-best-practices#G-01`).
7. **M1.7 [P] Landing bucket Terraform.** Needs: nothing in M1. `infra/terraform/landing/` with its own state in an S3 backend with locking (state bucket created once by the owner): versioning, Object Lock (mode and retention per ADR 0017), public access block, encryption, `prevent_destroy`; GitHub OIDC role allowed only to put and list under `landing/`, trusting only `main` of this repository with `aud` `sts.amazonaws.com` and the subject format GitHub actually issues (recorded from the M1.8 dispatched run); read-only operator role; a read-only plan role for `terraform-plan.yml` (pre-approved, O21), which posts the plan summary on every PR touching `infra/`; CloudWatch alarm when the daily object count stops rising for 2 days, to SNS email. ADR 0017 is this bucket's cost model, so this Terraform may precede the M10 cost-model ADR (brief AM5). The owner runs `terraform apply` (CLAUDE.md "Ask before"). Test first: unit `test_landing_plan_policy` over `terraform show -json`, failing on a wildcard `sub`, a missing `aud`, or any write action on the plan role (`research/20261204-platform-engineering-best-practices#G-06`, `research/20261204-platform-engineering-best-practices#G-22`).
8. **M1.8 Capture workflows.** `.github/workflows/capture.yml` runs `uv run k2e land --due` hourly with the OIDC role and a concurrency group (DESIGN section 7.4, ADR 0017). `capture-watchdog.yml` runs `k2e landing verify --freshness` on its own schedule and on failure opens a GitHub issue labelled `capture-gap` (no Postgres). Failed runs notify the owner. Telemetry uses console and file exporters (no backend yet). Each workflow keeps `permissions: contents: read` at the top, and only the capture job adds `id-token: write`. The subject claim of the first dispatched capture run is recorded in the M1.7 trust policy. Check: actionlint; `workflow-check`; one `workflow_dispatch` run of each.
9. **M1.9 Restore test and runbooks.** Integration test: a deleted or overwritten object on MinIO is recovered from its prior version. `ops/scripts/landing-restore-drill.sh` copies the real bucket to a scratch MinIO and runs `k2e landing verify --integrity`. Runbooks capture gap and landing restore (`docs/runbooks/NNN-capture-gap.md`, `docs/runbooks/NNN-landing-restore.md`). ADR 0017's landing cost model is checked against the applied bucket; a material difference is recorded in a new ADR that amends 0017.

**Done-criteria**

- [ ] `pytest tests/integration/test_land.py` passes: re-landing identical bytes adds a manifest and no blob; manifest overwrite refused.
- [ ] `assert_emits_signals` passes for `k2e land`.
- [ ] `test_landing_plan_policy` passes; `terraform plan` in `infra/terraform/landing` shows no changes after apply; a PR touching `infra/terraform/landing` shows the `terraform-plan` check with a posted plan (`gh pr checks`); a second concurrent `terraform plan` fails to acquire the state lock.
- [ ] The dispatched capture run succeeds with a trust policy whose `sub` equals the recorded issued subject (`gh run list --workflow capture.yml --event workflow_dispatch --limit 1`).
- [ ] `test_land_refuses_unconfirmed_access_terms` passes, and `k2e contracts lint` passes with confirmed access terms for `abs`, `rba` and `apra`.
- [ ] After one dispatched capture run, `k2e landing verify --freshness --integrity` exits 0 against the real bucket for every dataset in the capture list.
- [ ] The watchdog, dispatched against a test prefix with stale manifests, fails (`gh run view`) and opens a `capture-gap` issue (`gh issue list --label capture-gap`); forcing the backstop alarm with `aws cloudwatch set-alarm-state` shows a successful action in `describe-alarm-history`.
- [ ] The restore integration test passes and `landing-restore-drill.sh` exits 0 against the real bucket.
- [ ] ADR 0017's landing cost model is checked against the applied bucket, and any material difference is recorded in an ADR that amends 0017.

**Risks and fallbacks.** GitHub cron delays or skips runs: the watchdog and the AWS-side alarm catch gaps; if gaps exceed the fallback poll interval, the owner may move capture to EventBridge Scheduler through an ADR that amends 0017 (open item 1). A publisher changes format before parsers exist: bytes are kept regardless and M4.9 replays them. GitHub disables scheduled workflows in a public repository after 60 days without activity, which also stops the watchdog: the landing-bucket CloudWatch alarm, outside GitHub, still fires. The hourly schedule is one line in the workflow, and a change to it is an amendment of 0017.

### M2: First vertical slice: ABS CPI from landing to an as-of API answer and one chart page

**Goal.** ABS CPI flows from landing through bronze and silver to an as-of API answer and one chart page, with invariants 1, 2, 3, 5 and 8 property-tested against a replay oracle and serving latency measured.
**Out of scope.** Quality checks and audit branches, outbox, corrections (M3); calendars (M4); Airflow (M5). M2 publishes go to the local catalog only and are discarded when M3 starts; rebuild from landing makes that free.

1. **M2.1 Canonical forms.** `k2e-core`: series key (brief T13), vintage ID (brief T6), canonical periods (brief T12), Decimal parsing and canonical decimal strings with half-even rounding (brief T11), `row_hash` over a versioned field list (brief T5). Test first: property (series key round-trips and is injective; `1.50` and `1.5` canonicalise equally; a `unit_mult` change with the same base-unit value keeps `row_hash`).
2. **M2.2 [P] Replay oracle.** Needs: M2.1. `k2e-core.temporal.oracle`: naive full-snapshot replay giving `as_of(T, S)`, latest, first release and revision history from an append-only row list and a publish ledger, with row kinds and derived intervals (brief T3, T4). Test first: unit on hand-worked tables.
3. **M2.3 [P] SDMX parse.** Needs: M2.1. `k2e-adapters.sdmx`: pure parse of data and structure messages to Arrow for the ABS fixtures and every committed OECD, BIS and third-publisher fixture, real or synthetic; URL building per Source quirks. Adds `make test-private` (DESIGN section 13) with its first real-payload test: the `sdmx` parse over the ABS payloads captured in the S3 landing bucket since M1, read with the owner's read-only credentials, never in CI on pull requests (O24). Test first: golden, one snapshot per fixture; private, `test_sdmx_parses_captured_abs`. Rules 5, 6, 7.
4. **M2.4 Canonical content hash.** `k2e-core.hashing`: hash of a fetch run's parsed, sorted, normalised bronze rows for its scope, without volatile fields such as `meta.prepared` (brief T8, DESIGN section 7.3). Test first: property (invariant under row order and volatile fields; changes when any value or status changes); golden (two ABS fetches differing only in `meta.prepared` hash equal).
5. **M2.5 Registry and ingest ledger.** `k2e-storage`: database `k2e`, plain SQL migrations applied by `k2e db migrate`, table `ops.ingest_ledger` keyed by (`fetch_id`, `parser_version`, `contract_version`) with states `landed`, `parsed`, `audited`, `published`, `unchanged`, `rejected` (brief AM3). Test first: integration, terminal states (`published`, `unchanged`, `rejected`) are skipped and others resume at the failed stage.
6. **M2.6 Generated bronze and silver.** Compiler emits the pandera bronze schema, dbt `sources.yml` and the incremental-append model for `silver.obs_abs_cpi`. Temporal macros in `transforms/macros/temporal` (change-only selection, derived `vintage_to` and `system_to`, `as_of`, latest, first release, revision history, row-kind filter); the union view `silver.observations` is a DuckDB view generated by the compiler (brief AM7). Test first: property with the S5 harness, compiled SQL against the oracle: `test_inv2_one_current_row`, `test_inv3_as_of_matches_oracle`. brief P7.
7. **M2.7 `k2e publish`.** One function, `publish(dataset_id, staged, kind, vintage_id)`, in `k2e-storage`, behind `k2e publish <id> --run <run_id>`. At this stage it appends the staged rows to `main` (the snapshot summary carries `k2e.publish_id` for forensics only), then appends one row to the Iceberg ledger `ops.publishes`. That ledger append is the publish act; `published_at` is read immediately before the append commits and is the rows' `system_from` (brief AM1, DESIGN section 6.4). M3 inserts the audit branch and checks before the ledger append; the interface does not change. Test first: integration (rows on `main` without a ledger row are invisible; re-running a publish with the same `publish_id` leaves one ledger row; `system_from` equals the ledger commit time).
8. **M2.8 `k2e ingest`.** `k2e ingest <dataset> [--no-fetch]` lands (unless `--no-fetch`), then processes, oldest first, the fetch-log runs later than the dataset's latest run in a terminal state (DESIGN section 7.3): parse and append to `bronze.abs_cpi`, compute the run's canonical hash (a run whose scope, versions and hash equal the dataset's latest published run ends in state `unchanged`; rejected and unpublished runs are never the comparison base; brief AM3, DESIGN section 7.3), run dbt staging, call `k2e publish`. A run forms at most one vintage; `vintage_seq` follows DESIGN section 6.3. `vintage_from` is the exact publisher time if present, else the latest `received_at` of the run's data fetches with precision `observed`; rows in the first vintage that contains their series key have `vintage_origin = backfill` (brief O4). Test first: property `test_inv1_reingest_is_noop`, `test_inv8_published_rows_immutable`, `test_vintage_seq_total_order`; integration, an identical refetch after a rejected run is compared with the latest published run; `assert_emits_signals` for parse, bronze write and publish.
9. **M2.9 `k2e rebuild`.** `k2e rebuild --namespace <ns>` replays landing plus the fetch log into a scratch namespace and compares the rebuild projection (DESIGN section 6.4; retracted facts are not in it) with production; `make rebuild`. Test first: property `test_inv5_rebuild_reproduces_current_slice` over generated payload histories.
10. **M2.10 Derived fixtures, seed and e2e.** `tests/fixtures/derive.py` builds a second CPI vintage from the golden one (revises three values, adds one period) into `tests/fixtures/derived/`; never hand-edited, regenerated and diffed in CI. `make seed` copies golden and derived fixtures into local landing with fetch-log manifests, then runs `k2e ingest --no-fetch` for each dataset (DESIGN section 13); `make e2e` runs seed, API queries and the catalog build. Check: e2e.
11. **M2.11 Observations endpoint.** `services/api`: `GET /v1/series/{key}/observations` with `start`, `end`, `as_of`, `as_of_system`. A date-only `as_of` is end of day Australia/Sydney, echoed in provenance; `as_of` before `history_starts_at` (the series' earliest `vintage_from`, brief AM7) returns an RFC 9457 problem (brief O4); `unit_mult` applied here. Reads views through DuckDB with pinned, pre-installed extensions and auto-install off (brief A10). `k2e query <series_key> [--as-of T] [--as-of-system S]` answers the same query from the terminal through the same views. Test first: API `test_as_of_before_history_is_problem`, plus a property test that API answers equal the oracle; unit, `k2e query` output equals the API answer for the same T and S.
12. **M2.12 Serving benchmark.** `make bench`: synthetic silver sized from the five-year projection in the M0.11 sizing record; warm, server-side p95 for single series of 5,000 rows or fewer; results in `tests/bench/results/`. If p95 is 300 ms or more, task M2.12b adds the per-dataset Parquet read model with an ADR (brief A6).
13. **M2.13 [P] Series page.** Needs: M2.11. `web/` (Astro) with one React island using Observable Plot, rendering one CPI series from the API; eslint, tsc and prettier join pre-commit and CI. Every chart has a table view of its data, a one-sentence summary, a CSV link and direct series labels (DESIGN section 10.4). Test first: e2e (Playwright) chart shows the expected point count and its table view has the same number of rows; axe reports no violations (`research/20261204-platform-engineering-best-practices#G-17`).
14. **M2.14 [P] Source drift and minimal incidents.** Needs: M2.3, M2.5. Compare the landed structure (DSD id, version, codes, labels) with the contract; table `ops.incidents`; `k2e incidents list`; runbook source drift (`docs/runbooks/NNN-source-drift.md`). Test first: unit with `CPI_M` 1.2.0 against `CPI` 2.0.0 and the region label change ("Weighted average of eight capital cities" to "Australia"): one blocking drift incident with a suggested contract diff.
15. **M2.15 Conditional archive ingest.** Only if M0.10 found usable archives and the owner accepts the scope (open item 2): ingest archived vintages in release order with `vintage_origin = archive`, as separate PRs after M2.1 to M2.14 pass.

**Done-criteria**

- [ ] `make e2e` passes: two CPI vintages give the expected as-of answers before, between and after them; before the first, the problem response.
- [ ] `pytest -m property tests/property` passes for inv 1, 2, 3, 5 and 8 against the oracle in under 60 seconds in CI.
- [ ] `pytest -m golden` passes for the ABS fixtures and every committed OECD, BIS and third-publisher fixture.
- [ ] `make test-private` passes for `sdmx`, run by the owner, with its output in the gate record.
- [ ] The drift unit test raises one blocking incident for the CPI collection change.
- [ ] `test_ingest_twice_no_snapshot`: a second `k2e ingest abs.cpi --no-fetch` creates no new Iceberg snapshot, and a new fetch of identical content ends `unchanged` with no new silver snapshot or ledger row.
- [ ] `make rebuild` exits 0 with an empty diff.
- [ ] `make bench` reports p95 under 300 ms (with the read model if M2.12b ran).
- [ ] Series page Playwright and axe tests pass.
- [ ] `assert_emits_signals` passes for parse, bronze write and publish.

**Risks and fallbacks.** OECD, BIS or third-publisher JSON variants do not share a parser: request SDMX-CSV for that source through its Source contract. A synthetic fixture differs from the real format: its real-payload test in `make test-private` (from M9.4) catches it, and the synthetic fixture is rebuilt from the published structure. Benchmark miss: read model. Temporal SQL subtly wrong: the oracle comparison is the gate, not reviews.

### M3: Quality gate, write-audit-publish, publish ledger, events, corrections

**Goal.** Only audited data reaches `main`; every publish appears once in the ledger and the outbox; corrections are forward-only appends; writers cannot interleave.
**Out of scope.** Airflow consumers (M5), conformed codelists (M4). M3 starts from a clean local catalog.

1. **M3.1 Bronze checks.** `packages/k2e-quality`: compiler emits pandera bronze schemas on Arrow (types, nulls, source codes, canonical `period_start`). Test first: unit, one broken derived fixture per rule. brief Q1.
2. **M3.2 [P] Silver checks.** Needs: M2. Generated dbt tests: `value_or_status`, the brief Q2 uniqueness key plus inv 2, `revision_magnitude` in absolute units excluding rebases, `row_count_change` on the reconstructed scope, `series_discontinued` from full payloads only, and rebase classification that blocks a rebase not covering all open periods (brief T14). Test first: dbt, one derived fixture per check.
3. **M3.3 Check results.** Postgres `ops.check_results` and a runner that records each check with the audit snapshot id it ran against. Test first: integration.
4. **M3.4 Write-audit-publish.** New body for `k2e publish`, per S2 (brief AM1, AM2): write rows to the per-table audit branch, run checks, fast-forward `main`, then append the `ops.publishes` row carrying `check_run_id` and `audit_snapshot_id`. The ledger append is refused unless `ops.check_results` holds a passing blocking result for that audit snapshot. A crash between fast-forward and ledger append resumes idempotently from ingest-ledger state `audited`. A failed audit drops its never-published branch (brief T9). Test first: integration `test_broken_fixture_blocked` (no ledger row, incident opened), `test_ledger_append_requires_check_result`, `test_crash_after_fast_forward_resumes` (rows invisible until the resumed append; one ledger row).
5. **M3.5 Events sync.** `k2e events sync` derives `ops.outbox` events idempotently from ledger rows (`VintagePublished`, `CorrectionPublished`) and from fetch-log manifests (`PayloadLanded`), in a CloudEvents-shaped envelope keyed on `publish_id` or `fetch_id`; it runs inline after each publish and in a periodic sweep (the `outbox_sweep` DAG from M5), each time as plain `k2e events sync` (brief AM1). Test first: integration with a crash between ledger append and sync, after which the next sync yields exactly one event per ledger row; property, N syncs equal one; `assert_emits_signals`.
6. **M3.6 [P] Leases.** Needs: M3.4. Postgres advisory-lock leases (DESIGN section 7.4): `dataset:{id}` and `product:{id}`, taken by every writer (`k2e ingest`, `k2e publish`, `k2e correct`, later `k2e maintain`), and the global `ledger` lease for every append to `ops.publishes`, with `published_at` read under it; table `ops.leases` shows holders. Vintages apply in order (brief A2). Test first: integration `test_same_dataset_publishes_serialise`, `test_two_dataset_publishes_both_succeed`, `test_published_at_strictly_increases`.
7. **M3.7 Blocked-vintage halt.** A blocked run halts later runs of its dataset until fixed (new parser or contract version) or rejected with `k2e reject <run_id> --reason <text>`. Runbook blocked vintage (`docs/runbooks/NNN-blocked-vintage.md`). Test first: integration `test_blocked_vintage_halts_later_vintages`.
8. **M3.8 Withdrawn rows.** A key missing from a `full` payload inside its declared scope appends a `withdrawn` row; a `partial` payload never does (brief T7). Test first: property.
9. **M3.9 Corrections.** `k2e correct <id> [--keys <filter>] --reason <text>` recomputes from landing for the affected keys, diffs against the current system slice and appends `value` or `retracted` rows in a publish of kind `correction`, emitting `CorrectionPublished` (brief T9). Runbook correction (`docs/runbooks/NNN-correction.md`); snapshot rollback of published data is forbidden (brief O7). Test first: property `test_inv8_correction_preserves_prior_slices` (as_of(T, S) unchanged for every earlier S; a vintage-time correction is an appended supersession), and inv 5 re-run with corrections, retracted facts absent from the projection (DESIGN section 6.4).
10. **M3.10 Inv 6 audit.** `k2e verify publishes` counts `ops.publishes` rows without a passing blocking result for their `audit_snapshot_id`; target 0, run nightly from M5; compaction snapshots are irrelevant (brief AM2). Test first: integration `test_inv6_every_publish_audited`, which also hand-inserts an unaudited row into a scratch ledger and expects 1.
11. **M3.11 Stateful property test.** A hypothesis `RuleBasedStateMachine` with rules land, ingest, crash at each ledger state, resume, publish, correct and rebuild (maintain joins in M5.4), checking invariants 1, 2, 5, 6 and 8 against the replay oracle after each step; more examples in the nightly profile (DESIGN section 12.3). Test first: `test_pipeline_state_machine` fails on a seeded double publish (`research/20261204-platform-engineering-best-practices#G-32`).

**Done-criteria**

- [ ] `test_broken_fixture_blocked` and `test_blocked_vintage_halts_later_vintages` pass.
- [ ] `make e2e && uv run k2e verify publishes` prints 0.
- [ ] `test_ledger_append_requires_check_result`, `test_crash_after_fast_forward_resumes` and the events sync crash-recovery and idempotency tests pass.
- [ ] `test_two_dataset_publishes_both_succeed`, `test_same_dataset_publishes_serialise` and `test_published_at_strictly_increases` pass.
- [ ] Property tests for inv 6 and inv 8 with corrections pass, with all M2 properties still green.
- [ ] `test_pipeline_state_machine` passes.
- [ ] `assert_emits_signals` passes for the check run, events sync and correct.

**Risks and fallbacks.** S2 fallback in effect: rows are written to `main` and audited there, invisible until the ledger append, which is still the publish (brief AM1); the same tests apply. The global `ledger` lease allows one ledger write at a time (ceiling: fine at v1 scale; tens of publishes a day).

### M4: RBA adapter and all inputs for the two v1 products; codelists; scaffolder; calendars

**Goal.** Every input of the two v1 products is onboarded through the scaffolder, conformed and published through the gate, with onboarding time measured under a written protocol.
**Out of scope.** Scheduling (M5), products (M6), APRA (v1.1).

1. **M4.1 Codelists.** `contracts/codelists/`: FREQ, UNIT (with base period; percent and percentage points distinct), ADJUSTMENT, REGION (ASGS plus `AUS`; ISO 3166), MEASURE_TYPE, OBS_STATUS (with the suppressed set used by `value_or_status`); generated `codes_in_codelist` checks on conformed codes. Test first: contract and dbt.
2. **M4.2 [P] Calendars.** Needs: M3. `contracts/calendars/abs.yaml` and `rba.yaml` (kind `Calendar`, brief A4): one per source, id equal to the source id, entries with `dataset_id`, `scheduled_at`, an IANA `timezone` and an optional note (DESIGN section 5.5); each Dataset names its source's calendar. Before writing them, check with `/research` whether ABS and RBA publish a machine-readable release calendar and record the answer; the contracts stay hand-maintained YAML in v1 either way. `k2e land` records the resolved calendar entry in the manifest; `vintage_from` uses the calendar time, precision `calendar`, only under the conditions and guards of DESIGN section 6.3 (brief T6). Test first: property `test_vintage_from_never_before_evidence`.
3. **M4.3 `k2e probe <dataset>`.** Cheap release check per archetype (conditional request, `updatedAfter`, or the canonical hash of a small slice). Exit 0 means new content is likely, 3 means unchanged, any other code is an error (DESIGN section 7.4). Test first: integration against the fixture server.
4. **M4.4 Completeness and watermark.** `partial` payloads with declared scope; incremental watermark is publisher update time minus the overlap (default 24 hours), advanced only on publish; `k2e land` fetches in full every `full_fetch_every`, and `k2e land <dataset> --full` forces a full fetch (brief T7, DESIGN section 7.6). `k2e contracts lint` gains the DESIGN section 5.6 rule that an incremental dataset declares `completeness: partial` and has a publisher-side update time. Test first: property `test_watermark_advances_only_on_publish`; contract, an incremental dataset without `completeness: partial` fails lint.
5. **M4.5 [P] `rba_table` adapter.** Needs: M3. Pure parse of the CSV metadata rows (Title, Description, Frequency, Type, Units, Source, Publication date, Series ID). Time recorded in the PR description as a new-archetype onboarding (DESIGN section 1.3, measure 2). Test first: golden (tables F1, F2); private, `test_rba_table_parses_captured_rba` in `make test-private` over the RBA payloads captured since M1 (O24). Rules 6, 7.
6. **M4.6 Onboarding protocol.** `docs/guides/onboarding.md` defines when the clock starts (running `k2e new dataset`) and stops (onboarding PR green), and that the minutes are recorded in the PR description (DESIGN section 1.3, measure 1). CI job `onboarding-scope` fails a PR labelled `onboarding` that touches anything outside `contracts/` and `tests/fixtures/golden/`. Test first: unit for the path rule.
7. **M4.7 `k2e new dataset`.** `k2e new dataset --archetype <a> --source <s> --flow <ref>` discovers structure, writes the Dataset contract with `series_aliases` stubs, records golden fixtures through `k2e fixtures record` and adds a contract test. Test first: e2e, scaffold against the fixture server, then lint and ingest pass.
8. **M4.8 [P] Onboard inputs.** Needs: M4.1 to M4.7. One PR each, through the scaffolder, YAML only, using the ids in DESIGN section 9.2: `abs.cpi` (aliases), `abs.cpi_q`, `rba.f1`, `rba.f2`, `abs.lf`, `abs.jv`, `abs.wpi`. Check: `onboarding-scope` passes; minutes recorded in the PR description.
9. **M4.9 Replay captured landing.** Copy the capture bucket into local MinIO with the read-only role (ADR 0017), then run `k2e ingest <dataset> --no-fetch` for every onboarded dataset, which processes every payload captured since M1. Each failure becomes a recorded fixture and a fix PR.

**Done-criteria**

- [ ] `make e2e` ingests and publishes all seven inputs through the gate.
- [ ] `pytest -m golden` passes for `rba_table`, and `make test-private` passes for `rba_table`, run by the owner, with its output in the gate record.
- [ ] `onboarding-scope` passed on every M4.8 PR; the minutes recorded in those PR descriptions have a median under 60 minutes, and the `rba_table` PR records under 1 working day.
- [ ] Probe exit-code and watermark tests pass.
- [ ] The captured-landing replay exits 0 with zero parse failures.
- [ ] `k2e contracts lint` passes with the licence gate active for `abs` and `rba`.

**Risks and fallbacks.** The ABS API (Beta) lacks a needed series: pick an equivalent series or escalate to the owner before adding an archetype. RBA tables differ in layout: contract options first, adapter change with new golden fixtures second. Median onboarding over 60 minutes: improve the scaffolder before M9.

### M5: Orchestration: DAG factory, probe sensors, assets from the outbox, maintenance, nightly rebuild check

**Goal.** Airflow detects and processes releases from compiled specs, the outbox drives downstream work through assets, and the platform maintains and checks itself, with all logic still in `k2e`.
**Out of scope.** Products (M6), alert delivery (M10).

1. **M5.1 Airflow image.** `services/orchestration/Dockerfile` from Airflow 3.4 constraints plus the `k2e` wheel; dbt in its own environment; DuckDB extensions pre-installed; `k2e contracts build` run at image build (DESIGN section 12.5); non-root; pinned by digest. Added to compose as its own profile `airflow` (api-server, scheduler, dag-processor, LocalExecutor, no triggerer) after owner approval (new infrastructure component); the core profile stays without Airflow. CI job `airflow-constraints` installs the wheel under constraints (brief A10).
2. **M5.2 DAG specs and factory.** Compiler emits `build/dags/{dataset}.json`. `services/orchestration/dags/factory.py` builds the DAGs of DESIGN section 7.4: per dataset `release__{dataset_id}` (events timetable from the Calendar, `k2e probe` sensor in reschedule mode, then `k2e ingest`) and `poll__{dataset_id}` (fallback cron or the dataset's landing asset, then `k2e ingest`), plus `outbox_sweep` and `nightly_ops`; every DAG has `max_active_runs=1`. Test first: unit DAG integrity and `test_dag_files_have_no_business_logic` (AST: DAG modules only call the factory). Rule 4.
3. **M5.3 Outbox consumers.** Table `ops.outbox_deliveries`. `k2e downstream run [--consumer <name>]` consumes the outbox without Airflow and calls registered consumers at least once with idempotent handlers; the consumer `airflow-assets` posts Airflow asset events, `k2e://landing/{dataset_id}` for `PayloadLanded` and `k2e://published/{id}` for `VintagePublished` and `CorrectionPublished` (brief A3, DESIGN section 7.4). Test first: integration `test_duplicate_events_one_asset_event`, `test_downstream_run_without_airflow`.
4. **M5.4 [P] `k2e maintain`.** Needs: M3. Expires snapshots only after their ledger rows exist, compacts, removes orphan files and deletes staging older than 7 days, under the dataset lease (brief A11); the `nightly_ops` DAG calls it. Safe parameters (DESIGN section 11.5): orphan removal `older_than` at least 3 days, snapshots kept at least 30 days, `write.metadata.delete-after-commit.enabled=true` on every table; `maintain` joins the M3.11 state machine. Test first: integration `test_maintain_preserves_as_of_system` (as_of(T, S) for every recorded S identical before and after) and `test_maintain_spares_inflight_series_append` (an uncommitted `silver.series` append survives `k2e maintain` and then commits) (`research/20261204-platform-engineering-best-practices#G-09`).
5. **M5.5 [P] Nightly checks.** Needs: M5.2. The `nightly_ops` DAG runs `k2e verify publishes`, `k2e rebuild --namespace <ns>` over every dataset and product, and `k2e landing verify --freshness` (DESIGN section 7.4); failures open `unaudited_publish`, `rebuild_mismatch` or `capture_gap` incidents. Test first: integration with an injected difference and a stale manifest.
6. **M5.6 Simulated release.** The fixture server publishes vintage N+1 at a simulated calendar time; `make e2e-airflow` runs probe, DAG, publish, outbox, asset event and an asset-scheduled test DAG. Test first: e2e.
7. **M5.7 Footprint re-measure.** `ops/scripts/measure-memory.sh` samples `docker stats` during `make e2e-airflow`.

**Done-criteria**

- [ ] `make e2e-airflow` passes: the simulated release is published and the asset-scheduled test DAG runs exactly once.
- [ ] `make e2e` passes without Airflow, and `test_downstream_run_without_airflow` passes with Airflow stopped.
- [ ] `test_dag_files_have_no_business_logic` passes.
- [ ] `test_maintain_preserves_as_of_system` and `test_maintain_spares_inflight_series_append` pass; `test_pipeline_state_machine` passes with the maintain rule.
- [ ] The nightly-check test detects the injected difference.
- [ ] Peak memory of the core and `airflow` profiles during `make e2e-airflow` is under 4 GB; a failure reopens ADR 0003.
- [ ] `airflow-constraints` CI job passes.

**Risks and fallbacks.** The M5.7 re-measure exceeds 4 GB: ADR 0003 reopens with the options it lists; `make e2e` is unaffected because the core profile has no Airflow. Calendar changes need a DAG re-parse: acceptable because calendars change by PR.

### M6: Products: real interest rates and labour market pulse

**Goal.** Real interest rates and labour market pulse are published as point-in-time products, recomputed on every input vintage and correction, with series-level lineage and an independent oracle (brief O10).
**Out of scope.** Housing affordability and household credit stress (v1.1); products depending on products (brief P6).

1. **M6.1 Product compile.** Resolve `{as}.{alias}` (brief P5); enforce input and output units, and `as_published` only at equal frequency (brief P3); forbid product inputs (brief P6); check that splices are contiguous and that a public product's input datasets all pass the licence gate (the remaining lint rules of DESIGN section 5.6); generate input staging models using `as_of(inputs, T)`. Test first: contract, one failing contract per rule.
2. **M6.2 Alignment macros.** `transforms/macros/alignment`: `last`, `first`, `mean` (as sum and count), `sum`, `step`, splice ranges, `partial_periods`, `join`; decimal half-even to the declared scale (brief T11). Test first: property against a Python reference.
3. **M6.3 Reconciliation oracle.** `k2e-core.testing.products`: independent Python recomputation of each product from oracle inputs; test use only (brief P4). Test first: unit on hand-worked examples.
4. **M6.4 [P] Real interest rates.** Needs: M6.1 to M6.3. `contracts/products/real_rates/` (contract, methodology note) and `transforms/models/products/real_rates.sql`; CPI splice `CPI_Q` to 2025-09, then `CPI` monthly from 2025-10. Test first: dbt, output equals the oracle exactly on fixtures.
5. **M6.5 [P] Labour market pulse.** Needs: M6.1 to M6.3. Same shape, inputs `abs.lf`, `abs.jv`, `abs.wpi`. Test first: dbt against the oracle.
6. **M6.6 Point-in-time recompute.** Consumer of `VintagePublished` and `CorrectionPublished`: recompute all periods of affected outputs (brief P2); product `vintage_from` is the triggering input's `vintage_from` (brief P1); publish through write-audit-publish into `gold.{product}`; write `gold.product_series_lineage`; `product__{product_id}` DAGs scheduled on input dataset assets by the factory. Test first: property `test_inv4_product_equals_transform_of_as_of_inputs`; integration `test_cpi_correction_cascades`.
7. **M6.7 Lineage and inv 7.** Compiler-generated DuckDB union view `gold.product_observations` (brief AM7). Test first: `test_inv7_gold_rows_trace_to_landing` through lineage rows, `payload_id` and the fetch log.
8. **M6.8 Product history replay.** A new product's consumer `product:{name}` (DESIGN section 7.4) has no deliveries, so `k2e downstream run --consumer product:{name}` processes every input event from the start, with no extra command (DESIGN section 9.3). Test first: integration `test_backfill_equals_live` (a product added after its inputs, replayed this way, equals one computed as each input published).
9. **M6.9 [P] Revision-aware chart.** Needs: M6.6. Web component with vintage overlay, first versus latest, an `unknown` marker where the earliest vintage is backfill (brief T4), and rebases shown distinctly (brief T14); used on product pages. Test first: e2e (Playwright) and axe.

**Done-criteria**

- [ ] `test_inv4_product_equals_transform_of_as_of_inputs` and `test_inv7_gold_rows_trace_to_landing` pass.
- [ ] dbt reconciliation tests pass for both products.
- [ ] `test_cpi_correction_cascades` passes: one product correction publish, prior product slices unchanged.
- [ ] `test_backfill_equals_live` passes.
- [ ] `make e2e` and `make e2e-airflow` include both products.
- [ ] Product page Playwright and axe tests pass.

**Risks and fallbacks.** Full-period recompute is slow: change-only storage limits writes; if still slow, propose a brief P2 amendment to the owner. dbt and the oracle disagree on rounding: brief T11 applies to both, so any difference is a bug.

### M7: Full API, observability backends, lineage, status page

**Goal.** The complete `/v1` API with its conventions and fuzzing, observability backends with dashboards and alert rules as code, measured SLIs, the lineage endpoint and status data.
**Out of scope.** Alert delivery channel (M10), catalog pages (M8).

1. **M7.1 [P] Endpoints.** Needs: M3. Several PRs: `/v1/datasets`, `/v1/datasets/{id}`, `/v1/series?q=` (filter over series metadata), `/v1/series/{key}`, `/v1/series/{key}/vintages`, `/v1/series/{key}/revisions`, `/v1/products`, `/v1/products/{id}`, `/v1/releases` with `since=<instant>`, `/healthz`, `/readyz`; `vintage=first|latest|{id}` and `format=json|csv|parquet` on observations; every observation row carries `vintage_id`, `vintage_from`, `vintage_to` and `vintage_origin`; `/revisions` capped at 10,000 cells per page with cursor pagination (DESIGN section 10.1). Test first: API test per endpoint, plus `test_revisions_paginates_over_cap` and `test_releases_since` (`research/20261204-platform-engineering-best-practices#G-11`).
2. **M7.2 [P] Conventions.** Needs: M3. Provenance block with licence attribution and citation; RFC 9457 errors; cursor pagination; ETag from the query and the dataset's latest `publish_id`; retrieval time in a response header; per-IP rate limit of 120 requests a minute, keyed on the client IP from `CloudFront-Viewer-Address` when present (port stripped, IPv6 tested), over the limit a 429 problem with `Retry-After` and `Cache-Control: no-store`; deprecation headers per ADR 0023 (`Deprecation`, `Link rel="deprecation"`, `Sunset`, 410 after the window) and the 301 for old keys under `key_mapping`; CORS limited to the catalog origin (brief A6). Test first: API, including `test_rate_limit_429`, `test_viewer_address_keys_limit` and `test_deprecated_key_redirects` (`research/20261204-platform-engineering-best-practices#G-05`, `research/20261204-platform-engineering-best-practices#G-16`).
3. **M7.3 [P] OpenAPI and fuzzing.** Needs: M3. `services/api/openapi.json` generated and committed; CI job `openapi` checks it is current and runs oasdiff; schemathesis against the fixture-backed API. Test first: the job fails on a seeded breaking change.
4. **M7.4 Lineage endpoint.** `/v1/lineage/{node}` from `gold.product_series_lineage`, `payload_id` and the fetch log (brief A7). Test first: API, a path from a product series to a landing `payload_id`.
5. **M7.5 [P] Observability stack.** Needs: M5. `make up-obs`: OTel collector, Prometheus, Grafana, optional Marquez sink. Dashboards in `ops/grafana/` (overview, dataset, API, SLOs); rules in `ops/prometheus/rules/` (DESIGN section 11.1: SLO burn, late releases, blocked vintages, source drift, capture gaps, unaudited publishes, rebuild mismatches). API latency burn-rate rules on the ratio SLI, two page rules and one ticket rule with a minimum request count, labelled as our derivation (DESIGN section 11.2); availability pages on two consecutive failed probes. Every rule has a `runbook_url` annotation; runbooks unaudited publish, rebuild mismatch, late release and API SLO burn are written here. HTTP metrics come from the FastAPI OpenTelemetry instrumentation (ADR 0024). Test first: unit `promtool test rules`; unit `test_every_rule_has_runbook` (annotation present and the file exists); integration, Grafana lists the provisioned dashboards (`research/20261204-platform-engineering-best-practices#G-14`, `research/20261204-platform-engineering-best-practices#G-20`, `research/20261204-platform-engineering-best-practices#G-27`).
6. **M7.6 SLIs.** `k2e slo report`: the SLIs and remaining error budgets of DESIGN section 11.2, including dataset and product freshness (brief A13), the correctness count (brief AM2) and the latency SLI as a ratio (brief A6) from the server histogram (`research/20261204-platform-engineering-best-practices#G-15`). Test first: unit with a simulated 90-day calendar and publish history giving known ratios.
7. **M7.7 Status.** `/v1/status`: freshness per dataset, latest publishes, open incidents, SLI values; a `late_release` incident when a calendar entry passes 60 minutes with no publish of its dataset. Test first: integration with a simulated clock.

**Done-criteria**

- [ ] All endpoint API tests and schemathesis pass; the `openapi` job blocks a seeded breaking change.
- [ ] `promtool test rules` passes for every rule, including the burn-rate rules; `test_every_rule_has_runbook` passes.
- [ ] `test_rate_limit_429`, `test_viewer_address_keys_limit`, `test_deprecated_key_redirects`, `test_revisions_paginates_over_cap` and `test_releases_since` pass.
- [ ] Integration: a simulated late release and a blocking failure both appear in `/v1/status` and as firing alerts in Prometheus `/api/v1/alerts`.
- [ ] The lineage API test reaches a landing `payload_id`.
- [ ] SLI unit tests pass; `make bench` still passes.

**Risks and fallbacks.** Metric cardinality: the label allowlist test blocks it for `k2e_*` metrics; instrumentation attributes are the named exception in ADR 0024. Marquez releases have stalled: it stays an optional sink.

### M8: Catalog experience and bulk exports

**Goal.** The full catalog described in DESIGN, bulk exports with manifests, accessibility and performance gates, and journeys for signature use cases 1 to 3.
**Out of scope.** Hosting (M10).

1. **M8.1 Catalog JSON.** Compiler emits `build/catalog/` and the ODCS export `build/odcs/{id}.odcs.yaml` per dataset and product (ADR 0026); the catalog build is an outbox consumer. CI validates every ODCS file against the pinned ODCS v3.2.0 JSON Schema. Test first: contract and integration; `test_odcs_export_validates` (`research/20261204-platform-engineering-best-practices#G-33`).
2. **M8.2 [P] Pages.** Needs: M8.1. One PR each: home, dataset (with access terms, contract version history, ODCS export link, and per recent vintage the checks run, outcomes and warnings from `ops.check_results`), series (chart with table view, summary, CSV link and direct labels, revision viewer, first versus latest, breaks, downloads, snippets for curl, Python, R and DuckDB SQL, citation), product (methodology, input lineage graph, outputs, SLA), lineage explorer (from `/v1/lineage`), status, guides in the four forms of DESIGN section 12.6 (tutorial: first as-of query; how-to: onboarding, backtesting with as-of queries, coming from ALFRED or SDMX; reference: OpenAPI and contract schema; explanation: DESIGN), and a FAIR self-assessment page. Dataset and product pages embed schema.org `Dataset` JSON-LD; the build emits `sitemap.xml`. Test first: e2e per page plus axe; Playwright asserts every chart's table view row count equals its plotted point count; contract `test_dataset_jsonld_fields` (`name`, `description`, `license`, `distribution.contentUrl`, `temporalCoverage`, `variableMeasured`, `version`) and `test_sitemap_lists_pages`; `test_dataset_page_shows_checks_per_vintage` (`research/20261204-platform-engineering-best-practices#G-17`, `research/20261204-platform-engineering-best-practices#G-19`, `research/20261204-platform-engineering-best-practices#G-29`, `research/20261204-platform-engineering-best-practices#G-30`).
3. **M8.3 [P] Search.** Needs: M8.1. Pagefind over the static catalog. Test first: e2e.
4. **M8.4 [P] Exports.** Needs: M7. Outbox consumer writing `exports/{dataset}/{vintage_id}/{publish_id}/` as Parquet and CSV, XLSX only for the latest vintage under a row cap, plus a Data Package v2 `datapackage.json` (per resource path, SHA-256, row count, Table Schema and licences; vintage id, `publish_id`, contract version, attribution and resolved T and S as custom properties; DESIGN section 10.3). XLSX library ADR (rule 9). Test first: integration `test_export_manifest_checksums` (also validates `datapackage.json` against the Data Package v2 profile); property, an export equals as-of at its vintage (`research/20261204-platform-engineering-best-practices#G-31`).
5. **M8.5 Gates.** Lighthouse CI and axe jobs in CI.
6. **M8.6 Journeys.** Playwright for use cases 1 and 2, reworded to dates after capture started (brief A14) and run on fixtures with simulated dates; use case 3 as worded in DESIGN section 2 (labour market pulse).

**Done-criteria**

- [ ] `lhci autorun` asserts 90 or more in every category on the page set of DESIGN section 1.3 (home, `abs.cpi` dataset, one `abs.cpi` series, `product.real_rates` product, status), mobile emulation, median of 3 runs.
- [ ] axe reports zero violations on every page.
- [ ] Journeys for use cases 1 to 3 pass.
- [ ] `test_export_manifest_checksums` passes; in `make e2e` an outbox event rebuilds the catalog and writes exports.
- [ ] `test_odcs_export_validates`, `test_dataset_jsonld_fields`, `test_sitemap_lists_pages` and `test_dataset_page_shows_checks_per_vintage` pass.

**Risks and fallbacks.** Islands drag Lighthouse scores: static first, islands loaded on interaction.

### M9: Agents and scale-out proof: MCP, OECD, BIS and a third SDMX publisher through YAML only

**Goal.** MCP ships as a local stdio package with deterministic tests and a scheduled accuracy eval (brief O11); OECD, BIS and third-SDMX-publisher (ECB or Eurostat) datasets onboard through YAML only.
**Out of scope.** Hosting MCP; new archetypes; the IMF (O23).

1. **M9.1 MCP package.** `services/mcp`, published as `k2e-mcp` on the `mcp` SDK v2.x (ADR 0020): tools `search_series`, `get_observations`, `compare_vintages`, `explain_series`, `get_lineage`, `upcoming_releases`; calls the public API only; every answer carries a citation. Per MCP specification revision 2026-07-28, pinned in the M9.3 ADR: every tool declares an `outputSchema` and returns conforming `structuredContent` with provenance fields; invalid input returns `isError` naming the parameter to change; logs go to stderr only. `release.yml` publishes `k2e-mcp` to PyPI through Trusted Publishing with no stored token, with an artifact attestation on the wheel (ADR 0025). Test first: unit, deterministic tool tests against the fixture-backed API with no LLM and no network; `test_tools_declare_output_schema`; `test_stdout_is_jsonrpc_only` runs the server over stdio and fails on any non-JSON-RPC byte on stdout (`research/20261204-platform-engineering-best-practices#G-18`, `research/20261204-platform-engineering-best-practices#G-23`, `research/20261204-platform-engineering-best-practices#G-26`).
2. **M9.2 Eval set and grader.** `services/mcp/evals/questions.yaml` (30 or more questions with expected value, numeric tolerance, required citation fields), including use case 5 reworded to periods after capture started (brief A14); numeric-tolerance grader. Test first: unit for the grader.
3. **M9.3 Scheduled eval.** `.github/workflows/mcp-eval.yml`, weekly: pinned Claude model id and MCP specification revision (recorded in an ADR that amends 0020), 3 runs, results committed to `services/mcp/evals/results/` through a PR; the API key is a repository secret, and the workflow never runs on pull requests from forks. Check: CI dry run with a stub model; `workflow-check` passes.
4. **M9.4 [P] International datasets.** Needs: M4.7. One dataset each from OECD, BIS and the third SDMX publisher chosen in M0.10b through the scaffolder, YAML only. Source contracts with licence evidence and confirmed access terms (OECD's limit read from its page by a person into `max_requests_per_hour`), `serving.public: false` until the licence is confirmed (rule 11; `research/20261204-platform-engineering-best-practices#G-01`). Their real payloads are landed to the S3 landing bucket only; the committed fixtures stay synthetic unless a licence is confirmed to permit redistribution, and each source gains a real-payload test in `make test-private` (O24). Check: `onboarding-scope`; minutes recorded in each PR description; `make test-private` passes for each source, run by the owner.
5. **M9.5 [P] Use case 4.** Needs: M4.7. A Building Approvals Dataset contract (`abs.building_approvals`) and its golden fixture, kept under `tests/` and added with no code change (DESIGN section 2). Test first: e2e `test_use_case_4_building_approvals` compiles the contract, ingests the fixture end to end on the `sdmx` archetype and answers an as-of query.

**Done-criteria**

- [ ] MCP tool tests pass in CI with network disabled; `test_stdio_lists_tools` lists the six tools through an MCP client; `test_tools_declare_output_schema` and `test_stdout_is_jsonrpc_only` pass.
- [ ] `k2e-mcp` is on PyPI from `release.yml` with no stored token, and `gh attestation verify` passes for the released wheel.
- [ ] The latest committed eval result shows mean accuracy of 90% or more across 3 runs and citations on 100% of answers.
- [ ] OECD, BIS and third-SDMX-publisher datasets onboarded with `onboarding-scope` passing and PR-recorded times under 60 minutes; `k2e contracts lint` passes with confirmed access terms for each; `make test-private` passes against each source's real payloads, run by the owner, with its output in the gate record.
- [ ] `test_use_case_4_building_approvals` passes.

**Risks and fallbacks.** Eval below 90%: improve tool descriptions and responses, never the grader. A source needs code: the YAML-only claim fails for that source and its PR description records it honestly.

### M10: AWS

**Goal.** The platform runs always on in AWS within budget, deployed by pipeline, with backups and a passing restore drill (brief A15).
**Out of scope.** Hosting MCP (brief O11), API keys, more than one environment.

1. **M10.1 Cost-model ADR.** Next free number. Evaluates first a single small EC2 host running the same compose file plus S3 and CloudFront, then alternatives; monthly forecast; Postgres hosting; observability backend; alert delivery; the runner of the API availability synthetic probe (DESIGN section 11.2); the DESIGN section 14 checklist (public IPv4 addresses, CloudFront flat-rate plan against pay-as-you-go, transfer paths, cost allocation tags, an AWS WAF rate-based rule priced as the alternative to the origin rate limit); the hard-stop mechanism, with an AWS Budgets action on the EC2 host as the candidate, decided with real prices (open item 3, O22); and the owner's decision on the monthly scheduled restore drill (open item 12, O21) (`research/20261204-platform-engineering-best-practices#G-12`). Merged and approved by the owner before any Terraform outside `infra/terraform/landing/` (brief AM5).
2. **M10.2 Platform Terraform.** `infra/terraform/platform/` with state separate from landing: host, table and export buckets, CloudFront with origin access control and an origin request policy that adds `CloudFront-Viewer-Address`, GitHub OIDC deploy role trusting only `main` (subject as recorded in M1), least-privilege IAM, no NAT gateway, AWS Budgets alarms, cost allocation tags; state in the M1.7 locked S3 backend, planned on PRs. Test first: unit `test_platform_plan_policy` (no NAT, public access blocked, no wildcard IAM actions, no wildcard `sub`, the restore-drill role cannot write production tables); cost estimate from the plan, tool named in the cost ADR.
3. **M10.3 Deploy pipeline.** On `main`: build images pinned by digest, SBOM (syft), scan (grype), push, attest every image and its SBOM with GitHub artifact attestations, verify with `gh attestation verify` before deploy, deploy without SSH keys, smoke tests (ADR 0025). Check: pipeline green; deploy refuses an unattested image (`research/20261204-platform-engineering-best-practices#G-26`).
4. **M10.4 Capture handover.** The platform's `k2e land` writes to the M1 bucket. The GitHub capture job keeps running as a safety net (DESIGN section 7.4); duplicate fetches of identical content are no-ops by inv 1.
5. **M10.5 Backups.** `nightly_ops` gains its M10 steps (DESIGN section 7.4): `pg_dump` of `k2e` and `lakekeeper` to S3 `backups/postgres/{database}/{date}.dump` (RPO 24 hours, DESIGN section 11.5) and recording the `as_of_system` answers that the restore drill compares; Iceberg buckets versioned. Test first: integration on compose.
6. **M10.6 Restore drill.** `make restore-drill`, in an environment isolated from production (read-only access to the production tables bucket, no scheduler, no `k2e maintain`, rebuilds to a scratch bucket; DESIGN section 14): restore dumps into a fresh Postgres, re-register Lakekeeper pointers from metadata files, then require `k2e verify publishes` to print 0, `k2e rebuild --namespace <ns>` to exit 0 with no differences and the `as_of_system` answers recorded by `nightly_ops` (M10.5) to match. The drill prints its elapsed time and fails over the 4-hour RTO (DESIGN section 11.5). If the owner approves the monthly drill in M10.1 (O21), `restore-drill.yml` runs it monthly against the AWS backups and appends the result to `docs/runbooks/LOG.md`. Runbook restore drill (`docs/runbooks/NNN-restore-drill.md`). Test first: e2e on compose in CI (`research/20261204-platform-engineering-best-practices#G-04`, `research/20261204-platform-engineering-best-practices#G-10`).
7. **M10.7 Alerts and live SLIs.** Alert delivery per the cost ADR; the freshness SLI starts measuring now that the platform is always on (brief A13). Host metrics receiver in the core OTel Collector distribution; alerts on disk over 80% and sustained memory pressure, each with a `runbook_url` and the host saturation runbook; a USE panel on the overview dashboard (`research/20261204-platform-engineering-best-practices#G-21`).

**Done-criteria**

- [ ] The cost ADR merge precedes the first commit touching `infra/terraform/platform/` (`git log`).
- [ ] `terraform plan` is clean in CI for both states; plan-policy tests pass; the plan's cost estimate is at or below the ADR budget.
- [ ] Deploy pipeline green; smoke tests pass against AWS; `make bench` against AWS reports p95 under 300 ms.
- [ ] `make restore-drill` passes on compose in CI and once against AWS within the RTO; the owner's decision on the monthly drill is recorded in the cost-model ADR, and if approved, the first scheduled `restore-drill.yml` run has appended to `docs/runbooks/LOG.md`.
- [ ] `gh attestation verify` passes for every deployed image digest and its SBOM.
- [ ] `promtool test rules` passes for the host disk and memory alerts.
- [ ] Destroying and recreating the platform stack succeeds and leaves the landing bucket untouched.
- [ ] Budget alarms exist (`aws budgets describe-budgets`) and a forced alarm reaches the delivery channel.

**Risks and fallbacks.** Forecast over budget: the single EC2 host. Lakekeeper re-registration fails: register tables from the latest metadata files with PyIceberg.

### M11: Launch hardening and the final fixture re-check

**Goal.** Someone other than the author can operate the platform from the public repository (O13).
**Out of scope.** New features.

1. **M11.1 Runbooks exercised.** Written or completed with `/runbook`, one per DESIGN section 11.4 entry: source drift, blocked vintage, correction (parser fix, conformance fix or wrong vintage time), capture gap, landing restore, restore drill, adding a source; each with a scripted game day in `tests/gameday/` on compose. Test first: e2e per runbook.
2. **M11.2 [P] README and quickstart.** The README quickstart placeholder from M0.3c becomes the tested quickstart; CI job `quickstart` runs the README commands verbatim on a fresh runner.
3. **M11.3 [P] Benchmark published.** `docs/benchmark.md` from `make bench` locally and on AWS, with method.
4. **M11.4 [P] Final fixture re-check.** Every fixture was committed under the precondition (M0.8), so this is a final re-check with `/audit`, recorded under `docs/audits/YYYYMMDD-fixture-licence-review/`. Per source: licence and access-terms evidence still current, `ATTRIBUTION.md`, slice sizes, RBA terms (attribution, no endorsement), no third-party tables; no real bytes from a publisher whose licence is not confirmed to permit redistribution; every synthetic fixture has `synthetic: true` and still matches the publisher's published structure; every adapter has a real-payload test in `make test-private` (O24).
5. **M11.5 [P] Public repository self-assessment.** With `/audit`: a self-assessment against OSPS Baseline Level 1, and the OpenSSF Best Practices passing badge applied for (`research/20261204-platform-engineering-best-practices#G-25`).
6. **M11.6 [P] Bot identity and required approval.** Needs: nothing in M11; the owner may do it earlier. The owner creates the bot identity (a GitHub App is recommended) with write permission on this repository only, and turns on the ruleset's approval rules (one CODEOWNERS approval, approval of the most recent push by someone other than the last pusher). Agents switch to pushing as the bot. `make repo-check` then fails when the approval rules are off (O19, ADR 0022, open item 9). Test first: unit `test_repo_check` with recorded responses: approval rules off fails once the bot is configured.

**Done-criteria**

- [ ] `pytest tests/gameday` passes and every runbook names the game-day test that exercises it.
- [ ] The `quickstart` CI job passes.
- [ ] `gitleaks detect` over the full history is clean.
- [ ] Final fixture re-check merged; `test_fixture_hygiene` passes; `make test-private` passes for every adapter, run by the owner, with its output in the gate record.
- [ ] OSPS Baseline Level 1 self-assessment merged under `docs/audits/`; `make repo-check` exits 0.
- [ ] The bot identity exists, agents push as it, and the ruleset's required approval is on: `make repo-check` exits 0 with the approval rules expected on, and the latest merged PR shows a bot author and an owner approval (`gh pr view <number> --json author,reviews`) (O19).
- [ ] `docs/benchmark.md` numbers match the latest `tests/bench/results/`.

**Risks and fallbacks.** The re-check finds a fixture whose terms changed: replace it with a smaller slice or a derived fixture and tell the owner, who decides any further step.

### v1.1: `apra_xlsx` adapter, housing affordability, household credit stress

**Goal.** Add the `apra_xlsx` archetype and the two remaining products (brief O10).
**Out of scope.** Products depending on products.

1. **V1.1 APRA source.** The `apra` Source contract from M1.6 (O14) re-checked for licence and access terms; golden fixtures under the fixture precondition: real bytes if the licence is confirmed to permit redistribution, otherwise synthetic (O24). Test first: contract.
2. **V1.2 `apra_xlsx` adapter.** Sheet and range mapping in the contract; XLSX doubles convert through their shortest round-trip representation (brief T11); library from the M8 ADR, or a new ADR. The institution key dimension uses a stable identifier (ABN or APRA id, decided in this task with the owner), never the institution name (`audits/20261204-design-docs#D25`). Test first: golden; property, float to Decimal round-trip; private, a real-payload test in `make test-private` over the APRA workbooks captured since M1 (O24). Time recorded in the PR description as a new-archetype onboarding.
3. **V1.3 [P] Inputs.** Needs: V1.2 for APRA only. ABS dwelling values, lending indicators and household income; RBA lending rates and credit aggregates; APRA MADIS; scaffolder, YAML only (captured since M1, APRA included, O14).
4. **V1.4 Products.** Housing affordability and household credit stress: contracts, methodology notes, dbt models, oracle reconciliation. Test first: dbt and property (inv 4, inv 7 for the new products).
5. **V1.5 Use case 3 on household credit stress.** The use case 3 Playwright journey repeated on household credit stress (DESIGN section 2). Test first: e2e (Playwright) and axe.

**Done-criteria**

- [ ] `pytest -m golden` passes for `apra_xlsx`, and `make test-private` passes for it, run by the owner; its PR records under 1 working day.
- [ ] Inv 4 and inv 7 tests and dbt reconciliation pass for both new products.
- [ ] `onboarding-scope` passed on every input PR.
- [ ] The use case 3 journey passes on household credit stress.

**Risks and fallbacks.** APRA file URLs change per release: discovery from the publication page in the adapter's fetch side, covered by golden fixtures.

## 4. Cross-cutting tracks

**Contracts and compiler**

- M0: models for all kinds, JSON Schema, lint, build skeleton, diff in CI.
- Generators arrive with their first consumer: JSON Schema (M0), pandera bronze and dbt silver (M2), checks (M3), codelists and calendars (M4), DAG specs (M5), product staging (M6), OpenAPI export (M7), catalog JSON and ODCS export (M8).
- Generated output goes to `build/` and is not committed; CI runs `k2e contracts build` before tests. The committed generated files are `contracts/schema/` and `services/api/openapi.json` (DESIGN section 5.6); each carries a generated marker, and CI fails if regenerating them changes them.
- Every contract PR passes lint and the diff bump check, plus `onboarding-scope` when labelled.

**Observability emission**

- M0 delivers the baseline and `assert_emits_signals`. Every task that adds a pipeline step adds that test in the same PR: land (M1); parse, bronze write, publish (M2); checks, events sync, correct (M3); probe (M4); downstream run, maintain (M5); product recompute (M6); exports (M8).
- Labels on `k2e_*` metrics stay within the allowlist, with OpenTelemetry instrumentation attributes as the named exception (ADR 0024); `run_id` and `vintage_id` go on logs, traces and lineage only (brief A8).
- Backends arrive in M7 locally and in M10 on AWS; until then telemetry goes to console and file transports.

**Documentation and ADRs**

- Each PR updates DESIGN when behaviour changes (CLAUDE.md workflow step 6).
- Runbooks (DESIGN section 11.4) are written when their scenario first exists (repository settings in M0, capture gap and landing restore in M1, source drift in M2, blocked vintage and correction in M3, adding a source in M4, unaudited publish, rebuild mismatch, late release and API SLO burn in M7, restore drill and host saturation in M10) and are exercised in M11.
- The README is kept true at every gate ("How to use this file", Gates); `CHANGELOG.md` is written by release-please and checked with `/changelog` (DESIGN section 12.4).
- Guides, in the four forms of DESIGN section 12.6: onboarding (M4), writing a product (M6), first as-of query, backtesting, coming from ALFRED or SDMX, and reference (M8), operating the platform (M11).
- ADRs that parallel PRs will write take numbers reserved in the milestone's work plan, so they never collide, and the reservation is listed in `docs/adr/README.md`. M0 reserves 0028 (YAML library, M0.0), 0029 to 0033 (results of S5, S1, S2, S3 and S4) and 0034 (result of S6). Other ADRs take the next free number. `adr-lint` keeps MADR headings and statuses valid.

**Security and supply chain**

- M0: public repository with the owner-applied ruleset (approval rules off until the bot identity exists, O19), CODEOWNERS and branch-and-PR flow with owner merges (O16, O17); gitleaks and push protection; CodeQL, dependency review and Scorecard; workflow hardening; locked installs and the dependency policy; actions pinned by SHA; images pinned by digest and run as non-root (`image-check`); fixture precondition and header allowlist; licence and access-terms gates; Claude Code deny rules.
- M1: OIDC only, trust on `main` from the issued subject, put-only capture role, Object Lock, `prevent_destroy`, locked Terraform state, plan on PR.
- M2: DuckDB extensions pinned and pre-installed, auto-install off; SBOM and vulnerability scan on the first built image.
- M5: Airflow constraints job. M7: rate limits, CORS, input validation. M9: PyPI Trusted Publishing and wheel attestation. M10: least-privilege IAM, no NAT gateway, public access blocked, image and SBOM attestations verified before deploy. M11: full-history secret scan, final fixture re-check, OSPS Baseline self-assessment, bot identity with required approval on (M11.6).

## 5. Traceability

Invariants are DESIGN section 6.5; measures are the success measures in DESIGN section 1.3.

| Item | Milestone | Proof |
|---|---|---|
| Inv 1: re-ingest is a no-op | M2 | `test_inv1_reingest_is_noop` (property), `test_ingest_twice_no_snapshot` (integration) |
| Inv 2: at most one current row | M2, M3 | `test_inv2_one_current_row` (property); `test_vintage_seq_total_order` (property, M2.8); generated dbt uniqueness test (M3.2) |
| Inv 3: as_of(T, S) equals replay oracle | M2 | `test_inv3_as_of_matches_oracle` (property); API property test (M2.11) |
| Inv 4: product equals transform of as-of inputs | M6, v1.1 | `test_inv4_product_equals_transform_of_as_of_inputs` (property) |
| Inv 5: rebuild reproduces the current slice | M2, M3, M5, M10 | `test_inv5_rebuild_reproduces_current_slice` (property, retracted facts excluded); `make rebuild`; nightly check; restore drill |
| Inv 6: every publish audited | M3 | `test_inv6_every_publish_audited`, `test_ledger_append_requires_check_result`; `k2e verify publishes` prints 0 |
| Inv 7: every gold row traces to landing | M6, v1.1 | `test_inv7_gold_rows_trace_to_landing` |
| Inv 8: published rows never updated or deleted | M2, M3, M5 | `test_inv8_published_rows_immutable`, `test_inv8_correction_preserves_prior_slices`, `test_maintain_preserves_as_of_system`, `test_maintain_spares_inflight_series_append` |
| Inv 1, 2, 5, 6 and 8 over operation sequences | M3, M5 | `test_pipeline_state_machine` (stateful property, M3.11, maintain rule from M5.4) |
| Measure 1: onboard a dataset in under 1 hour, YAML only | M4, M9 | `onboarding-scope` job; minutes recorded in onboarding PR descriptions |
| Measure 2: onboard an archetype in under 1 working day | M4, v1.1 | minutes recorded in the `rba_table` and `apra_xlsx` PR descriptions |
| Measure 3: generated artefacts match contracts | M0 onward | CI regenerates the committed generated files and fails on any diff (M0.6, M7.3) |
| Measure 4: temporal invariants hold | M2 to M6 | the invariant rows above; `k2e verify publishes` prints 0 nightly |
| Measure 5: rebuild is deterministic | M2, M5 | `make rebuild` exits 0 with no differences; nightly `k2e rebuild` in `nightly_ops` (M5.5) |
| Measure 6: products are point-in-time correct | M6, v1.1 | `test_inv4_product_equals_transform_of_as_of_inputs`; dbt output equals the Python oracle (M6.4, M6.5) |
| Measure 7: freshness 95% within 60 minutes | M7, M10 | SLI unit test on a simulated calendar (M7.6); live measurement from M10 (brief A13) |
| Measure 8: API p95 under 300 ms, local and AWS | M2, M10 | `make bench` locally (M2.12) and against AWS (M10) |
| Measure 9: Lighthouse 90 or more, zero axe violations | M8 | `lhci autorun`, axe jobs |
| Measure 10: agent accuracy 90% or more, 100% citations | M9 | committed eval results (M9.3) |
| Measure 11: core and `airflow` profiles under 4 GB | M0, M5 and every later gate | spike S4 (M0.16); `make e2e-airflow` peak memory (M5.7) |
| Measure 12: runs without Airflow | M2 onward | `make e2e` in CI on the core profile, which has no Airflow; `test_downstream_run_without_airflow` (M5.3) |
| Measure 13: restore within the RTO | M10 | `make restore-drill` elapsed time (M10.6); monthly `restore-drill.yml` if the owner approves it (O21) |
| Measure 14: published rate-limit contract | M7 | `test_rate_limit_429`, `test_viewer_address_keys_limit` (M7.2) |
| Measure 15: repository security evidence | M0 and every later gate | Scorecard workflow results; CodeQL alerts; `make repo-check` (M0.3, M0.3d) |

## 6. Decision log

Owner decisions, all dated 2026-12-04. O1 to O11 are in the decision brief; O12 to O14 are in `docs/research/20261204-platform-engineering-best-practices/008-owner-decisions.md`; O15 to O26 are in `docs/plans/20261204-v1-implementation-plan/002-owner-decisions-kickoff.md`; O27 to O30 are in `docs/plans/20261204-v1-implementation-plan/003-owner-decisions-m0-plan.md`; O31 to O34 are in `docs/plans/20261204-v1-implementation-plan/004-owner-decisions-wave-1.md`; O35 to O42 are in `docs/plans/20261204-v1-implementation-plan/005-owner-decisions-wave-1-review.md`; O43 and O44 are in `docs/plans/20261204-v1-implementation-plan/006-owner-decisions-wave-2-start.md`.

| Id | Decision | Recorded in |
|---|---|---|
| O1 | Gates, not dates; no week numbers | This plan; DESIGN section 16 |
| O2 | Silver and gold append-only; `vintage_to` and `system_to` derived in views | ADR 0013 |
| O3 | One table per dataset and per product, unified by views | ADR 0014 |
| O4 | Honest backfill; as-of before `history_starts_at` is an explicit problem | ADR 0013 |
| O5 | Event-driven pipeline: Postgres outbox plus Airflow assets, no broker | ADR 0015 |
| O6 | dbt owns bronze to silver and silver to gold; Python owns fetch, landing, parse, gate and commit | ADR 0016 |
| O7 | "As served at system time S" required; forward-only corrections; no rollback of published data | ADR 0013 |
| O8 | Early always-on raw capture to a versioned, Object-Locked S3 bucket | ADR 0017 |
| O9 | Repo visibility decided at launch; fixture hygiene from day one. Replaced by O13 | Replaced by O13; fixture hygiene stays (M0.8) |
| O10 | v1 products: real interest rates, labour market pulse; v1.1 adds the other two with `apra_xlsx` | DESIGN section 9.2; this plan (M6, v1.1) |
| O11 | MCP as a local stdio package; deterministic CI tests; scheduled pinned-model eval | ADR 0020 (amends 0011) |
| O12 | All bundles B1 to B8 approved; every gap G-01 to G-33 adopted, subject to the corrections in 008 | DESIGN v0.3; this plan; ADRs 0021 to 0027 |
| O13 | Public repository from the start, replacing O9; the owner sets visibility and settings, agents never do | ADR 0027 (amends 0012, 0017); this plan (M0.3b, M0.3c, M0.8, M11.4) |
| O14 | M1 captures APRA files from day one, stored and not served; APRA access terms recorded first | DESIGN sections 7.4 and 15; this plan (M1.6) |
| O15 | Code licence is Apache-2.0; ADR 0021 Accepted | ADR 0021; DESIGN sections 4 and 12.7; this plan (M0.3c, open item 11) |
| O16 | One root commit of the documents on `main`, pushed to `origin`; every later change through a branch and a PR | CLAUDE.md rule 14 and workflow; DESIGN sections 12.4 and 12.7; ADR 0022; this plan (principle 9) |
| O17 | Agents create branches, commit, push branches and open PRs; the owner reviews and merges every PR; agents never merge, push to `main` after the root commit, or change settings or visibility | CLAUDE.md rule 14, workflow and "Never"; DESIGN section 12.4; ADR 0022; this plan (principle 9, M0.3b) |
| O18 | Targets accepted: Scorecard 7.0 or more with zero high CodeQL alerts; 4-hour RTO; 120 API requests a minute per IP; 10,000 cells per `/revisions` page; 30 days of snapshot retention | DESIGN section 1.3; this plan (open item 13) |
| O19 | Bot identity deferred; agents push as the owner's account; required approval off until the bot exists, all other ruleset rules from M0; bot and required approval by M11 at the latest | ADR 0022 (interim state); CLAUDE.md rule 14; DESIGN section 12.4; this plan (M0.3b, M0.3c, M11.6, open item 9) |
| O20 | The User-Agent carries the repository URL and no email; `SECURITY.md` uses GitHub private vulnerability reporting, no mailbox | DESIGN sections 7.7 and 12.7; ADR 0027; this plan (M0.3c, M1.3, open item 6) |
| O21 | Standing approval for the read-only Terraform plan role on PRs; the monthly restore drill is decided at M10 with the cost model | CLAUDE.md "Ask before"; DESIGN sections 12.4 and 14; `docs/runbooks/README.md`; this plan (M1.7, M10.1, M10.6, open item 12) |
| O22 | The AWS budget hard stop is decided in the M10.1 cost-model ADR with real prices | CLAUDE.md "Ask before"; DESIGN section 14; this plan (M10.1, open item 3) |
| O23 | The IMF is out of v1 scope; M9 uses OECD, BIS and one of ECB or Eurostat, chosen by `/research`; the IMF may return after v1 with written permission | CLAUDE.md; DESIGN sections 1.2, 7.1 and 15; ADR 0007; this plan (M0.10b, M9, open item 10) |
| O24 | Real publisher bytes committed only with a confirmed licence that permits redistribution (ABS, RBA); synthetic fixtures (`synthetic: true`) for every other publisher; real payloads only in the S3 landing bucket, tested by `make test-private` | CLAUDE.md rule 7; DESIGN sections 12.3, 12.5, 13 and 15; ADRs 0007 and 0027; this plan (M0.8, M0.9, M0.10b, M2.3, M4.5, M9.4, M11.4, V1.1, V1.2) |
| O25 | Any record that describes relationships, flow, state or architecture carries a Mermaid diagram | CLAUDE.md Style; `docs/README.md`; DESIGN section 12.6; practice templates and skills |
| O26 | Kick-off: after O15 to O26 and the diagrams are committed, run `/work-plan` for M0 and start the tasks that need nothing from the owner | This plan ("Current milestone") |
| O27 | Commit metadata carries no personal email: the repository's local git email is the owner's GitHub noreply address; the root commit was rewritten once on the owner's instruction, and `main` is never force-pushed again | M0 work plan, working rules (`docs/plans/20261204-m0-foundations-and-spikes/001-plan.md`) |
| O28 | The 21 PLAN changes proposed by the M0 work plan and agreed by its reviewer are approved, with the reviewer's conditions on changes 6, 9, 19 and 21; change 11 is dropped; change 13 is ruled by the lead | This plan (M0, sections 2 and 4, M1, M4.4, M6.1); DESIGN sections 4, 5.2, 5.7 and 15; `docs/adr/README.md`; `docs/plans/20261204-m0-foundations-and-spikes/003-revisions.md` |
| O29 | The owner applies a minimal ruleset on `main` now: require a pull request, block force pushes, restrict deletions; the full checklist follows in M0.3c | This plan (M0.3c, open item 9) |
| O30 | The owner squash-merges pull requests; agents never force push, and update a stale branch by merging `main` into it | This plan (principle 9, M0.3c); M0 work plan, working rules |
| O31 | One-time permission: the lead session squash-merged pull request 1 on the owner's instruction; the owner still merges every other pull request | Decision record only (one-time) |
| O32 | One-time permission: the lead session applied squash merging only and ruleset `main-minimal` on `main` on the owner's instruction; agents still never change repository settings | `docs/runbooks/001-repository-settings.md` |
| O33 | The owner approves `.claude/settings.json` deny rules for force push, pushes to `main`, `gh pr merge`, GitHub API writes and `git config` changes (M0.3b) | `.claude/settings.json`; this plan (M0.3b) |
| O34 | One pull request per wave, not per task, replacing the M0 work plan's one branch and pull request per task | M0 work plan, waves |
| O35 | ABS needs at most one fetch a day, so the ABS fallback poll becomes daily | ADR 0035 (Proposed) |
| O36 | After the owner confirms ABS terms, a small spike checks that old CPI and Labour Force release files are complete and parseable; the owner then decides where archive ingest goes, and the plan does not change until then | Wave 1 findings (`docs/plans/20261204-m0-foundations-and-spikes/004-wave-1-findings.md`); no plan change until the spike reports |
| O37 | The local S3 stand-in is decided by research and a tournament of candidates, with real S3 only weighed seriously alongside; the owner decides from the tournament record | This plan (M0.18); spike S6; ADR 0034 (Proposed) |
| O38 | The removed bytecode file stays reachable in pull request 2's history, and pull request 2 is squash-merged as it is | Decision record only |
| O39 | The owner enables private vulnerability reporting before merging pull request 2 | Decision record only; not met before the merge: pull request 2 merged with the setting still off, and the lead session enabled it afterwards under O44 |
| O40 | Waves 2 to 6 keep full rigor: an independent review that re-runs everything, fixes, a re-review, then the owner merges | M0 work plan, waves; `docs/reviews/` |
| O41 | After the owner merges a wave, the lead starts the next wave without asking, stopping only for owner decisions (AWS, cost, invariants, licences, repository settings, ADR acceptance) | Decision record only |
| O42 | Commits carry no co-author trailer and, from then on, no email address in their messages; the email test's allowlist is empty; pushed history is never rewritten | `tests/repo/test_tracked_files.py` |
| O43 | ADR 0028 (ruamel.yaml) and ADR 0029 (50 examples per property on pull requests, 1,000 nightly, mutants nightly) are accepted | ADRs 0028 and 0029; `docs/adr/LOG.md` |
| O44 | One-time permission: the lead session enabled private vulnerability reporting on the owner's instruction, after pull request 2 merged with it still off; agents still never change repository settings | Decision record only (one-time) |

## 7. Open items for the owner

1. **Capture runner.** ADR 0017 (Accepted) chose a scheduled GitHub Action with an OIDC role, running hourly (brief A16, DESIGN section 7.4). If you prefer EventBridge Scheduler with a small container task for more reliable timing at a small cost, that is a new ADR amending 0017. Standard GitHub-hosted runners are expected to be free for a public repository; M1 confirms this for about 730 hourly runs a month.
2. **Archived vintages.** M0.10 answers whether usable archives exist. If they do, decide whether archive ingest joins M2 (as brief A14 says) or follows it as its own milestone.
3. **AWS budget hard stop.** Stays open until M10 (O22): the M10.1 cost-model ADR chooses alarm only or a hard stop, with real prices (candidate: an AWS Budgets action on the EC2 host); a hard stop must exclude the landing bucket.
4. **Repo visibility.** Closed by O13: public from the start. You make the repository public and apply the settings checklist (M0.3c); scheduled workflows may be disabled after 60 days without activity, which the landing-bucket alarm detects.
5. **Object Lock mode and retention.** Closed: ADR 0017 sets governance mode with a 10-year default retention; no runtime role may bypass it. Listed so you see it before the M1.7 `terraform apply`.
6. **Contacts.** Still open: the alert delivery channel. The contact-address part is closed by O20: the publisher-facing User-Agent carries the repository URL and no email address, and `SECURITY.md` uses GitHub private vulnerability reporting, with no mailbox.
7. **Eval.** Which Claude model to pin (recorded in an ADR amending 0020, M9.3), and the budget for the scheduled eval's API key.
8. **Capture scope.** Closed by O14: v1.1 ABS and RBA inputs and APRA workbooks are captured from M1 (M1.6), APRA stored and not served.
9. **Bot identity and settings.** Apply the minimal ruleset on `main` now (require a pull request, block force pushes, restrict deletions; O29), then the full M0.3c checklist (required checks, linear history, squash merge only, security settings), and run `make repo-check` (M0.3b, M0.3c, M0.3d). The bot identity is deferred (O19): until it exists, agents push as your account and the ruleset's required approval stays off. Create the bot (a GitHub App is recommended, write permission only) and turn required approval on by M11 at the latest (M11.6).
10. **IMF permission.** Closed by O23: the IMF is out of v1 scope, because its terms prohibit automated bulk download without explicit permission. M9 uses OECD, BIS and one of ECB or Eurostat (M0.10b). The IMF may return after v1 with recorded written permission.
11. **Code licence.** Closed by O15: Apache-2.0; ADR 0021 is Accepted.
12. **Standing AWS approvals.** Narrowed by O21: the read-only Terraform plan role on pull requests is approved. Still open: the monthly scheduled restore drill in its isolated environment (M10.6), decided at M10 with the cost model (M10.1).
13. **Targets.** Closed by O18: OpenSSF Scorecard 7.0 or more with zero high CodeQL alerts, a 4-hour platform RTO, 120 API requests a minute per IP, a 10,000-cell cap per `/revisions` page, and 30 days of snapshot retention are owner-approved.

## Appendix A: Where each command, target and store is introduced

Names and meanings are defined in DESIGN.md (command table and make targets in section 13; tables in sections 6.1 and 11.5). This table only says which task introduces each.

| Name | Purpose | Introduced |
|---|---|---|
| `make ci`, `make lint`, `make test`, `make bootstrap`, `make up`, `make down` | Developer entry points (brief A18) | M0.2, M0.12 |
| `make repo-check` | Read-only check of repository settings against the owner checklist | M0.3d |
| `k2e contracts build`, `k2e contracts diff --base <ref>`, `k2e contracts lint` | Compiler, change classification, lint | M0.5, M0.6 |
| `k2e fixtures record <source> <url> --name <name>` | Record a trimmed, scrubbed real golden fixture | M0.8 |
| `make test-private` | Adapter tests against real payloads in the S3 landing bucket; owner credentials, never in CI on pull requests | M2.3 |
| `k2e land <dataset> [--full]`, `k2e land --due` | Fetch, landing write, manifest; `--full` forces a full fetch | M1.5, M4.4 |
| `k2e landing verify [--freshness] [--integrity]` | Capture freshness and blob integrity checks | M1.5 |
| `k2e db migrate` | Apply plain SQL migrations to database `k2e` | M2.5 |
| `k2e ingest <dataset> [--no-fetch]` | Land, then process pending runs to a published vintage | M2.8 |
| `k2e publish <id> --run <run_id>` | Write-audit-publish of staged rows; the publish act is the `ops.publishes` append | M2.7, M3.4 |
| `k2e events sync` | Derive `ops.outbox` from ledger rows and fetch-log manifests | M3.5 |
| `k2e rebuild --namespace <ns>` | Rebuild from landing into a scratch namespace and compare (also `make rebuild`) | M2.9 |
| `k2e incidents list` | List rows of `ops.incidents` | M2.14 |
| `k2e reject <run_id> --reason <text>` | Mark a blocked run `rejected` | M3.7 |
| `k2e correct <id> [--keys <filter>] --reason <text>` | Forward-only correction publish | M3.9 |
| `k2e verify publishes` | Count ledger rows without a passing blocking result (correctness SLO) | M3.10 |
| `k2e probe <dataset>` | Release check; exit 0 new content likely, 3 unchanged, other codes errors | M4.3 |
| `k2e new dataset --archetype <a> --source <s> --flow <ref>` | Scaffold a dataset contract, fixtures and tests | M4.7 |
| `k2e downstream run [--consumer <name>]` | Consume the outbox without Airflow; also replays a new product's history | M5.3, M6.8 |
| `k2e maintain [<id>]` | Expire, compact, remove orphans and old staging after ledger rows exist | M5.4 |
| `k2e slo report` | Compute the SLIs and remaining error budgets of DESIGN section 11.2 | M7.6 |
| `k2e query <series_key> [--as-of T] [--as-of-system S]` | As-of query from the terminal, through the same views as the API | M2.11 |
| `make seed`, `make e2e`, `make bench`, `make rebuild` | Fixture load, end to end, serving benchmark, rebuild compare | M2 |
| `make e2e-airflow`, `make up-obs`, `make restore-drill` | Airflow end to end, observability stack, restore drill | M5, M7, M10 |
| `ops.publishes` | Iceberg ledger | M2.7 |
| `ops.ingest_ledger`, `ops.incidents`, `ops.check_results`, `ops.outbox`, `ops.leases`, `ops.outbox_deliveries` | Postgres tables in database `k2e`, schema `ops` | M2.5, M2.14, M3.3, M3.5, M3.6, M5.3 |
| `tests/fixture_server/`, `tests/fixtures/derived/` | Local publisher stand-in; generated fixtures, never hand-edited | M1.2, M2.10 |
