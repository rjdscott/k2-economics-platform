# Review: M0 wave 1 (pull request 2, `feat/m0-wave-1`)

- Date: 2026-12-04
- Practice: peer-review
- Status: reject
- Author: independent reviewer agent (Opus), briefed by the lead with the diff, the plan and the rules, not the author's summary; no sub-agents. Every check below was run by this reviewer.
- Links: [pull request 2](https://github.com/rjdscott/k2-economics-platform/pull/2); [M0 plan](../../plans/20261204-m0-foundations-and-spikes/001-plan.md) tasks M0.0, M0.1, M0.3c, M0.10, M0.10b, M0.11, M0.17, pre-M0.12; owner decisions [O15 to O26](../../plans/20261204-v1-implementation-plan/002-owner-decisions-kickoff.md), [O27 to O30](../../plans/20261204-v1-implementation-plan/003-owner-decisions-m0-plan.md), [O31 to O34](../../plans/20261204-v1-implementation-plan/004-owner-decisions-wave-1.md); ADRs [0028](../../adr/0028-yaml-library.md), [0029](../../adr/0029-property-tests-compiled-temporal-sql.md); spike [S5](../../spikes/20261204-s5-dbt-sql-property-tests/)

## Scope

- Change: pull request 2, branch `feat/m0-wave-1`, 55 files, 4,858 insertions.
- Base SHA: `0d64cccdfbbd2481d1eea052553bbe6f45ee08ba` (`origin/main`, also the merge base) / Head SHA: `8bf72707db1b67eb70e1cf52e41d734f60ceb4fa` (the pull request head on GitHub).
- Intent: wave 1 of the M0 plan under O34 (one pull request per wave): M0.0 ADR 0028, M0.1 workspace, M0.3c public repository files and settings runbook, M0.10 archive research, M0.10b third SDMX publisher research, M0.11 sizing, M0.17 spike S5 and ADR 0029, pre-M0.12 S3 stand-in research, plus the OT1 terms research and the wave findings file.
- Not in scope: local commit `6c30a27` ("verify wave 1 claims against sources"), which appeared on the branch during this review and is not pushed, and the uncommitted research edits another agent made in the working tree at the same time. Everything below was read from `8bf7270` with `git show`. A scan of `6c30a27` shows it does not resolve R-001, R-003, R-004, R-005 or R-006.

## Tests-first evidence

Each tree was extracted with `git archive` into a scratch directory outside the repository; no worktree was created.

| Test | Base result | Head result | Command |
|---|---|---|---|
| `packages/k2e-cli/tests/test_version.py::test_k2e_version_runs` | fails on base plus the test file (`FileNotFoundError`, no `k2e` entry point), and fails at its own commit `dfd26d7` | passes at `8bf7270` | `uv run --no-project --python 3.12 --with 'pytest>=8,<9' pytest -q packages/k2e-cli/tests/test_version.py` (base, `dfd26d7`); `uv sync --locked && uv run pytest -q ...` (head) |
| `tests/repo/test_community_files.py::test_community_files` | fails on base plus the test file (`AssertionError`, files missing), and fails at its own commit `ec4e481` | passes at `8bf7270` | `uv run --no-project --python 3.12 --with 'pytest>=8,<9' pytest -q tests/repo/test_community_files.py` |

Commit order: `dfd26d7` (failing `test_version`, 14:01:26) before `b873b90` (workspace, 14:02:15); `ec4e481` (failing `test_community_files`, 14:01:34) before `313ed78` (community files, 14:02:54). The S5 charter `4ff13a8` (14:09:33) precedes the harness `cc0d383` (14:39:44), and the charter is unchanged since. Git shows commit order only; work done before a commit is not visible.

## Checks run

**M0.1 workspace.** On the head checkout: `uv sync --locked` exit 0 (uv 0.9.25, 25 packages audited); `uv run pytest -q packages tests` 2 passed; `uv run ruff check` all passed; `uv run ruff format --check` 5 files formatted; `uv run mypy --strict packages/k2e-cli/src packages/k2e-cli/tests packages/k2e-contracts/src` no issues in 4 files; `pnpm install --frozen-lockfile` (pnpm 9.15.0) lockfile up to date; fresh extracted tree: `uv sync --locked`, both tests pass, `uv run k2e --version` prints `0.1.0`. A bare `uv run pytest -q` collects 1 test, not 2 (R-008). `LICENSE` is byte-identical to the canonical Apache-2.0 text shipped by the operating system (SHA-256 `cfc7749b...3d30`, the value the test pins). `cffconvert --validate` accepts `CITATION.cff`; the three issue forms, `spikes.yml` and `pnpm-workspace.yaml` parse. A regular-expression secret scan of the diff found nothing (gitleaks is not installed here).

**Ruff exclusion.** With the project's ruff 0.17.6 defaults and line length, the two excluded Python files give: `size.py` 3 B023 (false positives: each lambda is called inside its own loop iteration) and 1 PLC0206; `run.py` 4 minor findings and one file not formatted. No hidden defect, but see R-010.

**Runbook 001, Part A, run exactly as written against the live repository.**

| Step | Result | Output | Field names |
|---|---|---|---|
| A1 merge settings | works, matches expected | `{"delete_branch":true,"merge":false,"rebase":false,"squash":true}` | correct |
| A2 ruleset list | works, matches expected | `{"enforcement":"active","name":"main-minimal","target":"branch"}` | correct |
| A2 rule types | works, matches expected | `["deletion","non_fast_forward","pull_request"]` | correct; does not check the "squash only" it describes (R-012) |

Part B read-only commands, run as written to test field names (all `--method GET`):

| Step | Result | Output | Field names |
|---|---|---|---|
| B1 visibility | works | `public`: already public, contrary to the step's sequencing (R-012) | correct |
| B2 squash title | works | `COMMIT_OR_PR_TITLE` (owner step not yet applied; expected `PR_TITLE` is a valid value) | correct |
| B3 private vulnerability reporting | works | `false` (R-007) | correct |
| B4 secret scanning | works, matches expected | `{"push":"enabled","scan":"enabled"}` | correct |
| B5 CodeQL default setup | works, matches expected | `not-configured` | correct |
| B6 dependency graph SBOM | fails | HTTP 404 `Not Found`; cause not established | cannot confirm `.sbom.name` |
| B7 Actions permissions | works | `{"allowed_actions":"all","sha_pinning_required":false}` (not yet applied) | correct |
| B8 ruleset detail | works | `{"pr":{"approvals":0,"code_owner":false,"last_push":false,"methods":["squash"]},"types":["deletion","non_fast_forward","pull_request"]}` | all correct |
| B9 Renovate installation | fails as the runbook anticipates | HTTP 403, needs a GitHub App token; fallback given | n/a |
| B10 check names, required checks | both work | `[]` and empty (no checks yet) | correct |
| B11 licence | fails, expected before merge | HTTP 404 (no `LICENSE` on `main` yet) | correct |

Nothing that writes was run.

**Spike S5, local** (Intel i7-14700K, 28 CPUs, versions as pinned). `uv run --locked --script spikes/20261204-s5-dbt-sql-property-tests/run.py`: exit 0, 200 examples, 0 failures, compile 2.18 s, `session_seconds=4.959`, `E1 pass`, `E4 pass: projected suite 24.8 s`. `--mutant`: exit 0, `E2 pass: mutant sys-visible killed` after 0 passing examples. `--mutant all`: exit 0, all five killed after 0, 4, 16, 44 and 5 passing examples. The working tree was unchanged afterwards. These match the ranges in `002-results.md`.

**Oracle independence.** `oracle_as_of` replays ledger publishes in `published_at` order into a dictionary snapshot, deletes on `retracted`, then derives `vintage_to` per key in Python; the macro uses an inner join and two `lead()` windows. They share no code or query structure. They share an author, which the three hand-computed cases (with literal expected sets) and the five mutants guard against. Both follow DESIGN 6.4 definitions 1 to 5 as written.

**Spike S5, hosted (E3).** `gh pr checks 2`: `s5 pass 19s`. Run `47261500233` (event `pull_request`, head `8bf7270`, merge commit `b476fb3`), conclusion success:

- Runner: `nproc=4`, AMD EPYC 9V74, 15,983 MB memory; install step `real 0m0.818s`.
- E1: `dbt compile: in-process dbtRunner, 1 call, 3.45 s`; 200 examples, 0 failures, 53.9 examples per second, 18.55 ms per example; `session_seconds=7.584`; shell `real 0m7.937s`; every `e1_checks` value true; `E1 pass`.
- E4: `E4 pass: projected suite 36.9 s at 100 examples per property`; `max_pr_examples_per_property` 177.
- E2: `E2 pass: mutant sys-visible killed`, first mismatch after 0 passing examples, 2.4 s including shrinking.

E3 passes by the charter's criterion. The records do not say so yet (R-004).

**Workflow `spikes.yml`.** Top-level `permissions: contents: read`; no job raises it; `persist-credentials: false`; no secrets; no `pull_request_target` or `workflow_run`; the dispatch input reaches `run:` only through `env` and is checked against `spikes/20*-s5-*` (a `..` segment would pass the pattern, but only users with write access can dispatch); dependencies install from `run.py.lock` with hashes; `timeout-minutes: 15`. Pins resolved through the GitHub API: tag `v7.0.1` of `actions/checkout` is commit `3d3c42e5...90b1` and tag `v10.3.3` of `astral-sh/setup-uv` is commit `68559e99...eec2`, as commented. On a fork pull request it runs with a read-only token and no secrets. No finding.

**ADR 0028 behaviour, reproduced** in a scratch directory outside the repository with `uv run --no-project --python 3.12 --with ...`:

- PyYAML 6.0.4 `safe_load`: a mapping with `confirmed: true` then `confirmed: false` loads silently as `False`; `codes: {NO: Norway, no: other, FR: France}` loads as `{False: 'other', 'FR': 'France'}`; `region: NO` is `False`, `clock: 11:30` is `690`, key `on` is `True`; a `!!python/object/apply` tag raises `ConstructorError`.
- ruamel.yaml 0.19.1 `YAML()`: the duplicate raises `DuplicateKeyError` naming line 2 and line 5; codes stay `'NO'`, `'no'`, `'FR'`; `clock` is `'11:30'`; key `on` is `'on'`; the Python tag loads as inert data `['true']`; `lc.value("region")` gives `(1, 8)`.
- With Pydantic 2.14.4, unquoted `scale: 123456789012.123456` loads as `ScalarFloat` and validates as `123456789012.12346` (C-21).

All match the research record. The evidence supports the decision; see R-013 for two wording problems.

**ADR format.** Both ADRs have the header lines and the five MADR headings in order, status Proposed, an `Accepted when:` line, and one appended `docs/adr/LOG.md` row each. ADR 0029's Accepted-when condition on E3 and E4 is now met on the hosted runner; owner acceptance (OT4) remains.

**Research records** (read at `8bf7270`; sources not re-fetched, by brief). Every claim row has a status, URL and evidence, and an access date per row or stated once for the table (third SDMX publisher). Unconfirmed items are labelled and each record has a "Not checked" section. Labelling and summary problems are R-005, R-006 and R-015. `size.py`, run with `python3 -I`, prints totals that match the record (for example 13.73M rows, 963.5 MB silver, 2.5 TB landing, expected case).

**Repository rules sweep** over every added file at `8bf7270`: email addresses (R-003), home-directory paths (R-001), em-dashes and en-dashes (none in our text; the Apache text in `LICENSE` is not ours), Mermaid present in each record that describes flow or structure (README, runbook, charter, results, ADR 0029, sizing, findings; labels with punctuation are quoted; not rendered here), LOG files changed by additions only, no publisher bytes and no fixtures committed.

## Findings

| ID | Severity | Location | Problem | Requested change |
|---|---|---|---|---|
| R-001 | blocker | `tests/repo/__pycache__/test_community_files.cpython-314-pytest-9.2.0.pyc` (added in `ec4e481`) | A compiled bytecode file is committed. It embeds the absolute home-directory path of the owner's machine, with the username and an agent worktree directory. That is a personal detail in a public repository (DESIGN 12.5 and 12.7, rule 12). After a squash merge it is on `main` for good, because history is never rewritten (O27, O30). `.gitignore` gained `__pycache__/` one commit later, after the file was already tracked. | Remove it with `git rm` in a new commit on the wave branch before merge. Add a guard that fails when any `*.pyc` or `__pycache__/` path is tracked, for example an assertion that `git ls-files '*.pyc'` is empty in `test_community_files` or in the M0.2a hooks. The pull request ref keeps the old commit; the owner decides whether that matters. |
| R-002 | major | `README.md:4`; `tests/repo/test_community_files.py:37` | The Scorecard badge points at `api.securityscorecards.io`, which has no DNS record (`curl`: could not resolve host). `api.scorecard.dev` resolves and serves the badge (HTTP 302 to an SVG). The test asserts the wrong host, so it passes on a broken badge and AC9's badge check would pass falsely. | Use `https://api.scorecard.dev/projects/github.com/rjdscott/k2-economics-platform/badge` and assert `api.scorecard.dev` in the test. |
| R-003 | major | `docs/research/20261204-abs-rba-licence-and-access-terms/001-findings.md:27` and `:69` | Two ABS email addresses are written out. The plan's working rule says no file carries an email address (001-plan.md, "Commit identity"), and DESIGN 12.7 says no email address is used anywhere (O20). The community-files test scans only community files, so nothing caught it. | Replace each with a description and the page URL, for example "the API contact address on the Data API user guide". Extend the email scan to all tracked text files (M0.2a hook or a repository test). |
| R-004 | major | `docs/spikes/20261204-s5-dbt-sql-property-tests/002-results.md:5,41,42,96,103`; `001-charter.md:5`; `docs/adr/0029-property-tests-compiled-temporal-sql.md:9,31,59,69`; `docs/spikes/LOG.md`; `004-wave-1-findings.md:104` | E3 ran and passed on the hosted runner (numbers above), but every record still says it is pending. ADR 0029 asks the owner to accept on a speculative "1.6 times slower" margin and states compile at 1.3 to 2.3 s, while the hosted compile took 3.45 s (option 2's cost argument scales with it). The results file still tells the lead to push a per-task branch, which O34 replaced. | Record run `47261500233` with `nproc`, CPU model, install time, `session_seconds`, shell `real`, compile time, per-example time, `projected_suite_seconds` 36.9 and `max_pr_examples_per_property` 177 in `002-results.md`; set its status; append a Pass row to `docs/spikes/LOG.md`; update ADR 0029's context, compile figures and Bad consequences (status stays Proposed until OT4, per R-19); update W1-7 and the 004 table. |
| R-005 | major | `docs/research/20261204-s3-stand-in-image/001-findings.md:62,73,77`; `004-wave-1-findings.md:20,75`; research LOG row | pre-M0.12's done-criteria are not met. The plan (001-plan.md, pre-M0.12) asks whether the Lakekeeper image runs as non-root and exposes a health endpoint, and requires the ADR to exist if MinIO is replaced. The record did not check Lakekeeper and did not write the ADR. The findings file defers the ADR to wave 2 with no ruling, omits the unanswered Lakekeeper question, and the record and LOG say "Complete". | Either answer the Lakekeeper question from its documentation and draft the S3 stand-in ADR (0034, Proposed, OT8) in this wave, or mark pre-M0.12 as partial in 004 with the two carried items, who does them and the ruling that moves them before M0.12. |
| R-006 | major | `004-wave-1-findings.md:17,67`; `docs/research/20261204-archive-availability/001-findings.md:29,32`; research LOG row for the archive record | The findings summary goes beyond the record. It says "RBA and APRA do not keep per-release vintages" and "APRA back-series are ... backfill, not archive", but the record marks APRA per-release vintages unconfirmed (C-015) and leaves backfill or archive to v1.1. The RBA statuses "wrong" (C-009, C-012) rest on the absence of any retention statement, which supports "unconfirmed, none documented", not "wrong". The owner decides open item 2 from this summary. | Reword 004 lines 17 and 67 to match the record. Restate C-009 and C-012 as unconfirmed, or say in the evidence that the status rests on absence. Append a corrected row to `docs/research/LOG.md` rather than editing the existing one. |
| R-007 | major | `SECURITY.md:5`; `CODE_OF_CONDUCT.md` Reporting; `.github/ISSUE_TEMPLATE/config.yml:4` | All three send reporters to GitHub private vulnerability reporting, which is off on the live repository (runbook B3 returned `false`). The repository is already public, so merging publishes a reporting route that does not work. | Owner (OT2): enable private vulnerability reporting (runbook B3) before merging, and mark B3 in the runbook as due now. |
| R-008 | minor | `pyproject.toml:28` | `testpaths = ["packages"]`, so a bare `uv run pytest` collects 1 test and skips `tests/repo/test_community_files.py` (AC8). | `testpaths = ["packages", "tests"]`. |
| R-009 | minor | `packages/k2e-cli/tests/test_version.py:11`; root `pyproject.toml` | The only test of `k2e_cli` runs it in a subprocess, so the package is never imported in-process: `--cov=k2e_cli` warns "module was never imported", and `--cov=packages` reports 100% only because it measures the test file. When M0.3.2 sets `fail_under = 85` on `--cov=packages`, the gate passes without measuring product code. | Add an in-process test of `main(["--version"])` (expects `SystemExit` 0 and the version on stdout). In M0.3.2, set the coverage source to the package modules and omit tests. |
| R-010 | minor | `pyproject.toml:33` | `extend-exclude = ["docs", "spikes"]`. Ruff reads only Python files, so excluding `docs` exempts exactly one file, `docs/research/20261204-sizing/size.py`, whose output the sizing record and W1-1 rely on. Excluding `spikes` is sound: spike code is exempt from production rules (`spikes/README.md`) and the plan has mypy skip it. | Drop `docs` from the exclusion and fix or justify the four findings in `size.py` (three are B023 false positives). |
| R-011 | minor | `package.json:4` | pnpm is pinned at 9.15.0, which, as the findings file itself notes, lacks `minimumReleaseAge` and `strictDepBuilds` that DESIGN 12.5 requires. M0.1 owns the pin. | Pin a current pnpm that supports both settings now, or record the reason and the owner (M0.3.2) in the plan's unverified-facts table. |
| R-012 | minor | `docs/runbooks/001-repository-settings.md:20-28,44-56,60,100-106,108-114` | B1 says to make the repository public only after the community files merge, but it is already public. B7 asks for "selected" actions with no allowlist, which would block non-GitHub actions such as `astral-sh/setup-uv` used by `spikes.yml`, and its verify step does not read the allowlist. B6's verify returns HTTP 404 today. The diagram leaves out B11. A2 claims "squash only" but its verify reads only rule types. | Move B1 to Part A as already done. In B7, list the allowed action patterns and add a GET of `repos/{owner}/{repo}/actions/permissions/selected-actions`. In B6, state the expected result before a manifest reaches `main`, or use another check. Add B11 to the diagram. Reuse B8's query in A2. |
| R-013 | minor | `docs/adr/0028-yaml-library.md:9,16` | Line 9 blames a silently replaced duplicate key on YAML 1.1, but YAML 1.1 and 1.2 both require unique keys; the silent replacement is PyYAML's behaviour. Line 16 cites DESIGN 5.6 for "line and column for every `k2e contracts lint` error", which DESIGN 5.6 does not say. The decision does not depend on either (YAML 1.2 scalars and duplicate-key errors already decide it). | Attribute the duplicate-key behaviour to PyYAML. Present the position requirement as a new driver, or add it to DESIGN 5.6 when the ADR is accepted. |
| R-014 | minor | `docs/adr/0029-property-tests-compiled-temporal-sql.md:33,36`; `002-results.md:15`; `001-charter.md:40` | "The five S5 mutants of each temporal macro" generalises mutants written for `as_of` alone. The first-harness evidence ("system-to survived 2 of 4 runs") cannot be reproduced from committed code: no flag disables the sweep, and the earlier harness was never committed. The charter places the worked example in DESIGN 6.4; it is in 6.3, as `run.py` and the ADR say. | Say each temporal macro gets equivalent boundary mutants. Add a `--no-sweep` flag, or say that this evidence cannot be reproduced. Note the section number in the results file (the charter stays as written). |
| R-015 | minor | `docs/research/20261204-sizing/001-findings.md:35`; `docs/research/20261204-archive-availability/001-findings.md:25,53`; `docs/research/20261204-third-sdmx-publisher/001-findings.md:47,64` | Status labels go beyond their evidence, and two tasks only partly meet their done-criteria. Sizing C-013 is "confirmed" from a search-result summary, which the archive record's own rule labels partly or unconfirmed. Archive C-005 is "wrong" on one guessed URL. M0.10 has no yes or no for Job Vacancies and WPI, two v1 inputs. For M0.10b, the evidence that Eurostat permits automated access is "partly". | Relabel C-013 as partly and C-005 as partly. Either open the Job Vacancies and WPI release lists or carry the gap explicitly in 004. Call the Eurostat choice conditional on a person reading the API terms. |
| R-016 | minor | `docs/plans/20261204-v1-implementation-plan/004-owner-decisions-wave-1.md:21`; `CODE_OF_CONDUCT.md:25`; `.env.example:3` | The O34 ruling says per-task commits let one task be reverted without the others, but the owner squash-merges the wave, so `main` gets one commit. The Code of Conduct adapts CC BY 4.0 material without a link to the licence. `.env.example` says settings are added by the task that first needs them, then adds `K2E_ENV`, which nothing reads. | Say that a task on `main` is reverted with an inverse commit. Link `https://creativecommons.org/licenses/by/4.0/`. Remove `K2E_ENV` until a task reads it. |

Checked and dropped: `[tool.ruff.format] exclude = ["*.md"]` looked redundant, but the findings file records that ruff 0.17 formats Markdown, so it is kept. The dispatch-input path check accepts `..`, but only users with write access can dispatch. Mermaid labels flagged by a pattern check were all quoted. The `Co-Authored-By` trailers carry a non-personal no-reply address; O27 bars personal email, but the plan's wording ("no commit ... carries an email address") is wider than O27, which the owner may want to reconcile.

## Rules and definition of done

| Item | Met | Evidence |
|---|---|---|
| Rule 1, contracts are the source of truth | n/a | No contracts or generated files in this change |
| Rule 2, TDD | yes | Failing test commits precede both implementations; red on base and on the test commits, green on head (table above). Research, ADR and runbook tasks have no test by plan |
| Rule 3, invariants | n/a | No published data. S5 property-tests DESIGN 6.4 definitions 1 to 5 against a replay oracle |
| Rule 4, thin orchestration | n/a | No DAGs |
| Rule 5, pure core, IO at the edges | n/a | The temporal SQL prototype is spike code in `spikes/`, which nothing imports |
| Rule 6, adapters are archetypes | n/a | No adapters |
| Rule 7, golden fixtures | n/a | No fixtures and no publisher bytes committed; spike data is generated |
| Rule 8, strict typing | yes | `mypy --strict` clean on `k2e-cli` src and tests and `k2e-contracts` src; spike code exempt by `spikes/README.md` |
| Rule 9, ADR for a new dependency | yes | Workspace dev tools under ADR 0002 (001-plan.md); spike dependencies pinned in the spike lock, not the workspace; ruamel.yaml not added yet (ADR 0028 Proposed) |
| Rule 10, observability by default | n/a | No pipeline steps |
| Rule 11, licence gate | n/a | No `Source` contracts; the OT1 record feeds the owner's confirmation |
| Rule 12, security | no | Personal home-directory path in a committed `.pyc` (R-001); email addresses in a record (R-003). No secrets found; workflow least privilege and SHA pins verified |
| Rule 13, one writer, no rollback | n/a | No Iceberg writes |
| Ask before | n/a | Nothing in the change triggers one. The S3 stand-in choice (a compose component) is deferred (R-005) |
| DoD: tests first, coverage at or above 85% on `packages/` | partly | Tests first: yes. Coverage: product code is not measured (R-009) |
| DoD: lint and types clean | yes | `ruff check`, `ruff format --check`, `mypy --strict` clean as configured; see R-010 for the `docs` exclusion |
| DoD: contracts valid, `k2e contracts diff` bump | n/a | No contracts; the command does not exist yet |
| DoD: OpenAPI diff | n/a | No API |
| DoD: metrics, logs, traces and lineage | n/a | No pipeline steps |
| DoD: docs and ADRs updated | no | E3 result not recorded in the results file, ADR 0029, the spikes LOG or 004 (R-004); 004 overstates records (R-006) |
| DoD: no secrets, no unpinned dependencies | partly | No secrets found; `uv.lock`, `pnpm-lock.yaml`, `run.py.lock` and action SHAs pin everything; personal path and emails (R-001, R-003) |
| Peer-review DoD: Mermaid where a record describes flow or structure | yes | Present in all seven records that need one; the runbook diagram misses B11 (R-012) |
| Peer-review DoD: LOG files append-only | yes | `docs/adr`, `docs/research`, `docs/runbooks` and `docs/spikes` LOG diffs are additions only |

## Not checked

- Mermaid rendering on GitHub (no Mermaid CLI here); only the label and quoting rules were checked.
- actionlint, yamllint and gitleaks (not installed here); the workflow was reviewed by hand and the diff scanned with regular expressions.
- Research sources were not re-fetched (a separate agent does that); `6c30a27` and `005-wave-1-verification.md` were not reviewed.
- The cause of the B6 HTTP 404, and B9, which needs a GitHub App token.
- That pnpm 9.15 lacks the two settings (taken from the findings file); the GitHub rendering of the issue forms.
- `LICENSE` was compared with the operating system's canonical Apache-2.0 copy, not fetched from apache.org.

## Verdict

Reject, because of one blocker, R-001. The approach is sound and the evidence holds up when re-run: the tests were written first, lint and types are clean, the S5 spike passes locally and on the hosted runner, and ADR 0028's behaviour claims reproduce. But the committed `.pyc` would put a personal home-directory path on `main` permanently. Remove it, fix the six majors (R-002 to R-007), and a re-review of the delta in `002-rereview.md` should be enough to approve. The minor findings can be fixed in the same pass or carried to the wave 2 tasks named in each row.
