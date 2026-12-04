# Plan: M0 Foundations and spikes

- Date: 2026-12-04
- Practice: work-plan
- Status: Draft
- Author: lead session; agents used: Opus (drafted this plan), Opus (independent review, [002-review.md](002-review.md)), Opus (revision after review, [003-revisions.md](003-revisions.md))
- Links: [PLAN.md](../../PLAN.md) section 3, M0; ADRs [0002](../../adr/0002-monorepo-python-typescript.md), [0003](../../adr/0003-airflow-orchestration.md), [0004](../../adr/0004-iceberg-rest-catalog-duckdb.md), [0006](../../adr/0006-contract-first.md), [0007](../../adr/0007-archetype-adapters.md), [0008](../../adr/0008-quality-and-wap.md), [0016](../../adr/0016-dbt-owns-silver-and-gold.md), [0021](../../adr/0021-code-licence.md), [0022](../../adr/0022-review-enforcement.md), [0024](../../adr/0024-telemetry-semantic-conventions.md), [0025](../../adr/0025-slsa-build-level-2.md), [0027](../../adr/0027-public-repository.md); [owner decisions O15 to O26](../20261204-v1-implementation-plan/002-owner-decisions-kickoff.md); [owner decisions O27 to O30 and lead rulings](../20261204-v1-implementation-plan/003-owner-decisions-m0-plan.md); [last handoff](../../handoffs/20261204-design-plan-and-practices/001-handoff.md). No prior gate or retro: M0 depends on nothing. No audit finding is deferred to M0 (`audits/20261204-design-docs#A6`, `#A12`, `#A17` and `#A36` are resolved by PLAN M0.6, M0.11 and the spikes, which this plan carries).

## Goal

PLAN.md M0 goal: "A public repository where every change reaches `main` through a pull request the owner merges (O16, O17), `make ci` mirrors CI, contracts validate and diff, every pipeline step can prove it emits all four signals, the core stack runs, and the five risky technology bets are settled." This plan gets there with the fewest PRs that satisfy every done-criterion, builds nothing for later milestones, and keeps agents busy while owner-only work is pending.

M1 may start once M0.0 to M0.9 are merged (PLAN section 2), and capture comes first because a missed vintage is lost for good (PLAN principle 2). So the owner is asked to merge the M0.0 to M0.9 chain ahead of the spikes, and to give OT1 and OT5 early.

## Acceptance criteria

Quoted verbatim from `docs/PLAN.md`, section 3, "M0: Foundations and spikes", **Done-criteria**:

- AC1: CI job `clean-checkout` runs `make bootstrap && make ci` on a fresh runner and passes.
- AC2: `pytest tests/contracts` passes: every file in `tests/contracts/invalid/` fails lint with its expected error, including the licence gate.
- AC3: Diff classification tests pass, and the `contracts` job fails on a seeded under-bumped contract (run at the gate on a throwaway branch, after M0.9).
- AC4: `assert_emits_signals` unit tests pass.
- AC5: `make up && pytest tests/integration/test_core_stack_healthy.py` passes.
- AC6: `test_fixture_hygiene` passes, including the precondition, for every committed fixture; real ABS and RBA fixtures exist; OECD, BIS and third-publisher fixtures exist, synthetic (`synthetic: true`) unless the publisher's licence is confirmed to permit redistribution (O24).
- AC7: `make lint` fails on a seeded violation of `workflow-check`, `image-check` and `dependency-adr-check`; `test_claude_settings_deny` and `test_rule_check_table` pass.
- AC8: `test_community_files` and `test_repo_check` pass, and `make repo-check` exits 0 against the repository once the owner has applied the checklist, with the approval rules off as the O19 interim state.
- AC9: CodeQL, dependency review and Scorecard workflows succeed on `main` (`gh run list --workflow <file> --branch main --limit 1`), and the Scorecard badge is in the README.
- AC10: `LICENSE` holds the Apache-2.0 text of ADR 0021 (Accepted, O15).
- AC11: the exit-criteria script in each `spikes/YYYYMMDD-sN-slug/` exits 0 for S1 to S5, or the result ADR records the adopted fallback; each spike has a record under `docs/spikes/`; result ADRs Accepted; 0003 (S4), 0004 (S1, S2), 0008 (S2) and 0016 (S3, S5) are Accepted or Amended.
- AC12: Archive-availability, sizing and third-SDMX-publisher records merged under `docs/research/`.

Demo (PLAN section 2): `make bootstrap && make up && make ci`, then `make repo-check`.

## Working rules for this milestone

- **Branch and PR (O17, O30).** One task or split part, one branch, one PR. Agents branch, commit, push branches and open PRs. The owner reviews and squash-merges every PR, so the PR title becomes the commit on `main` and must be a Conventional Commit. Agents never merge, never push to `main`, never change repository settings, rulesets or visibility, and create no AWS resources. Until the bot identity exists, agents push as the owner's account (O19).
- **No force push (O30).** Agents never force push, with any flag. A stale branch is updated by merging `main` into it. Work stacked on an open dependency PR stays local and unpushed until the dependency merges; it is then moved onto `main` with `git rebase --onto main <dependency branch>` and pushed for the first time, so it never needs a force push. A check that needs a red run gets its own throwaway branch and draft PR, which the agent closes afterwards.
- **Commit identity (O27).** Commits use the repository's local git identity, already set to the owner's GitHub noreply address. Agents never change git config, global or local. No commit, file, fixture or PR body carries an email address.
- **No publisher requests before confirmed terms (lead rulings 3 to 5).** No agent sends a request to a publisher's data, API or structure endpoints, and no real publisher bytes are recorded, even locally, until the owner has confirmed that publisher's licence and access terms in its `Source` contract. In M0 that happens only for ABS and RBA, inside M0.9a, after OT1. Reading a publisher's published documentation and terms pages for a `/research` record is not such a request and is allowed, at human pace: page by page, with no crawling and no bulk download (lead ruling on the open items, 003-revisions.md). Synthetic fixtures are authored by us from the publisher's published documentation of the format and from the SDMX standard itself, not from a fetched structure message, and no publisher file is copied verbatim, unless that publisher's licence permits redistribution (ruling 4). A table with any third-party series is never committed (ruling 5).
- **Test first.** The named test is committed failing before the implementation. Tests never hit the network: hook environments are installed by `make bootstrap`, the fixture recorder is tested with a fake fetcher, and `make repo-check` is tested on recorded responses.
- **Starting work.** A task starts when its PLAN dependencies are merged; every part of a split task waits for the PLAN task's dependencies, so the waves below follow PLAN.md as revised. Under the PLAN convention a task without `[P]` (M0.2, M0.3) depends on every earlier task in the list; M0.5 and M0.6 are `[P]` (lead ruling on the open items), so the contracts chain does not wait for the review-enforcement tasks.
- **Lint before CI exists (R-14).** M0.2a merges first in wave 2. Until M0.3.2 merges, each PR description pastes the output of `make lint` (before M0.2a: `uv run ruff check`, `uv run ruff format --check` and `uv run mypy --strict`), and the reviewer agent re-runs it.
- **Shared files.** `uv.lock` is regenerated with `uv lock` after merging `main`, never hand-merged. Every `docs/**/LOG.md` is append-only; `.gitattributes` (M0.1) sets `merge=union` on them, which helps local merges only, because GitHub's merge ignores merge drivers and wave 1 runs before M0.1 lands; a LOG conflict is resolved by hand when `main` is merged into the branch, keeping both rows (R-20). The `Makefile`, `k2e_cli/main.py`, `.pre-commit-config.yaml`, `ci.yml` and the root `pyproject.toml` have at most one editor per wave, with one exception: in wave 4, M0.3d and M0.12 add different `Makefile` targets, and whichever merges second merges `main` and keeps both. A task that edits one of these files also waits for the file's previous editor to merge.
- **ADR numbers.** Reserved so parallel PRs never collide, and listed in `docs/adr/README.md`: 0028 YAML library (M0.0), 0029 S5 result, 0030 S1 result, 0031 S2 result, 0032 S3 result, 0033 S4 result, 0034 S6 result (S3 stand-in). Any other ADR takes the next free number (0035 onward). A reserved number that ends up unused stays unused.
- **ADR status lines (R-19).** Each result-ADR PR edits only the status lines its outcome changes. After the owner's acceptance comment on that PR (OT4), its agent sets the status, removes the `Accepted when:` line and appends the `docs/adr/LOG.md` row before the owner merges. The gate PR updates the status sentence in DESIGN section 4 and the M0 spike sentence in `docs/spikes/README.md`.
- **Agents.** Opus for design-heavy tasks (contracts, observability, hygiene, synthetic fixtures, spikes), Sonnet for mechanical and research tasks. A reviewer agent runs `/peer-review` on every PR before the owner reads it.

## Tasks

Task ids keep the PLAN ids. A split task takes a letter (M0.2a, M0.2b); where PLAN already uses the next letters, the split takes a digit (M0.3.1, M0.3.2). "pre-M0.12" is a `/research` run, not a PLAN task, so it has no PLAN dependency.

