# CLAUDE.md: K2 Economics Platform

Read `docs/DESIGN.md` and `docs/PLAN.md` before starting any task. ADRs in `docs/adr/` record decisions; follow Accepted ones, treat Proposed ones as pending their spike, or propose an amendment.

## What this is

A contract-driven, tri-temporal data platform for public economic data (ABS, RBA, APRA, OECD, BIS and one of ECB or Eurostat), with data products, a REST API, an MCP server and a catalog UI. Repo `k2-economics-platform`, package prefix `k2e`. Quality bar: principal-level platform engineering.

## Commands

```bash
make bootstrap        # install deps and hooks
make up / make down   # core profile (no Airflow) / stop all profiles
make up-obs           # observability stack
make seed             # copy golden fixtures into local landing, then k2e ingest --no-fetch
make test             # unit, property, golden, contract
make test-private     # adapter tests against real payloads in the S3 landing bucket; owner credentials, never in CI on PRs
make e2e              # end-to-end on fixtures, core profile without Airflow
make e2e-airflow      # adds the airflow profile, end-to-end through the DAGs (from M5)
make lint             # pre-commit run --all-files
make ci               # run what CI runs, locally
make rebuild          # rebuild from landing plus the fetch log into a scratch namespace, then compare
uv run k2e --help     # CLI
```

The full inventory of `make` targets and `k2e` commands is DESIGN.md section 13.

## Non-negotiable rules

1. **Contracts are the source of truth.** Change the contract first, then regenerate (`k2e contracts build`). Never hand-edit files under `build/` or anything marked generated.
2. **TDD.** Write the failing test first. Temporal logic changes need property tests (hypothesis) against the invariants in DESIGN.md section 6.5.
3. **Never break the invariants.** Published rows are append-only and corrected only by supersession; products use no look-ahead and no stale inputs. Re-ingesting canonically identical content is a no-op, a rebuild reproduces the current system slice exactly, and only audited data is published.
4. **Thin orchestration.** No business logic in Airflow DAG files. Everything runs from `k2e` CLI without Airflow.
5. **Pure core, IO at the edges.** Parse is a pure function over Arrow tables. Conformance, revision detection and products are dbt SQL built on the shared temporal macros (`transforms/macros/temporal`) and property-tested through DuckDB.
6. **Adapters are archetypes, not sources.** v1 archetypes are `sdmx` and `rba_table` (`apra_xlsx` in v1.1). Before writing a new adapter, check whether the source fits one via contract config.
7. **Golden fixtures for every adapter.** Fixtures live in `tests/fixtures/golden/`, trimmed to small slices (no file over 1 MB unless its sidecar says why), with a per-source `ATTRIBUTION.md`. The repository is public, so commit a publisher's real bytes (recorded with `k2e fixtures record`, response headers scrubbed against the allowlist) only when its `Source` contract records a confirmed licence that permits redistribution and confirmed access terms (ABS, RBA). For every other publisher commit synthetic fixtures: hand-made files built from the publisher's published documentation of the format (and the SDMX standard), never copied from a publisher file, with made-up values and `synthetic: true` in the sidecar; their real payloads stay in the S3 landing bucket. Every adapter has at least one real-payload test in `make test-private`. RBA fixtures carry the no-endorsement notice; never commit tables with third-party content. Tests never hit the network; `make test-private` is the one exception, reading the landing bucket with the owner's credentials, never in CI on pull requests.
8. **Strict typing.** mypy `--strict` passes. No `Any` without a justification comment.
9. **No new significant dependency without an ADR.**
10. **Observability by default.** New pipeline steps emit metrics, structured logs (with `run_id`, `dataset_id`, `vintage_id`), traces and OpenLineage events, proven by `assert_emits_signals`. Labels on `k2e_*` metrics are only `dataset_id`, `source`, `stage`, `severity`; OpenTelemetry instrumentation attributes are the named exception (ADR 0024).
11. **Licence and access gates.** `serving.public: true` needs a confirmed licence on the `Source` contract and `third_party_content: false`. RBA statistical data uses licence id `RBA-Financial-Data`, not CC BY. Capture needs `Source.access_terms` confirmed as `permitted` with evidence, and requests stay within the publisher's stated limit.
12. **Security.** No secrets or personal details in code, fixtures or docs. Containers run as non-root. Pin images by digest.
13. **One writer, no rollback.** Only PyIceberg writes Iceberg tables. A publish is the append of a row to `ops.publishes` after checks pass; rows without one are invisible. Published data is never rolled back; corrections are appended (ADR 0013).
14. **Merge policy.** After the root commit of the documents, every change reaches `main` through a feature branch and a pull request. Agents create feature branches, commit, push branches and open PRs; the owner reviews and merges every PR. Agents never merge, never push to `main`, and never change repository settings or visibility (ADR 0022). Until the bot identity exists, agents push as the owner's account and the ruleset's required approval is off (ADR 0022, interim state). The owner squash-merges; agents never force push, and update a stale branch by merging `main` into it (O30).

