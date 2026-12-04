# Re-review: M0 wave 1 (pull request 2, `feat/m0-wave-1`), fixes for R-001 to R-016

- Date: 2026-12-04
- Practice: peer-review
- Status: Final (verdict: approve with changes)
- Author: independent reviewer agent (Opus), the author of [001-review.md](001-review.md); briefed with the fixes record and the commit range, not with conclusions; no sub-agents. Every check below was run by this reviewer.
- Links: [pull request 2](https://github.com/rjdscott/k2-economics-platform/pull/2); [001-review.md](001-review.md); [002-fixes.md](002-fixes.md); [005-wave-1-verification.md](../../plans/20261204-m0-foundations-and-spikes/005-wave-1-verification.md); [004-wave-1-findings.md](../../plans/20261204-m0-foundations-and-spikes/004-wave-1-findings.md); S5 runs [47261500233](https://github.com/rjdscott/k2-economics-platform/actions/runs/47261500233) and [47265001066](https://github.com/rjdscott/k2-economics-platform/actions/runs/47265001066)

## Scope

- Change: the delta on pull request 2 since review 001: `6c30a27` (source verification, out of scope in 001), `285286a` and `fc3f848` to `139bd3c` (fixes), 20 commits.
- Base SHA: `8bf72707db1b67eb70e1cf52e41d734f60ceb4fa` (head reviewed in 001; merge base with `main` is still `0d64ccc`) / Head SHA: `139bd3ce8323dc521bd5f8579b0f790f98480975` (the pull request head on GitHub, equal to the local branch).
- Intent: fix R-001 to R-016 as recorded in 002-fixes.md, and add 005-wave-1-verification.md.
- Known and accepted, not raised again: the removed bytecode file stays reachable in the pull request's history, because the project never force pushes (the owner has been told); R-007 is an owner action before merge.

## Tests-first evidence

Each commit was checked out in a scratch clone outside the repository and `pytest -q tests/repo` run there.

| Test | Base result | Head result | Command |
|---|---|---|---|
| `test_no_email_address_in_tracked_files` | fails at `4e7eab8` (six matches: two ABS, three IMF, one RBA) | passes at `46c8d2c` and `139bd3c` | `pytest -q tests/repo` |
| `test_community_files` (full badge URL) | fails at `e5d48e7` ("README lacks the Scorecard badge") | passes at `161492a` and `139bd3c` | same |
| `test_pnpm_policy` | fails at `2eac2ba` ("pnpm@9.15.0 predates minimumReleaseAge") | passes at `2a2ef05` and `139bd3c` | same |
| `test_no_bytecode_tracked` | passes at `fc3f848`: the file was already removed in `285286a`, so this guard was never red (002 says so) | passes | same |
| `test_main_version_in_process` | not applicable: a coverage test of existing behaviour, added with the config in `ec87069` | passes | `pytest -q` |

## Checks run

All at `139bd3c`, on 2026-12-04.

| Check | Result |
|---|---|
| `uv sync --locked` | ok |
| `uv run pytest -q` from the root | 6 passed; `tests/repo` is now collected (R-008) |
| `uv run pytest --cov` | `k2e_cli/main.py` 7 statements, 1 missed, 86%; both package `__init__` files listed; no test file in the report; total 86% (R-009) |
| `ruff check .`, `ruff format --check .` | clean, `size.py` included; 8 files formatted |
| `mypy --strict` on `k2e-cli` src and tests, `k2e-contracts` src, `tests/repo` | clean, 7 files |
| `pnpm install --frozen-lockfile` | pnpm switched itself to 12.22.0; exit 0; "Lockfile passes supply-chain policies"; prettier 3.10.1 installed; working tree clean afterwards |
| Release ages (npm registry metadata) | pnpm 12.22.0 published 2026-11-17 (17 days old); 12.23.0 on 2026-11-22 is under 14 days, so 12.22.0 is the newest 12.x the policy allows, as 004 says. prettier 3.10.1 on 2026-11-12; 3.10.2 on 2026-12-03, as stated |
| `pnpm-lock.yaml` | Two YAML documents. The first pins pnpm 12.22.0 under `packageManagerDependencies` with its 15 optional `@pnpm/exe.*` platform binaries; the second pins prettier 3.10.1. 17 sha512 integrity hashes, no ranges, no git or tarball sources. The 177 added lines are pnpm 12's self-pin |
| `size.py` | stdout at `8bf7270` and at `139bd3c` byte-identical (`python3 -I`, `cmp`, 25 lines) |
| Scorecard badge | the `api.scorecard.dev` badge URL answers HTTP 302 to the Scorecard image |
| S5 records against run 47261500233 | every figure in the results file, charter, ADR 0029, both LOG rows and 004 W1-7 matches the log: `nproc=4`, AMD EPYC 9V74, 15,983 MB, install `real 0m0.818s`, compile 3.45 s, `session_seconds=7.584`, shell `real 0m7.937s`, 200 examples, 0 failures, 53.9 per second, `projected_suite_seconds` 36.95, `max_pr_examples_per_property` 177, seed 2147859533, import 0.363 s, body mean 12.1 ms and p95 24.5 ms, 7.42 queries per example, the six coverage counters, rows median 13 and maximum 100, E2 compile 2.12 s and killed after 0 examples. ADR 0029 still says Proposed |
| `gh pr checks 2` | `s5` pass, run 47265001066 on head `139bd3c` (see R-017) |
| `spikes/`, `.github/` | unchanged since `8bf7270` |
| LOG files | `docs/adr` +1, `docs/research` +9, `docs/reviews` +1 (the 001 row), `docs/runbooks` +1, `docs/spikes` +1; no line removed |
| Dashes | em-dashes only inside verbatim source quotes (005 rows 17 and 19, and two older records); none in new prose |

### Scan of every tracked file

| Pattern | Method | Result |
|---|---|---|
| Home-directory paths, usernames in paths, agent worktree paths | `git ls-files -z \| xargs -0 grep -nIE` for user directories under the Linux, macOS and Windows home roots, `/root/`, a projects directory and agent worktree directories | none |
| Owner handle | the same, for the GitHub handle | 19 matches, all the public repository URL |
| Email addresses | broad address pattern over all text files | two matches, both the agent co-author trailer address, in 002-fixes.md lines 17 and 42 (R-018) |
| Secrets | GitHub, AWS, Slack, OpenAI, Anthropic and Google key formats, private key blocks, key, token and password assignments | none |
| Binary files | no tracked file contains a NUL byte; the only files `grep -I` treats as binary are the two empty `py.typed` markers. `strings -n 6` over every tracked file, filtered by the path patterns | 0 hits |

### Runbook, every Verify command

Run with `--method GET` exactly as written in `docs/runbooks/001-repository-settings.md`. Every command parses and every field it reads exists.

| Step | Result | Matches expected |
|---|---|---|
| A1 | `{"delete_branch":true,"merge":false,"rebase":false,"squash":true}` | yes |
| A2 | one ruleset, `main-minimal`, active, branch; types `deletion`, `non_fast_forward`, `pull_request`; methods `["squash"]` | yes |
| A3 | `public` | yes |
| B1 | `false` | not yet (R-007, owner) |
| B2 | `COMMIT_OR_PR_TITLE` | not yet (owner) |
| B3 | `{"push":"enabled","scan":"enabled"}` | yes |
| B4 | `not-configured` | yes |
| B5 | SBOM export HTTP 404 and dependency review compare HTTP 403, as the step says; `security_and_analysis` has no dependency graph field, so the manual check is justified | manual by design |
| B6 | `{"allowed_actions":"all","sha_pinning_required":false}`; `selected-actions` answers HTTP 409 "All actions and workflows are allowed on this repository", exactly as the step predicts. The only workflow uses `actions/checkout` (GitHub-owned) and `astral-sh/setup-uv` (listed) | not yet (owner) |
| B7 | `pr` is `{"approvals":0,"code_owner":false,"last_push":false,"methods":["squash"]}`; `required_linear_history` missing | not yet (owner) |
| B8 | HTTP 403, needs a GitHub App token; the step's fallback covers it | fallback |
| B9 | no check runs on `main`; no required checks | expected interim state |
| B10 | HTTP 404 | expected until `LICENSE` reaches `main`; the diagram places B10 after the merge |

## Status of R-001 to R-016

| ID | Status | Evidence |
|---|---|---|
| R-001 | fixed | Removed in `285286a`; nothing under `__pycache__` or ending `.pyc` is tracked; the guard passes; no home-directory path in any tracked file, text or binary. The guard came after the removal, so it was never red. The wider class has no guard: R-019 |
| R-002 | fixed | README and test use the full `api.scorecard.dev` badge URL; HTTP 302 confirmed; red at `e5d48e7`, green at `161492a` |
| R-003 | fixed | Both ABS addresses, and three IMF and one RBA address found by the new test, replaced by a pointer to the cited page; no publisher address remains. The allowlist goes further than the plan: R-018 |
| R-004 | fixed | All S5 records carry run 47261500233 and match its log (Checks run); the per-task branch instructions are replaced by "How E3 was run"; ADR 0029 stays Proposed with its compile figures and option 2 cost corrected. A later hosted run changes the margin: R-017 |
| R-005 | fixed (second option) | The S3 stand-in record and a new LOG row say "Partly complete" and list the three unanswered questions; 004 W1-3 carries them with who does them and the ruling (ADR 0034 in wave 2, S1 before OT8). The label is honest: it matches the record's "Unanswered" section and the unmet done-criteria. The ruling opens a dependency cycle: R-020 |
| R-006 | fixed | Archive C-009 and C-012 are unconfirmed with the absence reasoning in their evidence; the APRA row and 004 W1-2 match the record; a correction row is appended and the old row kept. 005 still uses the old wording: R-021 |
| R-007 | partly fixed | Documentation fixed: runbook B1 is private vulnerability reporting, "before merging", and 004 repeats it. The live setting still reads `false`; owner action before merge, as agreed |
| R-008 | fixed | `testpaths = ["packages", "tests"]`; 6 tests collected from the root |
| R-009 | fixed | In-process test of `main(["--version"])`; coverage source is `packages` with tests omitted; `main.py` measured at 86% |
| R-010 | fixed | Only `spikes` excluded; `size.py` lint-clean; output unchanged byte for byte |
| R-011 | fixed | pnpm 12.22.0, `minimumReleaseAge: 20160`, `strictDepBuilds: true`; frozen install passes the supply-chain policy; test red first; lock file contents and release dates checked |
| R-012 | fixed | All five parts: visibility in A3; A2 reads `allowed_merge_methods`; B6 lists the patterns and reads `selected-actions`; the dependency graph step is manual with a stated, reproduced reason; the diagram includes licence detection. All commands verified above |
| R-013 | fixed | Duplicate-key behaviour attributed to PyYAML; the position requirement is stated as new to the ADR, with DESIGN 5.6 to gain it on acceptance |
| R-014 | fixed | "Equivalent boundary mutants" per macro; the results file says the first-harness evidence cannot be reproduced and notes DESIGN 6.3 |
| R-015 | fixed | Sizing C-013 and archive C-005 are partly, with reasons; archive counts add up (8, 1, 4, 10, total 23); the Job Vacancies and WPI gap is carried in 004 with who acts; the Eurostat choice is conditional in the record, its LOG row and 004 |
| R-016 | fixed | O34 now says a task on `main` is undone with a new reversing commit; the Code of Conduct links CC BY 4.0; `K2E_ENV` removed |

## Findings

| ID | Severity | Location | Problem | Requested change |
|---|---|---|---|---|
| R-017 | major | `docs/adr/0029-property-tests-compiled-temporal-sql.md:9,64,69`; `docs/spikes/20261204-s5-dbt-sql-property-tests/002-results.md` hosted table; `004-wave-1-findings.md` W1-7; `docs/spikes/LOG.md` | A second hosted run, [47265001066](https://github.com/rjdscott/k2-economics-platform/actions/runs/47265001066), ran the same spike code on head `139bd3c` and landed on a different CPU, AMD EPYC 7763: compile 4.61 s, 34.3 examples per second (about 29.2 ms each, 1.6 times run 47261500233), `session_seconds=10.976`, shell `real 0m11.457s`, `projected_suite_seconds` 56.3, `max_pr_examples_per_property` 107. E1 to E4 still pass, but the margin at 100 examples per property is 3.7 of 60 seconds, not "36.9 of 60". The owner accepts ADR 0029 (OT4) on records that show only the faster run. The fallback rule would still give 100 (107 rounded down to 25), so the count holds with no room for a longer compile or a larger suite, which the ADR itself expects | Record run 47265001066 beside 47261500233 in the results file, ADR 0029 (context and consequences: projected suite 36.9 to 56.3 s, largest PR count 107 to 177, compile 3.45 to 4.61 s), 004 W1-7 and a new spikes LOG row. Then either lower the PR count (for example 75) or keep 100 and say plainly that it fits the slowest runner seen with 3.7 s to spare, and name when the fallback is re-checked (for example on the first CI run of the real suite in M0.3.2). The owner decides at OT4 |
| R-018 | minor | `tests/repo/test_tracked_files.py:13-17`; `docs/reviews/20261204-m0-wave-1/002-fixes.md:17,42` | The plan says no commit, file, fixture or PR body carries an email address (001-plan.md, "Commit identity (O27)"; O20). The test allows two address forms in any file without an owner ruling; 002 itself lists the agent trailer address as an open owner question, yet writes that address into a file twice. No tracked file needs the GitHub no-reply form | Reword 002 lines 17 and 42 to describe the address without writing it. Remove both allowlist entries until the owner rules; if the owner allows them, cite the decision in the test comment |
| R-019 | minor | `tests/repo/test_tracked_files.py:27-45` | The R-001 guard covers only bytecode, which is one way a home-directory path gets in; nothing checks tracked files for the path itself. The email test silently skips any file with a NUL byte; today none is skipped, but golden fixtures (rule 7) will add binary payloads | Add a test that fails on home-directory paths in every tracked file, and scan binary files too (decode with replacement, or check printable runs as `strings` does) instead of skipping them |
| R-020 | minor | `004-wave-1-findings.md` W1-3; `001-plan.md:239,249,250` | The R-005 ruling makes OT8 wait for S1, but the plan still starts M0.12 only after OT8 (line 249) and starts S1 only after M0.12 (line 250): a cycle. 004 names it as an "open point for the lead" with no owner or date | The lead rules before wave 2 starts and amends the wave table and the OT8 row in the same change, for example: M0.12 builds on ADR 0034 while it is Proposed, as it already does on ADR 0004, and OT8 moves to the M0 gate |
| R-021 | minor | `005-wave-1-verification.md:30,63`; `004-wave-1-findings.md` sources section | 005 row 12 grades "The RBA keeps no dated vintages" as "holds (absence claim)" and its support table calls the W1-2 RBA part "supported", the strong reading R-006 removed from the archive record (C-009 and C-012 are now unconfirmed). 004 lists W1-3 and W1-4 under "Partly supported" while calling each "supported" in the same line, and drops three of 005's unverified items (APRA claims, Labour Force archive downloads, RBA C-010 quotes) | Add a short "Later corrections" note to 005 pointing to R-006 and the unconfirmed labels. In 004, use one grade per finding and carry the three missing items into "Still unverified" |
| R-022 | minor | `005-wave-1-verification.md:11` | The verifier fetched about 30 publisher pages with "a generic browser-style User-Agent". The project's stated mitigation against publishers blocking access is an identified User-Agent with the repository URL (DESIGN 7.7 and the risk table, O20); posing as a browser works against that, even for documentation pages | State in `docs/research/README.md` that documentation fetches use an identified User-Agent (project name and repository URL, no email). No change to 005's evidence is needed |

Note, no change requested: the S3 stand-in record's status "Partly complete" is outside the research template's set (In progress, Complete). It is honest and clear; if the practice keeps a closed set, "In progress" with the same note says the same.

## Rules and definition of done

| Item | Met | Evidence |
|---|---|---|
| Rule 1, contracts are the source of truth | n/a | No contracts or generated files |
| Rule 2, TDD | yes | Three new tests red at their own commits and green after; the bytecode guard was not red first (acknowledged); the coverage test covers existing behaviour |
| Rule 3, invariants | n/a | No published data |
| Rules 4 to 7 | n/a | No DAGs, core code, adapters or fixtures |
| Rule 8, strict typing | yes | `mypy --strict` clean on 7 files, `tests/repo` included |
| Rule 9, ADR for a new dependency | yes | pnpm and prettier are existing dev tools, re-pinned; no new dependency |
| Rule 10, observability | n/a | No pipeline steps |
| Rule 11, licence gate | n/a | No `Source` contracts |
| Rule 12, security | yes, with R-018 | No home paths, publisher addresses or secrets in any tracked file, binary included; the agent trailer address remains in 002 (R-018) |
| Rule 13, one writer, no rollback | n/a | No Iceberg writes |
| Ask before | n/a | The S3 stand-in choice is deferred to ADR 0034 and OT8 |
| DoD: tests first, coverage at or above 85% | yes | 86% on package source, tests omitted |
| DoD: lint and types clean | yes | ruff, ruff format, mypy |
| DoD: contracts, OpenAPI, signals | n/a | None in scope |
| DoD: docs and ADRs updated | partly | All R-004 to R-016 record fixes made; the second hosted S5 run is not recorded (R-017) |
| DoD: no secrets, no unpinned dependencies | yes | Lock files with integrity hashes; pnpm pinned exactly and self-pinned in the lock; actions pinned by SHA |
| Peer-review DoD: Mermaid where a record describes flow or structure | yes | Runbook diagram updated with B1 before the merge and B10 after |
| Peer-review DoD: LOG files append-only | yes | Additions only in all five LOG files |

## Not checked

- The S5 spike was not re-run locally: its code is unchanged since `cc0d383`, which review 001 ran, and two hosted runs now exist.
- GitHub's documentation claim that the synchronous SBOM export stopped after 13 November 2026 was not read; the 404 and 403 were reproduced.
- Research sources were not re-fetched: 005's quotes were checked for agreement with the records, 004 and each other, not against the publisher pages.
- The settings pages' button labels in Part B (UI wording) and Mermaid rendering on GitHub.
- actionlint, yamllint and gitleaks (not installed); the scans above used regular expressions and `strings`.

## Verdict

Approve with changes. R-001 to R-016 are fixed except R-007, the agreed owner action; no blocker remains. Before merge: the owner enables private vulnerability reporting (R-007), the second hosted S5 run is recorded and ADR 0029's margin restated (R-017), and the trailer address leaves 002 and the allowlist (R-018). R-019 to R-022 can land in wave 2, each with an owner named in the fixes record.