| ID | Task (one PR) | Wave | Who | Depends on (PLAN) |
|---|---|---|---|---|
| M0.0 | ADR 0028: YAML library for contracts and repository tooling | 1 | Agent (Opus); owner accepts (OT4) | none |
| M0.1 | Workspace | 1 | Agent (Sonnet) | none |
| M0.3c | Public repository files and owner checklist runbook | 1 | Agent (Sonnet) | none |
| M0.10 | Archive-availability research | 1 | Agent (Sonnet) | none |
| M0.10b | Third SDMX publisher research | 1 | Agent (Sonnet) | none |
| M0.11 | Sizing research | 1 | Agent (Sonnet) | none |
| M0.17 | Spike S5, property-testing compiled dbt SQL | 1 | Agent (Opus) | none |
| pre-M0.12 | S3 stand-in image research (MinIO status) | 1 | Agent (Sonnet) | none |
| M0.18 | Spike S6, S3 stand-in tournament; result ADR 0034 | 2 | Agent (Opus); owner accepts ADR 0034 (OT8) | none (proposed PLAN task); uses the pre-M0.12 record |
| M0.2a | Make, third-party hooks, commit-message lint, YAML library | 2 | Agent (Sonnet) | M0.0, M0.1 |
| M0.3b | Review enforcement and agent guardrails | 2 | Agent (Sonnet); owner go-ahead OT5 | M0.1 |
| M0.4a | Contract models: Source, Dataset, Calendar | 2 | Agent (Opus) | M0.1 |
| M0.7 | Observability baseline and `assert_emits_signals` | 2 | Agent (Opus) | M0.1 |
| M0.8a | `k2e fixtures record` | 2 | Agent (Sonnet) | M0.1 |
| M0.2b | Local hooks: `adr-lint`, `workflow-check`, `image-check`, `dependency-adr-check` | 3 | Agent (Sonnet) | M0.2a |
| M0.4b | Contract models: Product, Codelist; committed JSON Schema | 3 | Agent (Opus) | M0.4a |
| M0.3.1 | Security workflows: CodeQL, dependency review, Scorecard | 4 | Agent (Sonnet) | M0.2 |
| M0.3.2 | CI skeleton: `ci.yml`, coverage floor, dependency scan, Renovate and pnpm policy | 4 | Agent (Sonnet) | M0.2 |
| M0.3d | `make repo-check` | 4 | Agent (Sonnet) | M0.2, M0.3c |
| M0.12 | Compose core stack | 4 | Agent (Sonnet) | M0.2; ADR 0034 accepted (OT8) |
| M0.5 | `k2e contracts lint` | 4 | Agent (Opus) | M0.0, M0.4; follows M0.2b on `.pre-commit-config.yaml` |
| M0.6 | `k2e contracts build` and `diff`; the `contracts` CI job | 5 | Agent (Opus) | M0.3, M0.5 |
| M0.8b | Fixture hygiene and precondition | 5 | Agent (Opus) | M0.8a; M0.4, M0.5 |
| M0.13 | Spike S1, write path | 5 | Agent (Opus) | M0.11, M0.12 |
| M0.9a | ABS and RBA Source contracts and real fixtures | 6 | Agent (Sonnet); records only after OT1 | M0.5, M0.8 |
| M0.9b | Synthetic fixtures: OECD, BIS, third publisher | 6 | Agent (Opus) | M0.5, M0.8, M0.10b |
| M0.14 | Spike S2, write-audit-publish | 6 | Agent (Opus) | M0.13 |
| M0.15 | Spike S3, dbt write path | 6 | Agent (Opus) | M0.13 |
| M0.16 | Spike S4, Airflow footprint | 6 | Agent (Opus) | M0.12, M0.13 |
| Gate | `/gate` M0, then `/retro` | after 6 | Lead; owner runs `make repo-check` | all tasks; OT1, OT2, OT4 |

### Task details

**M0.0 ADR 0028: YAML library.** Branch `docs/m0-0-adr-0028-yaml-library`.
- Failing test first: none (decision record); `adr-lint` checks it from M0.2b.
- Files: `docs/adr/0028-yaml-library.md`, `docs/adr/LOG.md`.
- Decides PyYAML safe loading or ruamel.yaml for contracts (M0.5) and repository tooling (M0.2a, M0.2b, M0.3). Deciding factor: YAML 1.1 coercions (an unquoted `NO` region code becomes `false`, unquoted dates become dates). States that no code imports the PyYAML that pre-commit and yamllint bring in transitively. Rule 9.
- Proves done: `grep '^## ' docs/adr/0028-*.md` lists Context and problem statement, Decision drivers, Considered options, Decision outcome and Consequences, in that order (R-24); owner sets Accepted in review (OT4).