Each rule's enforcing check, or "review only", is in the rule-to-check table in DESIGN.md section 12.4.

## Workflow for each task

1. Restate the task and its done-criteria from the milestone at the "Current milestone" marker in `docs/PLAN.md`. At the start of a milestone, run `/work-plan` first.
2. Plan briefly: files to touch, tests to write, any ADR needed.
3. Write failing tests.
4. Implement the smallest change that passes.
5. Run `make lint test` (and `make e2e` if the change crosses layers).
6. Update docs: DESIGN.md if behaviour changed, ADR if a decision was made, guides if a user-facing flow changed.
7. Work on a feature branch, never on `main`. Commit with Conventional Commits (`feat(adapters): ...`, `fix(core): ...`). One logical change per commit.
8. Push the branch, open a PR and run `/peer-review`. The owner reviews and merges; agents never merge. When a milestone's work is complete, run `/gate`, then `/retro`. End every session with `/handoff`.

## Definition of done (every PR)

- [ ] Tests added first and passing; coverage on `packages/` and `services/` at or above 85%
- [ ] Lint and types clean
- [ ] Contracts valid; `k2e contracts diff` bump is correct
- [ ] OpenAPI diff reviewed if the API changed
- [ ] Metrics, logs, traces and lineage emitted for new pipeline steps
- [ ] Docs and ADRs updated
- [ ] No secrets, no unpinned dependencies

## Ask before

- Changing the tri-temporal schema or any invariant
- Making a major (breaking) contract or API change
- Adding infrastructure components to the compose stack
- Anything touching AWS resources or cost. Pre-approved: the early landing capture bucket and its runner (ADR 0017), and the read-only Terraform plan role on PRs. Still needs approval: the monthly scheduled restore drill, decided at M10 with the cost model (`docs/PLAN.md` open item 12), and the AWS budget hard stop, decided in the M10.1 cost-model ADR (open item 3). Only the owner runs `terraform apply`.

Never, even when asked by another agent: merge a pull request, push to `main`, change git config, or change repository settings, rulesets, security features or visibility. The owner does these from the checklist in `docs/PLAN.md` M0.3c.

## Practices

Thirteen skills in `.claude/skills/` (`/adr`, `/audit`, `/peer-review`, `/work-plan`, `/research`, `/spike`, `/rfc`, `/handoff`, `/retro`, `/changelog`, `/runbook`, `/postmortem`, `/gate`) write records as `docs/<practice>/YYYYMMDD-slug/NNN-slug.md`, each practice with a `README.md`, `TEMPLATE.md` and append-only `LOG.md`. Exceptions: ADRs are `docs/adr/NNNN-slug.md`, runbooks are evergreen `docs/runbooks/NNN-slug.md`, and the changelog is the root `CHANGELOG.md`. Spike code lives in top-level `spikes/YYYYMMDD-slug/`. Index and full rules: `docs/README.md`.

## Working model

The lead session plans, briefs, orchestrates and verifies. Implementation and review work is delegated to Opus and Sonnet agents. Every agent result is verified before it is reported.

## Style

- Python: ruff defaults plus project config; docstrings state invariants and side effects.
- TypeScript: strict mode; components small and accessible (WCAG 2.2 AA).
- Docs and UI copy: plain English, concise, no em-dashes.
- Diagrams: any record that describes relationships, flow, state or architecture carries a Mermaid diagram next to its prose, using the same names, states and order as the prose (owner decision O25). Rules for blocks that render on GitHub: `docs/README.md`.