**M0.1 Workspace.** Branch `build/m0-1-workspace`.
- Failing test first: `packages/k2e-cli/tests/test_version.py::test_k2e_version_runs` (runs `k2e --version`, expects exit 0 and the package version).
- Files: `pyproject.toml` (uv workspace over `packages/*`; dev group pytest, pytest-cov, ruff, mypy, pre-commit, all under ADR 0002), `uv.lock`, `.python-version`, `packages/k2e-contracts/` (`pyproject.toml`, `src/k2e_contracts/__init__.py`, `py.typed`), `packages/k2e-cli/` (`pyproject.toml` with the `k2e` entry point, `src/k2e_cli/main.py` on stdlib `argparse`, `py.typed`, the test), `package.json` (prettier only, `packageManager` pin), `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `.env.example`, `.gitignore` (`build/`, `.env`), `.gitattributes` (`docs/**/LOG.md merge=union`).
- Not created: `k2e-core`; M1.1 creates it (PLAN M0.1).
- Proves done: `uv sync --locked && uv run pytest packages/k2e-cli && uv run k2e --version`.

**M0.3c Public repository files and owner checklist.** Branch `docs/m0-3c-public-repo-files`. Merge first: the root commit is public without a licence.
- Failing test first: `tests/repo/test_community_files.py::test_community_files` (files exist; README links `LICENSE`, `CONTRIBUTING.md` and `SECURITY.md` and carries the Scorecard badge; the SHA-256 of `LICENSE` equals that of the canonical Apache-2.0 text, whose source URL the test names (R-24); no email address in any community file).
- Files: `LICENSE` (the canonical Apache-2.0 text), `README.md` (purpose, status, CI and Scorecard badges, Mermaid architecture diagram, quickstart placeholder, one paragraph on code under Apache-2.0 and data under publisher terms), `SECURITY.md` (GitHub private vulnerability reporting, O20), `CONTRIBUTING.md` (points to CLAUDE.md and PLAN.md; contributions under Apache-2.0; PR titles are Conventional Commits because of squash merge), `CODE_OF_CONDUCT.md`, `CITATION.cff` (an entity author, no personal details), `.github/ISSUE_TEMPLATE/{bug.yml,feature.yml,config.yml}`, `docs/runbooks/001-repository-settings.md`, `docs/runbooks/LOG.md`, the test.
- The runbook is the PLAN M0.3c checklist: it completes the minimal ruleset of O29; squash merge only, with the PR title as the default squash commit message (O30); code scanning through the advanced setup with default setup off; the Renovate GitHub App; each required check (`clean-checkout`, `dependency-scan`, `contracts`, CodeQL, dependency review) added only after its job's first green run.
- Proves done: `uv run --with pytest pytest tests/repo/test_community_files.py` (works before M0.1 merges), later `make test`; after merge `gh api --method GET 'repos/{owner}/{repo}/license' --jq .license.spdx_id` prints `Apache-2.0`.

**M0.10 Archive-availability research.** Branch `docs/m0-10-archive-availability`. With `/research`.
- Failing test first: none (research record).
- Files: `docs/research/YYYYMMDD-archive-availability/001-findings.md`, `docs/research/LOG.md`.
- Reads publisher pages only; downloads no archived file (ruling 3).
- Proves done: the record gives yes or no, licence and evidence for every v1 and v1.1 input (feeds brief A14, open item 2).

**M0.10b Third SDMX publisher research.** Branch `docs/m0-10b-third-sdmx-publisher`. With `/research`.
- Failing test first: none (research record).
- Files: `docs/research/YYYYMMDD-third-sdmx-publisher/001-findings.md`, `docs/research/LOG.md`.
- Reads ECB and Eurostat licence and terms pages only; no request to either API (ruling 3). The record also notes where each publisher documents the structure (dataflow, data structure definition, codes) of one candidate dataflow, for M0.9b.
- Proves done: the record chooses ECB or Eurostat (O23) with evidence that its licence permits redistribution and its terms permit automated access. Its fixture is built in M0.9b; its `Source` contract is written in M9.4 (PLAN M0.10b).

**M0.11 Sizing research.** Branch `docs/m0-11-sizing`. With `/research`.
- Failing test first: none (research record).
- Files: `docs/research/YYYYMMDD-sizing/001-findings.md`, `docs/research/LOG.md`.
- Built from published documentation (release frequency, documented dimensions and codes, series lists), with no request to a publisher's data endpoints (ruling 3, R-06); the synthetic fixtures ruling 3 also allows do not exist in wave 1 and cover no v1 input. A figure that needs a full payload is marked as an estimate with its method.
- Proves done: for each v1 input (DESIGN 9.2), series count, rows per full payload, vintages per year, projected change-only rows after five years, and the method.

**M0.17 Spike S5.** Branch `spike/m0-17-s5-dbt-sql-property-tests`. See "Spikes".
- Files: `spikes/YYYYMMDD-s5-dbt-sql-property-tests/`, `spikes/README.md` (referenced by `docs/README.md`, does not exist yet), `.github/workflows/spikes.yml` (on `pull_request` with paths limited to the S5 directory, and `workflow_dispatch` with a directory input; `permissions: contents: read`; actions pinned by SHA; removed by the gate PR, R-16), `docs/spikes/YYYYMMDD-s5-dbt-sql-property-tests/{001-charter.md,002-results.md}`, `docs/spikes/LOG.md`, `docs/adr/0029-*.md`, `docs/adr/LOG.md`.

**pre-M0.12 S3 stand-in image research.** Branch `docs/m0-pre-12-s3-stand-in-image`. With `/research` (R-26).
- Failing test first: none (research record).
- Files: `docs/research/YYYYMMDD-s3-stand-in-image/001-findings.md`, `docs/research/LOG.md`.
- Question: does MinIO still publish a maintained community image that can be pinned by digest and run as non-root, with versioning and Object Lock (needed by M1.4's tests)? Does the Lakekeeper image run as non-root and expose a health endpoint? If MinIO has no maintained image, the record compares replacements, and an ADR (next free number) records the choice for the owner to accept (lead ruling 9; "Ask before" because it changes a compose component).
- Proves done: the record answers both questions with sources; the ADR exists if a replacement is needed.
- Outcome (wave 1): partly complete; MinIO is unmaintained. The choice moves to spike S6 (M0.18) and its result ADR 0034 (O37, lead ruling 2 of [005-owner-decisions-wave-1-review.md](../20261204-v1-implementation-plan/005-owner-decisions-wave-1-review.md)).

**M0.18 Spike S6, S3 stand-in tournament.** Branch `spike/m0-18-s6-s3-stand-in`. See "Spikes". Proposed as a new PLAN task (see "Proposed changes to PLAN.md").
- Files: `spikes/YYYYMMDD-s6-s3-stand-in/` (run script, spike-local compose file, lock file), `docs/spikes/YYYYMMDD-s6-s3-stand-in/{001-charter.md,002-results.md}`, `docs/spikes/LOG.md`, `docs/adr/0034-*.md`, `docs/adr/LOG.md`.
- Needs Docker on the agent's machine. Creates no AWS resources.

**M0.2a Make, third-party hooks and commit-message lint.** Branch `build/m0-2a-make-precommit`.
- Failing test first: `tests/hooks/test_seeded_violations.py::test_hook_fails_on_seeded_violation[<hook>]` and `::test_hook_passes_on_clean_input[<hook>]` for ruff, ruff-format, mypy, yamllint, prettier, gitleaks, actionlint and `commit-msg-lint`. Each case runs in a scratch git repository in `tmp_path` with this repository's hook config, stages the seed, and runs the hook with its own stage and arguments: gitleaks scans staged changes, and `commit-msg-lint` runs at the `commit-msg` stage with a message file (R-15). The gitleaks seed is assembled from fragments at run time, so no secret-shaped string is committed or pushed. `tests/hooks/test_commit_msg_lint.py::test_range_skips_merge_commits` and `::test_pr_title_checked` (R-04).
- Files: `Makefile` (`bootstrap`: `uv sync --locked`, `pnpm install --frozen-lockfile`, hook install with environments and the `commit-msg` type; `lint`; `test`: pytest with `--cov=packages`, `services` added when it exists, excluding the `integration` marker (R-03); `ci`: lint, test, `uv lock --check`, `commit-msg-lint` over `$(git merge-base origin/main HEAD)..HEAD` with merge commits skipped, and over `PR_TITLE` when that variable is set (R-04)), `.pre-commit-config.yaml` (revisions pinned by SHA; mypy runs from the workspace environment so it sees package types, and skips `spikes/`), `ops/scripts/commit_msg_lint.py` (stdlib regular expression for Conventional Commits; no new dependency), `.yamllint.yaml`, `.prettierignore` (Markdown excluded so `make lint` never rewrites the docs' tables), ruff and mypy config and `[dependency-groups]` dev with the YAML library of ADR 0028 in `pyproject.toml` (R-13), `uv.lock`, the tests.
- Proves done: `make bootstrap && make lint && uv run pytest tests/hooks`.

**M0.3b Review enforcement and agent guardrails.** Branch `ci/m0-3b-review-enforcement`. Writing `.claude/settings.json` changes Claude Code's permission configuration, so the agent needs the owner's own go-ahead in its session (OT5, lead ruling 7); a brief from the lead is not enough.
- Failing test first: `tests/repo/test_review_enforcement.py::test_claude_settings_deny` checks each deny pattern against sample commands, using Claude Code's matching rules (R-24): it must block `git push origin main`, a refspec ending in `:main`, `git push --force`, `git push -f`, `--force-with-lease`, `gh pr merge`, `gh api` writes (`-X` or `--method` other than GET, `-f`, `-F`, `--input`), `terraform apply`, AWS write commands, `gh repo edit` and other settings or visibility changes, and edits and writes under `build/`; it must allow `git push -u origin <feature branch>` and `gh pr create` (R-10). `::test_rule_check_table` parses the numbered rules and the "Ask before" bullets from CLAUDE.md and asserts each has a row in the DESIGN 12.4 table, so a new rule without a row fails (R-24). `::test_codeowners_and_pr_template` (owner on `*` and on the five named paths; the template carries the CLAUDE.md definition of done).
- Files: `.github/CODEOWNERS`, `.github/pull_request_template.md`, `.claude/settings.json`, the test.
- Proves done: `uv run pytest tests/repo/test_review_enforcement.py`.

**M0.4a Contract models I.** Branch `feat/m0-4a-contract-models`.
- Failing test first: `packages/k2e-contracts/tests/test_models.py::test_valid_example[Source|Dataset|Calendar]` and `::test_invalid_example[...]` (examples as Python dicts, so no YAML library is needed yet).
- Files: `packages/k2e-contracts/src/k2e_contracts/models.py` (common header, `Source`, `Dataset`, `Calendar`, and a kind registry that M0.4b extends), `packages/k2e-contracts/pyproject.toml` (pydantic, ADR 0006), `uv.lock`, the test. Fields as PLAN M0.4, including `Source.licence.redistribution` (`permitted` or `not_permitted`), already in DESIGN 5.2.
- Proves done: `uv run pytest packages/k2e-contracts`.

**M0.7 Observability baseline.** Branch `feat/m0-7-observability-baseline`. One PR across two small packages.
- Failing test first: `packages/k2e-observability/tests/test_assert_emits_signals.py::test_passes_for_sample_step`, `::test_fails_when_signal_missing[log|span|metric|lineage]`, `::test_ids_correlate`, `::test_disallowed_label_on_k2e_metric_raises`, `::test_instrumentation_metric_is_exempt` (the allowlist applies to `k2e_*` metric names; OpenTelemetry instrumentation attributes are the named exception, ADR 0024, rule 10, R-23).
- Files: `packages/k2e-observability/` (structlog JSON with bound `run_id`, `dataset_id`, `vintage_id`, `trace_id`; OTel traces and metrics to the console, and through OTLP only when an endpoint is configured (PLAN M0.7); label allowlist `dataset_id`, `source`, `stage`, `severity` on `k2e_*` metrics; `testing.assert_emits_signals` using in-memory exporters and a temporary lineage file), `packages/k2e-lineage/` (OpenLineage client, file transport), `uv.lock`. Dependencies under ADRs 0009 and 0024.
- Proves done: `uv run pytest packages/k2e-observability packages/k2e-lineage`.

**M0.8a `k2e fixtures record`.** Branch `feat/m0-8a-fixtures-record`.
- Failing test first: `packages/k2e-cli/tests/test_fixtures_record.py::test_scrub_keeps_only_allowlisted_headers`, `::test_sidecar_records_request_kept_headers_and_trim`, `::test_csv_row_filter_trims`, `::test_user_agent_has_repository_url_and_no_email` (fake fetcher, no network).
- Files: `packages/k2e-cli/src/k2e_cli/fixtures.py` (stdlib `urllib.request`; User-Agent `k2e/<version> (+<repository URL>)`, O20; trim by request parameters, else by a recorded row filter; JSON sidecar), `packages/k2e-cli/src/k2e_cli/main.py` (`k2e fixtures record <source> <url> --name <name>`), the test.
- No column filter: a table with any third-party series is not recorded at all (ruling 5).
- Proves done: `uv run pytest packages/k2e-cli`.

**M0.2b Local hooks.** Branch `build/m0-2b-local-hooks`. Scripts only; the YAML library came with M0.2a.
- Failing test first: `tests/hooks/test_workflow_check.py::test_rejects_missing_top_level_permissions`, `::test_rejects_banned_triggers`, `::test_rejects_event_context_in_run`; `tests/hooks/test_image_check.py::test_rejects_image_without_digest`, `::test_rejects_root_user`; `tests/hooks/test_dependency_adr_check.py::test_rejects_new_dependency_without_adr_link`, `::test_allows_version_bump`; `tests/hooks/test_adr_lint.py::test_rejects_missing_heading`, `::test_rejects_headings_out_of_order`, `::test_rejects_unknown_status`, `::test_current_adrs_pass`; the four hooks join the parametrization of `test_hook_fails_on_seeded_violation`, with `dependency-adr-check` seeded through a scratch repository that has a base ref.
- Files: `ops/scripts/{adr_lint,workflow_check,image_check,dependency_adr_check}.py`, `.pre-commit-config.yaml` (local hooks), `tests/hooks/`.
- Notes: `dependency-adr-check` reads the PR body from an environment variable in CI (never interpolated into `run:`) and, locally, the commit messages since the merge base with `origin/main`; `ci.yml` (M0.3.2) lists `edited` among its `pull_request` types so a corrected description reruns it (R-29). `adr-lint` skips `README.md`, `TEMPLATE.md` and `LOG.md`; the 27 current ADRs already have the five headings in order.
- Proves done: `uv run pytest tests/hooks && make lint`.

**M0.4b Contract models II and JSON Schema.** Branch `feat/m0-4b-contract-models-schema`.
- Failing test first: `test_models.py::test_valid_example[Product|Codelist]`, `::test_invalid_example[...]`; `packages/k2e-contracts/tests/test_schema.py::test_committed_schema_is_current` (regenerated JSON Schema equals `contracts/schema/*.json`, each carrying a `$comment` generated marker).
- Files: `models.py`, `src/k2e_contracts/schema.py`, `contracts/schema/*.schema.json`, the tests.
- Proves done: `uv run pytest packages/k2e-contracts`.

**M0.3.1 Security workflows.** Branch `ci/m0-3-1-security-workflows` (R-30).
- Failing test first: `tests/repo/test_security_workflows.py::test_codeql` (pull requests and pushes to `main`), `::test_dependency_review` (pull requests, and push to `main` with `base-ref` set to the commit before the push and `head-ref` to the pushed commit), `::test_scorecard` (weekly and on push to `main`, results published), `::test_permissions_and_pins` (top-level `permissions: contents: read`, actions pinned by SHA).
- Files: `.github/workflows/{codeql,dependency-review,scorecard}.yml`, the test.
- Notes: the push trigger for dependency review is lead ruling 2. If the action does not accept push events, the agent does not work around it: it stops and reports, and the lead takes AC9 to the owner.
- Proves done: `uv run pytest tests/repo/test_security_workflows.py`; CodeQL and dependency review are green on the PR; after merge, `gh run list --workflow <file> --branch main --limit 1` shows success for all three.

**M0.3.2 CI skeleton.** Branch `ci/m0-3-2-ci-skeleton`. Does not edit the `Makefile`.
- Failing test first: `tests/repo/test_ci_policy.py::test_clean_checkout_job` (`ci.yml` job `clean-checkout` checks out with `fetch-depth: 0`, passes the PR title as `PR_TITLE` through `env`, and runs `make bootstrap` then `make ci`), `::test_pull_request_types` (`opened`, `synchronize`, `reopened`, `edited`; R-29), `::test_coverage_floor` (the `Makefile` `test` target passes `--cov` and `[tool.coverage.report]` sets `fail_under = 85`; R-03), `::test_renovate_policy` (`config:best-practices`, `minimumReleaseAge: "14 days"`, no automerge of majors), `::test_pnpm_policy` (`minimumReleaseAge`, `strictDepBuilds`).
- Files: `.github/workflows/ci.yml` (on pull requests and on push to `main`; top-level `permissions: contents: read`, actions pinned by SHA), `renovate.json`, `pnpm-workspace.yaml`, `pyproject.toml` (`[tool.coverage]` only), the test.
- `ci.yml` jobs: `clean-checkout` and `dependency-scan`. The scan runs grype over the repository if a one-off run shows grype reports a known-vulnerable pin in a scratch `uv.lock`; otherwise `pip-audit` on `uv export` output plus `pnpm audit`. The choice and its evidence go in the PR description.
- Proves done: `uv run pytest tests/repo/test_ci_policy.py`; the PR's `clean-checkout` check is green; a throwaway branch with an untested module, opened as a draft PR, shows `clean-checkout` red (run link in this PR), and the agent then closes that draft PR (R-02).

**M0.3d `make repo-check`.** Branch `ci/m0-3d-repo-check`.
- Failing test first: `tests/repo/test_repo_check.py::test_repo_check_passes_interim_state` (approval rules off is reported as the O19 interim state, not a failure), `::test_repo_check_fails_when_missing[<item>]` for each checklist item, squash-only merge included, and `::test_every_gh_call_uses_get` (each `gh api` call passes `--method GET`; lead ruling 7, R-10).
- Files: `ops/scripts/repo_check.py`, `Makefile` (`repo-check`), `tests/repo/test_repo_check.py`, `tests/repo/gh_api/*.json` (responses recorded with `gh api --method GET` from this repository, trimmed, with no token and no email address).
- Proves done: `uv run pytest tests/repo/test_repo_check.py`; `make repo-check` exits 0 after OT2.

**M0.12 Compose core stack.** Branch `build/m0-12-compose-core`. "Ask before" item: adds Postgres 16, the S3 stand-in that ADR 0034 chooses (S6) and Lakekeeper to the stack (DESIGN 13), while ADR 0004 is still Proposed.
- Failing test first: `tests/integration/test_core_stack_healthy.py::test_core_stack_healthy` (each service reports healthy; databases `k2e` and `lakekeeper` exist, checked with `docker compose exec postgres psql`; no container runs as root, checked with `docker inspect`; both through `subprocess`, so no new dependency, R-25). Marked `integration`, so `make test` skips it.
- Files: `ops/compose/compose.yaml` (images pinned by digest, `user:` set, healthchecks, Lakekeeper migrate step), `ops/compose/postgres-init.sql`, `Makefile` (`up`, `down`), `.env.example` (placeholder credentials only), the test.
- Proves done: `make up && uv run pytest tests/integration/test_core_stack_healthy.py && make down`; `make lint` passes, so `image-check` (M0.2b, already merged) accepts the compose file (R-13).

**M0.5 `k2e contracts lint`.** Branch `feat/m0-5-contracts-lint`. One PR: every rule needs the loader, so a split buys no parallelism.
- Failing test first: `tests/contracts/test_lint.py::test_valid_set_passes` and `::test_invalid_file_fails[<file>]`, one file per rule in `tests/contracts/invalid/`, each named after its expected error code: schema violation; unresolved reference; duplicate alias; calendar id not a source id; calendar entry naming an undeclared dataset of that source; non-IANA timezone; `serving.public: true` without a confirmed source licence; `serving.public: true` with `third_party_content: true`; source `rba` without licence id `RBA-Financial-Data`; `access_terms.automated_access` not `permitted`; access terms without `evidence` or `confirmed_on`; `politeness` above `max_requests_per_hour`; product `{as}.{alias}` not declared by its dataset; product input naming an unknown dataset.
- Not here: the DESIGN 5.6 rules PLAN M0.5 defers to M4.4 and M6.1, product licence propagation included (R-21).
- Files: `packages/k2e-contracts/src/k2e_contracts/{loader,lint}.py`, `packages/k2e-contracts/pyproject.toml` (the YAML library, ADR 0028), `packages/k2e-cli/src/k2e_cli/main.py` (`k2e contracts lint`), `.pre-commit-config.yaml` (`k2e contracts lint` hook), `tests/contracts/test_lint.py`, `tests/contracts/valid/`, `tests/contracts/invalid/`.
- Proves done: `uv run pytest tests/contracts && uv run k2e contracts lint && make lint`.

**M0.6 `k2e contracts build` and `diff`, and the `contracts` job.** Branch `feat/m0-6-contracts-build-diff`. One PR, like M0.5.
- Failing test first: `packages/k2e-contracts/tests/test_diff.py::test_classify[<case>]`, table-driven: key dimension added, removed, reordered or recoded: major; changed type: major (R-22); removed alias or series: major; changed code mapping (`maps_to` or the source mapping), which is how the tool sees a changed code meaning: major (R-22); new series, alias, optional attribute or codelist entry: minor; description, label text, tag, calendar entry: patch; `Source` `archetype`, `licence.id`, `licence.redistribution`, `access_terms.automated_access` or `access_terms.max_requests_per_hour`: major; `Source` documentation fields, `confirmed_on` and `evidence` in `licence` and `access_terms` included: patch; any other `Source` field: minor (lead ruling 1 and the ruling on the open items, DESIGN 5.7). `::test_diff_fails_on_under_bump` runs the command against a temporary local git repository. `packages/k2e-contracts/tests/test_build.py::test_build_writes_manifest`, `::test_build_leaves_committed_schema_unchanged`.
- Files: `packages/k2e-contracts/src/k2e_contracts/{diff,build}.py` (build loads and resolves all contracts, writes `build/manifest.json` and `contracts/schema/`; no other generators), `packages/k2e-cli/src/k2e_cli/main.py` (`k2e contracts build`, `k2e contracts diff --base <ref>`), `Makefile` (`contracts-check`: lint, build, `git diff --exit-code contracts/schema`, diff against `origin/main`; joins `ci`), `.github/workflows/ci.yml` (job `contracts`, checkout with `fetch-depth: 0`, R-04), the tests.
- Proves done: `uv run pytest packages/k2e-contracts && make contracts-check`; the PR's `contracts` check is green. The seeded under-bump runs at the gate (AC3).

**M0.8b Fixture hygiene and precondition.** Branch `test/m0-8b-fixture-hygiene`.
- Failing test first: `tests/contracts/test_fixture_hygiene.py::test_fixture_hygiene` (every committed fixture) and `::test_hygiene_rejects[<case>]` on seeded trees in `tmp_path`: a header outside the allowlist; no `ATTRIBUTION.md`; a file over 1 MB without a sidecar reason; real bytes whose `Source` lacks `licence.confirmed: true` with `licence.redistribution: permitted`; real bytes without confirmed access terms; a synthetic sidecar without a named structure source; a synthetic fixture with recorded response headers (R-07, what hygiene can check); an RBA `ATTRIBUTION.md` without the attribution and no-endorsement notice; an RBA table whose `Source` metadata row names a party other than the RBA for any series (ruling 5, R-08).
- Files: `packages/k2e-cli/src/k2e_cli/hygiene.py` (reuses the M0.5 loader), the test.
- Proves done: `uv run pytest tests/contracts/test_fixture_hygiene.py`.

**M0.9a ABS and RBA Source contracts and real fixtures.** Branch `test/m0-9a-abs-rba-fixtures`.
- Order inside the task: until OT1 exists, the branch holds only the test and contract skeletons, and nothing is requested from ABS or RBA. OT1 is a PR comment (R-28). The agent then writes `contracts/sources/{abs,rba}.yaml` from it, each `evidence` field linking the comment, with `licence.confirmed: true`, `licence.redistribution: permitted` and access terms `permitted`. Only after that commit does it record with `k2e fixtures record` (lead ruling 3).
- RBA: OT1 covers each series in F1 and F2. If a table holds any third-party series, it is not recorded or committed; the agent stops for that table, and the lead takes AC6 to the owner (ruling 5, R-28).
- Failing test first: `tests/contracts/test_golden_real.py::test_real_fixtures_present` (ABS `CPI` 2.0.0 data and structure, `CPI_Q` 1.0.0, `CPI_M` 1.2.0 data and structure, Labour Force, Job Vacancies, WPI; RBA F1 and F2 CSV). No separate contract test: lint and hygiene already enforce the confirmations (R-24).
- Files: `contracts/sources/{abs,rba}.yaml`, `tests/fixtures/golden/{abs,rba}/` (bytes, sidecars, `ATTRIBUTION.md`; RBA with the no-endorsement notice), the test.
- Notes: the format actually served is kept (ABS served SDMX-JSON 2.0 in the December research, not SDMX 2.1).
- Proves done: `uv run k2e contracts lint && uv run pytest tests/contracts`.

**M0.9b Synthetic fixtures for OECD, BIS and the third publisher.** Branch `test/m0-9b-synthetic-sdmx-fixtures`.
- Failing test first: `tests/contracts/test_golden_synthetic.py::test_synthetic_fixtures_present[oecd|bis|<third>]` (data and structure, `synthetic: true`, structure source named in the sidecar).
- Files: `tests/fixtures/golden/{oecd,bis,<third>}/` (authored by us: the dataflow, dimension ids and codes that parsing needs, taken from each publisher's published documentation of the format and from the SDMX standard itself, never from a fetched structure message, with made-up values and made-up labels and descriptions; `ATTRIBUTION.md` names the documented structure and says the values are made up), the test.
- Notes: no request to OECD, BIS or the third publisher (ruling 3): none has a confirmed `Source` contract in M0. Nothing is copied verbatim from a publisher file (ruling 4); the reviewer agent checks this against the cited documentation, because hygiene cannot. M9.4's `make test-private` catches drift from the real format.
- Proves done: `uv run pytest tests/contracts`.

**M0.13, M0.14, M0.15, M0.16 Spikes S1, S2, S3, S4.** Branches `spike/m0-13-s1-write-path`, `spike/m0-14-s2-write-audit-publish`, `spike/m0-15-s3-dbt-write-path`, `spike/m0-16-s4-airflow-footprint`. See "Spikes".

**Gate.** Lead runs `/gate` for M0, then `/retro`. The gate also runs the seeded checks that cannot live inside a task PR (see "Done-criteria"). The gate PR moves the "Current milestone" marker and the README status line (PLAN "How to use this file"), updates DESIGN section 4 and `docs/spikes/README.md` (R-19), and removes `spikes.yml`.

## Owner-only tasks

Owner tasks are OT1 to OT9 (O1 to O7 in the draft that 002-review.md reviewed), so they never collide with owner decisions O1 to O30.

Already done or decided: O27 (git identity; the local email and the root commit use the noreply address), O28 (PLAN changes, applied by this revision), O29 (minimal ruleset on `main`, which the owner applies now; wave 1 does not wait for it) and O30 (squash merge).

| Id | Owner task | Blocks | Agents meanwhile |
|---|---|---|---|
| OT1 | Read the ABS and RBA licence and access-terms pages, and the `Source` row of every series in RBA F1 and F2; state in a PR comment (on any open M0 PR, as early as wave 1) that each licence permits redistribution, that automated access is permitted, any stated request limit, the date read, and that every F1 and F2 series is the RBA's own | M0.9a, and through it M1 | Everything else. No request to ABS or RBA before the contracts record OT1 |
| OT2 | Apply runbook 001 (the full checklist), adding each required check after its job's first green run | AC8 (`make repo-check`) at the gate | Everything; the O29 ruleset and, from M0.3b, the deny rules guard `main` |
| OT3 | Review and squash-merge every PR (O17, O30) | Each wave start | Work ahead locally on stacked branches, first pushed after the dependency merges |
| OT4 | Accept ADR 0028, the result ADRs 0029 to 0033, and the status changes of 0003, 0004, 0008 and 0016, by review comment on the PR that carries each | AC11 at the gate | Nothing waits: S2 to S4 need S1's code, not its acceptance |
| OT5 | Give the M0.3b agent a direct go-ahead, in its session, to write `.claude/settings.json` (ruling 7) | M0.3b, and through it M1 | Everything else in M0, the contracts and fixtures chain included |
| OT6 | Approve any spike timebox extension | That extension only | At the end of the timebox the spike is recorded as fail |
| OT7 | Choose the `CODE_OF_CONDUCT.md` enforcement contact without an email address (O20) | Nothing | M0.3c ships with "contact the maintainer through GitHub" |
| OT8 | Accept ADR 0034, the S3 stand-in, from the S6 tournament record (O37; lead ruling 2 of [005-owner-decisions-wave-1-review.md](../20261204-v1-implementation-plan/005-owner-decisions-wave-1-review.md)) | M0.12, and through it S1 to S4 | Waves 2 and 3, S6 included |
| OT9 | Decide, only if they arise: an S3 spike failure (ruling 6); AC6 if no RBA table without third-party series exists (R-28); AC9 if dependency review cannot run on push (ruling 2) | The gate, in that case only | Everything else |

## Wave schedule

| Wave | Parallel tasks, one agent each | Starts when |
|---|---|---|
| 1 | M0.0, M0.1, M0.3c, M0.10, M0.10b, M0.11, M0.17 (S5), pre-M0.12 | Now. Nothing from the owner |
| 2 | M0.2a (merges first), M0.3b, M0.4a, M0.7, M0.8a, M0.18 (S6) | M0.0 and M0.1 merged; M0.3b also needs OT5; S6 needs nothing merged |
| 3 | M0.2b, M0.4b | M0.2a and M0.4a merged |
| 4 | M0.3.1, M0.3.2, M0.3d, M0.12, M0.5 | M0.2b merged, so M0.2 is complete; M0.3d also needs M0.3c; M0.12 also needs ADR 0034 accepted (OT8), which follows S6; M0.5 needs M0.4b (PLAN) and follows M0.2b on `.pre-commit-config.yaml` |
| 5 | M0.6, M0.8b, M0.13 (S1) | M0.6: M0.3.1, M0.3.2 and M0.5 merged. M0.8b: M0.5 merged. S1: M0.11 and M0.12 merged |
| 6 | M0.9a, M0.9b, M0.14 (S2), M0.15 (S3), M0.16 (S4) | M0.8b merged (M0.9a, M0.9b); M0.9a records only after OT1; M0.9b also needs M0.10b; M0.13 merged (S2 to S4) |
| Gate | `/gate`, `/retro` | All merged; OT2 and OT4 done |

One-editor-per-wave files: `Makefile` (M0.2a; M0.3d and M0.12, the one exception; M0.6), `k2e_cli/main.py` (M0.8a, M0.5, M0.6), `.pre-commit-config.yaml` (M0.2a, M0.2b, M0.5), `ci.yml` (M0.3.2, M0.6), root `pyproject.toml` (M0.1, M0.2a, M0.3.2).

Repository, tooling and contract tasks. Arrows are PLAN dependencies, drawn to the split parts; the dashed arrow is the shared-file order; subgraphs are waves.

```mermaid
flowchart LR
  subgraph W1["Wave 1"]
    T00["M0.0 ADR 0028, YAML library"]
    T01["M0.1 Workspace"]
    T3C["M0.3c Public files and owner checklist"]
  end
  subgraph W2["Wave 2"]
    T02A["M0.2a Make, hooks, YAML library"]
    T03B["M0.3b Review enforcement"]
    T04A["M0.4a Models: Source, Dataset, Calendar"]
    T07["M0.7 Observability baseline"]
    T08A["M0.8a Fixture recorder"]
  end
  subgraph W3["Wave 3"]
    T02B["M0.2b Local hooks"]
    T04B["M0.4b Models: Product, Codelist, JSON Schema"]
  end
  subgraph W4["Wave 4"]
    T031["M0.3.1 Security workflows"]
    T032["M0.3.2 CI skeleton"]
    T3D["M0.3d make repo-check"]
    T05["M0.5 contracts lint"]
  end
  subgraph W5["Wave 5"]
    T06["M0.6 contracts build and diff"]
    T08B["M0.8b Fixture hygiene"]
  end
  OT2["Owner OT2: apply settings checklist"]
  OT5["Owner OT5: go-ahead for .claude/settings.json"]
  T00 --> T02A
  T01 --> T02A
  T01 --> T03B
  OT5 --> T03B
  T01 --> T04A
  T01 --> T07
  T01 --> T08A
  T02A --> T02B
  T04A --> T04B
  T02B --> T031
  T02B --> T032
  T02B --> T3D
  T3C --> T3D
  T00 --> T05
  T04B --> T05
  T02B -.->|".pre-commit-config.yaml"| T05
  T031 --> T06
  T032 --> T06
  T05 --> T06
  T05 --> T08B
  T08A --> T08B
  T3C --> OT2
```

Research, fixtures and spikes, with the Proposed ADR each spike decides (dashed).

```mermaid
flowchart LR
  subgraph W1["Wave 1"]
    T10["M0.10 Archive research"]
    T10B["M0.10b Third SDMX publisher research"]
    T11["M0.11 Sizing research"]
    PRE["pre-M0.12 S3 stand-in image research"]
    S5["M0.17 S5 property-testing compiled SQL"]
  end
  subgraph W2["Wave 2"]
    S6["M0.18 S6 S3 stand-in tournament"]
  end
  T02B["M0.2b Local hooks, wave 3"]
  T08B["M0.8b Fixture hygiene, wave 5"]
  subgraph W4["Wave 4"]
    T12["M0.12 Compose core stack"]
  end
  subgraph W5["Wave 5"]
    S1["M0.13 S1 write path"]
  end
  subgraph W6["Wave 6"]
    S2["M0.14 S2 write-audit-publish"]
    S3["M0.15 S3 dbt write path"]
    S4["M0.16 S4 Airflow footprint"]
    T09A["M0.9a ABS and RBA contracts and real fixtures"]
    T09B["M0.9b Synthetic OECD, BIS and third publisher"]
  end
  OT1["Owner OT1: confirm ABS and RBA terms"]
  OT8["Owner OT8: accept ADR 0034"]
  A34["ADR 0034 S3 stand-in"]
  A3["ADR 0003 Airflow"]
  A4["ADR 0004 Iceberg, Lakekeeper, DuckDB"]
  A8["ADR 0008 Quality and WAP"]
  A16["ADR 0016 dbt owns silver and gold"]
  T02B --> T12
  PRE --> S6
  S6 -.->|"decides"| A34
  A34 --> OT8
  OT8 --> T12
  T11 --> S1
  T12 --> S1
  S1 --> S2
  S1 --> S3
  S1 --> S4
  T08B --> T09A
  OT1 --> T09A
  T08B --> T09B
  T10B --> T09B
  S1 -.->|"decides"| A4
  S2 -.->|"decides"| A4
  S2 -.->|"decides"| A8
  S3 -.->|"decides"| A16
  S5 -.->|"decides"| A16
  S4 -.->|"decides"| A3
```

## Spikes

Each spike runs with `/spike`: the charter `docs/spikes/YYYYMMDD-sN-slug/001-charter.md` holds the exit criteria below and is reviewed by an independent Opus agent before any code; results go in `002-results.md`; code lives only in `spikes/YYYYMMDD-sN-slug/` (YYYYMMDD is the day the spike starts), with dependencies pinned in PEP 723 script metadata or a spike-local environment, never in the workspace lock. Timebox 2 days each; at the end, unmet criteria are `fail` and the fallback is recorded. S1 to S4 run against the M0.12 stack (`make up`) and need Docker on the agent's machine; S6 runs on its own throwaway stack, before M0.12 exists. If S1 adopts a fallback, the S2 to S4 charters go back for review before any code (R-18).

**S1, write path (M0.13).** Code `spikes/YYYYMMDD-s1-write-path/`. Decides ADR 0004 with S2; result ADR 0030.
- Question: can PyIceberg create a partitioned, sorted Iceberg v2 table in Lakekeeper on the S3 stand-in that ADR 0034 chose, append with `k2e.*` snapshot summary properties, and can DuckDB read exactly those rows back through the REST catalog by snapshot id and by timestamp?
- E1. `uv run spikes/YYYYMMDD-s1-write-path/run.py` creates the table with the partition spec and sort order chosen from the M0.11 record and asserts both on the loaded table.
- E2. Two appends, each with summary properties `k2e.publish_id` and `k2e.run_id`; the script asserts each snapshot's summary returns them unchanged.
- E3. DuckDB (pinned, iceberg extension installed explicitly, auto-install and auto-load off) attaches the Lakekeeper REST catalog; reads at snapshot 1 and snapshot 2 by id equal the first input and both inputs, compared as sorted Arrow tables including a `decimal(38,12)` value column and a date period column.
- E4. A read by a timestamp between the two commits equals the first input.
- Expected: the script prints the versions used and exits 0 only if E1 to E4 pass.
- Fallback (PLAN risks): read an Arrow scan from PyIceberg into DuckDB, or the PyIceberg SQL catalog; ADR 0030 amends 0004.

**S2, write-audit-publish (M0.14).** Code `spikes/YYYYMMDD-s2-write-audit-publish/`. Decides ADRs 0004 and 0008; result ADR 0031.
- Question: does the branch, audit-by-snapshot-id, fast-forward flow work through Lakekeeper, and what happens when `main` moves first?
- E1. `uv run spikes/YYYYMMDD-s2-write-audit-publish/run.py` creates branch `audit`, appends to it, and asserts `main`'s current snapshot id is unchanged.
- E2. DuckDB reads the audit snapshot by id and sees `main`'s rows plus exactly the appended rows.
- E3. Fast-forwarding `main` to `audit` makes `main`'s snapshot id equal the audit snapshot id.
- E4. With a fresh `audit` append followed by a direct append to `main`, the fast-forward fails; the script records the exception type, asserts `main` still points at the direct append, then recreates the branch from the new `main`, re-appends and fast-forwards successfully.
- E5. Lakekeeper's load-table response lists the `audit` ref with the expected snapshot id; removing the never-published branch succeeds and the ref disappears.
- Recorded, not pass or fail: whether DuckDB can read a branch by name.
- Expected: exit 0 if E1 to E5 pass. Fallback: ledger-gated visibility without branches (ADR 0008, brief AM1), recorded in ADR 0031.

**S3, dbt write path (M0.15).** Code `spikes/YYYYMMDD-s3-dbt-write-path/`. Decides ADR 0016 with S5; result ADR 0032.
- Question: can dbt-duckdb 1.11 read Iceberg and stage rows to Parquet for a PyIceberg commit, and how do dbt v2 catalogs compare?
- E1. `spikes/YYYYMMDD-s3-dbt-write-path/run.sh` runs `dbt build` on a spike-local project whose model reads the S1 table through DuckDB's iceberg attach and writes staged rows to Parquet with the `external` materialisation; exit 0.
- E2. A prototype publish script appends the staged Parquet with PyIceberg; a DuckDB read of the new snapshot equals the staged rows.
- E3. As evidence only, the same flow is attempted with dbt v2 catalogs (`catalogs.yml` on Lakekeeper), confined to the spike sandbox and its throwaway tables; the outcome, versions, engine, licence and what it needed are recorded either way.
- Expected: `run.sh` exits 0 when E1 and E2 pass and E3's outcome is recorded.
- If E1 or E2 fails: the spike record says so, ADR 0032 stays Proposed, and the owner decides (lead ruling 6). dbt writing Iceberg through dbt v2 catalogs would be a second writer and break rule 13, so it is not a fallback agents may adopt, whatever E3 shows (R-09).

**S4, Airflow footprint (M0.16).** Code `spikes/YYYYMMDD-s4-airflow-footprint/`. Decides ADR 0003; result ADR 0033.
- Question: do the core stack and Airflow 3.4 (api-server, scheduler, dag-processor, LocalExecutor, no triggerer) stay under 4 GB peak while a DAG runs the S1 append and read?
- E1. `docker compose -f ops/compose/compose.yaml -f spikes/YYYYMMDD-s4-airflow-footprint/compose.airflow.yaml up -d --wait` brings every service up healthy; images pinned by digest, Airflow from a prebuilt spike image with no package installs at start-up (R-18). The override lives in the spike directory and does not change the stack.
- E2. DAG `s4_append_read`, one task that runs the S1 script, is triggered and ends in state `success`.
- E3. `spikes/YYYYMMDD-s4-airflow-footprint/measure.sh` samples `docker stats --no-stream` every second from before the trigger until the run ends, prints the peak of the summed container memory, and exits 0 if it is under 4096 MiB.
- Recorded with the result: host memory, cgroup version and Docker version (R-18).
- Expected: E1 to E3 pass. Fallback: over 4 GB returns 0003 to review before M5 with the options it lists. M5 re-measures with the api and web services that do not exist yet.

**S5, property-testing compiled dbt SQL (M0.17).** Code `spikes/YYYYMMDD-s5-dbt-sql-property-tests/`. Decides ADR 0016 with S3; result ADR 0029.
- Question: can hypothesis test a compiled dbt temporal macro on in-memory DuckDB against a naive Python replay fast enough for every PR?
- E1. `uv run spikes/YYYYMMDD-s5-dbt-sql-property-tests/run.py` compiles a prototype `as_of(T, S)` macro once per session with dbt-duckdb 1.11, generates append-only row histories with publish-ledger rows, and checks the compiled SQL against the replay for at least 200 examples with no failure. The generator draws T and S from the recorded vintage and system boundaries as well as at random (R-17).
- E2. `run.py --mutant` swaps a `<=` for `<` on system time in the macro and must fail, proving the oracle catches a real fault. If the mutant survives, the generator is fixed inside the timebox.
- E3. On a GitHub-hosted standard runner (`spikes.yml`), E1's whole session, dbt compile included, finishes in under 60 seconds; the job log shows the time.
- Expected: E1 to E3 pass. ADR 0029 records the time per example and projects the full temporal suite (invariants 1 to 5 and 8, DESIGN 12.3) before it fixes the example counts for the PR and nightly profiles (R-17). Fallback: compile once per session, fewer examples on PRs, the full count nightly.

**S6, S3 stand-in tournament (M0.18).** Code `spikes/YYYYMMDD-s6-s3-stand-in/`. Decides the local S3 stand-in; result ADR 0034, accepted by the owner (OT8) before M0.12 builds the compose stack (O37, lead ruling 2 of [005-owner-decisions-wave-1-review.md](../20261204-v1-implementation-plan/005-owner-decisions-wave-1-review.md)).
- Question: which S3-compatible store, run locally, serves everything the plan needs from one: Lakekeeper with vended credentials, PyIceberg appends and branch operations, DuckDB reads, and the landing store's conditional writes, versioning and Object Lock (M1.4, M1.9)? And how does using real S3 only, with no local stand-in, compare?
- Candidates: those the pre-M0.12 record rates able to meet M1.4 (SeaweedFS and RustFS at least). The charter names each candidate it drops and why (for example no versioning or Object Lock, test-only, archived).
- E1. A spike-local compose file (candidate, Postgres, Lakekeeper; images pinned by digest) comes up healthy, and `uv run spikes/YYYYMMDD-s6-s3-stand-in/run.py --store <candidate>` creates a Lakekeeper warehouse on the candidate with vended credentials, creates an Iceberg table with PyIceberg, appends, and reads the same rows back with DuckDB through Lakekeeper.
- E2. The same script creates branch `audit`, appends to it, leaves `main` unchanged, and fast-forwards `main` to it (the operations S2 needs).
- E3. Directly against the store: a conditional put with `If-None-Match: *` fails on an existing key; with bucket versioning on, an overwrite keeps the earlier version readable by version id; an Object Lock retention blocks deletion of a locked version.
- E4. For the candidate and Lakekeeper images: digest, non-root user (`docker inspect`), health endpoint, arm64 image available, and peak memory during the run, recorded.
- E5. The real-S3-only option, assessed on paper with sources and no AWS resources: cost, offline development, continuous integration on fork pull requests (which get no secrets) and credentials.
- Expected: `run.py` prints a pass or fail table per candidate for E1 to E4 and exits 0 if at least one candidate passes all four; the E5 assessment is in the results record. ADR 0034 recommends one option from both. Fallback: if no candidate passes, ADR 0034 sets real S3 only against relaxing a named requirement, and the owner decides (OT8).

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| A request to a publisher, or real bytes recorded or pushed, before its terms are confirmed | Breach of access terms; unlicensed content published for good (ADR 0027) | Working rule from rulings 3 to 5; M0.9a records only after its contracts record OT1; `test_fixture_hygiene` precondition; no stacking for M0.9a |
| The root commit is already public without a licence | Code is all rights reserved until `LICENSE` lands | M0.3c is wave 1 and should merge first |
| A seeded secret in the gitleaks test trips push protection or a scanner | Blocked push or a false leak report | Seed assembled at run time from fragments, written to a temporary path, never committed |
| Owner review throughput bounds every wave | Milestone stalls on merges | Small PRs; reviewer agent first; local stacking; OT1 and OT5 asked for early |
| OT5 not given | M0.3b waits, and M1 with it | Ask at the start of wave 2; the contracts and fixtures chain does not wait, because M0.5 and M0.6 are `[P]` |
| `make lint` with prettier rewrites the Markdown docs | Large unrelated diffs in PLAN and DESIGN | Markdown excluded from prettier (M0.2a) |
| Required checks added before their jobs exist | No PR can merge | Runbook 001: add each check after its first green run |
| CodeQL default setup enabled alongside `codeql.yml` | Advanced workflow results rejected | Runbook 001: default setup off |
| Dependency review does not accept push events | AC9 cannot pass as written | M0.3.1 stops and reports (ruling 2); owner decides AC9 (OT9) |
| MinIO no longer publishes maintained community images | No pinnable, patched image for M0.12 or M1's tests | pre-M0.12 research in wave 1 confirmed it; S6 tournament in wave 2; ADR 0034 accepted (OT8) before M0.12 |
| Non-root Postgres and S3 stand-in need volume permissions | `image-check` or startup fails | Set `user:` and volume ownership in compose; the integration test checks non-root |
| Spike prerequisites (Docker on the agent's machine, network for images and packages) missing | S1 to S4 and M0.12 cannot run | Lead confirms before wave 4; spikes run where Docker is available |
| S1 or S2 fails | ADR 0004 or 0008 amended | Fallbacks in PLAN risks, recorded in the result ADRs; an S1 fallback sends S2 to S4 charters back for review |
| S3 fails | ADR 0016 cannot be accepted | Spike record says so; the owner decides (ruling 6); dbt v2 catalogs are not an agent fallback |
| A spike overruns its 2-day timebox | Wave 6 and the gate slip | Stop and record fail; extension only with OT6 |
| RBA F1 or F2 holds a third-party series | No real RBA fixture; AC6 fails as written | Table not committed (ruling 5); owner decides AC6 (OT9) |
| Hand-made synthetic fixtures drift from the real formats | M2 parse tests pass on wrong shapes | Built from published documentation; `make test-private` from M2.3 and M9.4 catches drift |
| `dependency-adr-check` cannot see the PR description locally, or a corrected description does not rerun it | Local and CI results differ; a stale red check | Local fallback to branch commit messages (M0.2b); `edited` in the `pull_request` types (M0.3.2) |
| Agents act with the owner's admin token | A `gh api` write changes settings or merges | Deny rules (M0.3b); `repo_check.py` uses `--method GET` only (ruling 7); O29 ruleset |

## ADRs and spikes needed

- ADR 0028, YAML library (M0.0). Before M0.2a, which adds the library.
- ADR 0029 (S5), 0030 (S1), 0031 (S2), 0032 (S3), 0033 (S4): result ADRs, Proposed until OT4.
- Status changes on acceptance: 0003 (with 0033), 0004 (with 0030 and 0031), 0008 (with 0031), 0016 (with 0029 and 0032): Accepted, or Amended by the result ADR when a fallback is adopted.
- ADR 0034 (S6 result): the local S3 stand-in, accepted by the owner (OT8) before M0.12.
- No other dependency needs an ADR: pydantic (0006), structlog, OpenTelemetry and OpenLineage (0009, 0024), pytest, pytest-cov, ruff, mypy and pre-commit (0002); the CLI uses `argparse`, the recorder `urllib`, and `commit-msg-lint` the `re` module, all stdlib.

**"Ask before" items (CLAUDE.md) and owner-only acts in M0**

- Adding infrastructure components to the compose stack: M0.12 adds Postgres, an S3 stand-in and Lakekeeper (DESIGN 13; ADR 0004 still Proposed). The PR says so and waits for the owner. S4's Airflow is a spike-local override and does not change the stack; the PR says so too.
- Changing the tri-temporal schema or an invariant: nothing planned. If a spike result would change publish visibility or the storage model beyond the fallbacks already written in ADRs 0004 and 0008, the result ADR stays Proposed and the owner is asked. Adopting dbt v2 catalogs would amend rule 13, ADR 0004 and ADR 0016, so it is the owner's decision (ruling 6).
- Major contract or API change: none. The first contracts are `1.0.0`; no API exists.
- AWS resources or cost: none in M0. Agents create no AWS resources; M0.3b denies `terraform apply` and AWS write commands.
- Owner only: merges, repository settings, rulesets and visibility (OT2, OT3, O29), ADR acceptance (OT4, OT8), the `.claude/settings.json` go-ahead (OT5), spike extensions (OT6), publisher terms (OT1).

## Unverified facts to confirm during M0

| Fact | Matters for | Confirmed in |
|---|---|---|
| `uv sync --locked` and `uv lock --check` behave as assumed in the pinned uv | `make bootstrap`, `make ci` | M0.1, M0.2a |
| pnpm `install --frozen-lockfile`, `minimumReleaseAge` and `strictDepBuilds`: names, defaults and file (`pnpm-workspace.yaml` or `.npmrc`) in the pinned pnpm | Dependency policy | M0.1, M0.3.2 |
| What `config:best-practices` contains in Renovate today | Renovate policy | M0.3.2 |
| grype reads `uv.lock` and `pnpm-lock.yaml` | Dependency scan choice | M0.3.2 |
| The dependency review action accepts push events with `base-ref` and `head-ref` | AC9 as written (ruling 2) | M0.3.1 |
| Scorecard's `publish_results` permission and workflow restrictions | `scorecard.yml` | M0.3.1 |
| Which `gh api` endpoints expose each checklist item (rulesets, merge methods, private vulnerability reporting, push protection, code scanning setup, the SHA-pinned actions policy) and which need admin scope | `make repo-check` | M0.3d |
| GitHub's squash-merge default commit message can be set to the PR title | O30, PR-title lint | M0.3c, OT2 |
| Claude Code deny-rule syntax can match `gh api` write flags in any position; if not, deny `gh api` outright and read through `make repo-check` and `gh run list` | Deny rules (ruling 7) | M0.3b |
| The gitleaks pre-commit hook scans staged changes, not named files | Seeded hook tests | M0.2a |
| GitHub detects the committed `LICENSE` as Apache-2.0 | AC10 | M0.3c |
| A Contributor Covenant contact can be met without an email address | O20 | M0.3c, OT7 |
| Local merges honour `merge=union` for LOG files; GitHub's merge ignores merge drivers | Shared-file rule | M0.1 |
| PyYAML YAML 1.1 coercions (`NO`, dates) and ruamel.yaml's behaviour | ADR 0028 | M0.0 |
| MinIO community image distribution and maintenance; Lakekeeper image runs non-root and exposes a health endpoint | M0.12 | pre-M0.12 (MinIO); S6 (Lakekeeper and the candidates' images) |
| DuckDB's iceberg extension reads through Lakekeeper by snapshot id and timestamp; branch reads; `decimal(38,12)` round-trip | ADR 0004 | S1, S2 |
| Lakekeeper ref operations through its REST API | ADR 0004, 0008 | S2 |
| What "dbt v2 catalogs" requires (engine, licence, install path) | ADR 0016 | S3 |
| Airflow 3.4 memory with the chosen components | ADR 0003 | S4 |
| GitHub-hosted standard runner size for public repositories, and that its minutes are free | S5 timing, M1 capture | S5 |
| ABS licence covers the API itself; RBA Financial Data terms permit redistribution in a public repository; every F1 and F2 series is the RBA's own | Real fixtures | OT1 |
| Published documentation gives enough structure (dataflow, dimension ids, codes) for faithful OECD, BIS and third-publisher synthetic fixtures | M0.9b, M0.11 | M0.10b, M0.9b |
| GitHub renders every Mermaid block in this plan (rendered locally with the Mermaid CLI for this revision) | O25 | First PR view of this file |

## Done-criteria

| Criterion | Tasks | Command or test |
|---|---|---|
| AC1 `clean-checkout` passes | M0.1, M0.2a, M0.3.2 | `gh run list --workflow ci.yml --branch main --limit 1` shows success, with job `clean-checkout` green; locally `make bootstrap && make ci` in a fresh clone |
| AC2 invalid contracts fail lint, licence gate included | M0.4a, M0.4b, M0.5 | `uv run pytest tests/contracts` |
| AC3 diff classification; `contracts` job fails on an under-bump | M0.6, Gate | `uv run pytest packages/k2e-contracts/tests/test_diff.py`; at the gate, after M0.9a, the lead pushes throwaway branch `gate/m0-seeded-under-bump` that edits `contracts/sources/abs.yaml` without a version bump, opens a draft PR, `gh pr checks` shows `contracts` failing, then closes the draft PR |
| AC4 `assert_emits_signals` | M0.7 | `uv run pytest packages/k2e-observability` |
| AC5 core stack healthy | M0.12 | `make up && uv run pytest tests/integration/test_core_stack_healthy.py` |
| AC6 fixture hygiene; real ABS and RBA; synthetic OECD, BIS, third | M0.8a, M0.8b, M0.9a, M0.9b, M0.10b, OT1 | `uv run pytest tests/contracts/test_fixture_hygiene.py tests/contracts/test_golden_real.py tests/contracts/test_golden_synthetic.py` |
| AC7 seeded hook violations fail `make lint`; deny and rule-table tests | M0.2a, M0.2b, M0.3b | `uv run pytest tests/hooks tests/repo/test_review_enforcement.py`; at the gate, `make lint` run with a seeded workflow, compose file and dependency addition staged with `git add` (never committed; `--all-files` sees only tracked files) exits non-zero, and exits 0 once they are unstaged and removed |
| AC8 community files, repo-check | M0.3c, M0.3d, OT2 | `uv run pytest tests/repo/test_community_files.py tests/repo/test_repo_check.py`; `make repo-check` exits 0, run with the owner's `gh` login |
| AC9 CodeQL, dependency review, Scorecard succeed on `main`; badge | M0.3.1, M0.3c, OT2 | `gh run list --workflow <file> --branch main --limit 1` for `codeql.yml`, `dependency-review.yml` and `scorecard.yml`, as AC9 is written (ruling 2); badge asserted by `test_community_files` |
| AC10 Apache-2.0 `LICENSE` | M0.3c | `test_community_files`; `gh api --method GET 'repos/{owner}/{repo}/license' --jq .license.spdx_id` prints `Apache-2.0` |
| AC11 spikes and ADRs | M0.13 to M0.17, OT4 | Each spike's exit command exits 0, or its result ADR records the fallback; `ls docs/spikes/` shows five spike runs; `grep -H '^- Status:' docs/adr/000[348]-*.md docs/adr/0016-*.md docs/adr/00{29,30,31,32,33}-*.md` shows Accepted or Amended by |
| AC12 research records | M0.10, M0.10b, M0.11 | `ls -d docs/research/*-archive-availability docs/research/*-sizing docs/research/*-third-sdmx-publisher` on `main`, each with a row in `docs/research/LOG.md` |
| Demo | all | `make bootstrap && make up && make ci`, then `make repo-check` |

## Proposed changes to PLAN.md

The 23 changes this plan first proposed are resolved: 21 applied by owner decision O28, change 13 applied per lead ruling 1, and change 11 dropped and replaced per lead ruling 2. The three this revision added (M0.5 and M0.6 `[P]`, the S3 fallback wording, `confirmed_on` and `evidence` as documentation fields) were ruled by the lead and applied. Record: [003-revisions.md](003-revisions.md).

For the wave 2 pull request (O37, lead ruling 2 of [005-owner-decisions-wave-1-review.md](../20261204-v1-implementation-plan/005-owner-decisions-wave-1-review.md)). The first three were applied to PLAN.md after the wave 2 review (R-023), with ADR 0034's reserved number added to PLAN sections 2 and 4; the fourth waits for ADR 0034's acceptance:

- New task **M0.18 [P] Spike S6, S3 stand-in tournament.** Needs: nothing; its own throwaway stack. Timebox 2 days. Exit as in "Spikes" above. Result ADR 0034, which the owner accepts before M0.12.
- **M0.12** needs M0.2 and ADR 0034 Accepted; "MinIO" in M0.12 and in M0.13 (S1) becomes "the S3 stand-in of ADR 0034".
- The spikes paragraph covers M0.13 to M0.18, and the spikes diagram adds S6 deciding ADR 0034 ahead of M0.12.
- Other "MinIO" wording (PLAN M1.9, M4.9; DESIGN sections 8 and 13) changes when ADR 0034 is accepted.

## Note, 2026-12-04: where the code now differs from the task text

The code differs from the task details above in these places, most of them changed by the fixes for the wave 2 review ([002-fixes.md](../../reviews/20261204-m0-wave-2/002-fixes.md)). The task text stays as written; the code and DESIGN are current.

- M0.2a. `make bootstrap` installs both hook types through `default_install_hook_types` in `.pre-commit-config.yaml` (R-001). `make ci` hands `PR_TITLE` to the linter as an environment variable, never pasted into the shell line (R-002). The hook tests skip on a cold hook cache, and a seeded failure counts only when the output names the seeded rule (R-011). `commit-msg-lint` has its own seeded tests rather than a case of `test_hook_fails_on_seeded_violation`. mypy also skips `docs/research/`, whose calculation scripts are kept as the record that cites them; the config comment says so (R-011). A message file or commit range also accepts git's `Revert "..."` and `fixup!` subjects; a pull request title does not (R-012).
- M0.3b. CODEOWNERS names four more paths, `/.claude/`, `/Makefile`, `/.pre-commit-config.yaml` and `/ops/scripts/`, checked by `test_codeowners_names_the_enforcement_files`; the expected owner is pinned in the test (R-014). The deny rules number 81, and `aws *` denies every AWS command (007 W2-3).
- M0.4a. Blank text is refused, and formats and bounds are tightened (R-004, R-015); [008-contract-model-readings-update.md](008-contract-model-readings-update.md) lists the readings that changed.
- M0.7. `packages/k2e-lineage` uses neither the OpenLineage client nor its file transport: `emit` appends each event's own JSON line (R-005). `assert_emits_signals` exempts metrics by instrumentation meter scope and fails on any other step metric not named `k2e_*` (R-027).
- M0.8a. The recorder refuses URLs with credentials, follows only same-host `https` redirects, records only status 200, trims by copying whole records, and creates both files exclusively inside the golden root (R-006 to R-008, R-016). DESIGN 12.5 now states its behaviour and sidecar fields. It reads 1 MB as 1,000,000 bytes, for the owner to confirm. The `rba_table` row-range trim is due in M0.8b (R-016).
