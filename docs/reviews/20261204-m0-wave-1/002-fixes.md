# Fixes: M0 wave 1 review findings R-001 to R-016

- Date: 2026-12-04
- Practice: peer-review
- Status: Final
- Author: lead session; agents used: Opus (fixes, briefed by the lead with the review and the lead's rulings)
- Links: [001-review.md](001-review.md); [pull request 2](https://github.com/rjdscott/k2-economics-platform/pull/2); [004-wave-1-findings.md](../../plans/20261204-m0-foundations-and-spikes/004-wave-1-findings.md); [runbook 001](../../runbooks/001-repository-settings.md); [S5 results](../../spikes/20261204-s5-dbt-sql-property-tests/002-results.md)

Every finding was checked against the files before it was fixed. None was found wrong. Base of this pass: `285286a`. Where a test was possible it was committed first and red; the exceptions are named in the table.

## Findings and what was done

| ID | What was done | Commit |
|---|---|---|
| R-001 | Bytecode file removed by the lead. Guard added: `tests/repo/test_tracked_files.py::test_no_bytecode_tracked` fails if `git ls-files` lists any `*.pyc` or `__pycache__` path. Not failing-first, because the file was already gone; the commit message says so | `285286a` (removal), `fc3f848` (guard) |
| R-002 | Scorecard host confirmed from the OpenSSF Scorecard README (`api.scorecard.dev`). The test now asserts the full badge URL (red first), then the README was fixed | `e5d48e7` (test), `161492a` (fix) |
| R-003 | `test_no_email_address_in_tracked_files` scans every tracked text file (red first, six matches). It allowed two forms: the no-reply address of the agents' commit trailer and GitHub's no-reply commit identity form (O27); the second round removed both (R-018, O42). Lock files and `LICENSE` hold no address. The two ABS addresses in the ABS and RBA terms record, plus an IMF address (007-verification, three times) and an RBA address (publisher and tooling facts), are replaced by a reference to the contact address on the cited page | `4e7eab8` (test), `46c8d2c` (records) |
| R-004 | Run 47261500233 confirmed with `gh run view --log`. Recorded in the S5 results (status Pass, hosted evidence per criterion, a hosted measurements table, "How E3 was run" under O34 replacing the per-task-branch instructions), the charter status line, ADR 0029 (Accepted-when condition met, hosted compile 3.45 s, hosted margin as a Bad consequence, option 2 cost; stays Proposed until OT4), one appended row each in `docs/spikes/LOG.md` and `docs/adr/LOG.md`, and 004 W1-7. ADR 0016 not edited | `c28a2f4` |
| R-005 | No ADR written, by lead ruling. The S3 stand-in record and a new LOG row say "Partly complete" and list the unanswered questions (Lakekeeper image non-root and health endpoint; SeaweedFS digests, non-root user and arm64; Lakekeeper on SeaweedFS with vended credentials). 004 W1-3 states the ruling: ADR 0034 is a wave 2 task, documentation research first, spike S1 proves the combination before acceptance | `22baca8` |
| R-006 | Archive C-009 and C-012 are unconfirmed, with the evidence saying the status rests on the absence of a statement; the APRA design row no longer claims more than C-015. 004's M0.10 summary and W1-2 match the record. Correction row appended to the research LOG | `d085162` |
| R-007 | Owner action, not changed by agents. Runbook B1 is now private vulnerability reporting, marked "do this before merging the wave 1 pull request". `SECURITY.md` keeps its instruction, which is true once the owner enables it | `b9e68f7` |
| R-008 | `testpaths = ["packages", "tests"]`; a bare `uv run pytest -q` collects 6 tests | `ec87069` |
| R-009 | `[tool.coverage.run]` measures `packages/` with tests omitted and unimported modules reported (`include_namespace_packages`); before, `main.py` showed 0%. New in-process test `test_main_version_in_process`; it passed on first run because the behaviour existed. k2e-cli now 86% | `ec87069` |
| R-010 | `docs` dropped from ruff's `extend-exclude`; `spikes` stays. The four `size.py` findings fixed (loop variables bound as lambda defaults, `.items()`); its output is byte-identical | `27bfcb5` |
| R-011 | pnpm release notes: `strictDepBuilds` from 10.3.0, `minimumReleaseAge` from 10.16.0. Test first (`tests/repo/test_ci_policy.py::test_pnpm_policy`), then pnpm pinned at 12.22.0 (newest 12.x older than 14 days), `minimumReleaseAge: 20160` and `strictDepBuilds: true` in `pnpm-workspace.yaml`, lock file regenerated. The policy rejected prettier 3.10.2 (published 3 December 2026), so prettier is pinned at 3.10.1. Recorded in 004 | `2eac2ba` (test), `2a2ef05` (pin) |
| R-012 | Visibility moved to Part A as A3; A2 reads `allowed_merge_methods`; B6 (Actions, old B7) lists `astral-sh/setup-uv@*` and `ossf/scorecard-action@*` and reads `selected-actions` back; B5 (dependency graph, old B6) is a manual check, because GitHub's REST documentation says the synchronous SBOM export stopped after 13 November 2026 and the other endpoints returned 404 and 403; the diagram includes licence detection. Part B renumbered B1 to B10. Every changed read-only command was run with `--method GET` | `b9e68f7` |
| R-013 | ADR 0028 (Proposed): silent last-value-wins attributed to PyYAML, not YAML 1.1; the line-and-column driver stated as a new requirement, added to DESIGN 5.6 on acceptance | `c6433bb` |
| R-014 | ADR 0029: "equivalent boundary mutants for each temporal macro". Results file: the first-harness evidence cannot be reproduced from committed code, and the worked example is in DESIGN 6.3. No `--no-sweep` flag was added, because that would change the spike code after the hosted evidence run; the charter stays as written | `c28a2f4` |
| R-015 | Sizing C-013 and archive C-005 relabelled partly. The Job Vacancies and WPI gap is carried in 004 W1-2 (release lists not opened). The Eurostat choice is conditional on a person reading its API terms, in the record and 004 W1-4. LOG rows appended | `d085162` |
| R-016 | O34 lead ruling now says a task on `main` is undone with an inverse commit (O34 itself unchanged). Code of Conduct links CC BY 4.0. `K2E_ENV` removed; nothing read it | `2a13be8`, `d46e77a`, `8cdd2f3` |

## Checks run on the final commit

`uv sync --locked`, `uv run pytest -q` (6 passed), `uv run ruff check`, `uv run ruff format --check`, `uv run mypy --strict` on the package sources and tests and `tests/repo`, and `pnpm install --frozen-lockfile` (pnpm 12.22.0, supply-chain policy passed). The tracked-files test confirms no tracked bytecode and no email address outside the allowlist.

## Left for the owner or the lead

- Owner: enable private vulnerability reporting (runbook B1) before merging pull request 2; it read `false` on 2026-12-04.
- Owner: the rest of Part B, including the new Actions allowlist (B6) and the manual dependency graph check (B5).
- Lead: the R-005 ruling makes S1 prove Lakekeeper on SeaweedFS before ADR 0034 is accepted, while the plan starts M0.12, whose stack S1 uses, only after OT8. 004 W1-3 records this as an open point.
- Lead: M0.2a's `make test` may pass plain `--cov`; `--cov=packages` also works with the new coverage config.
- Owner: whether files and commits may carry the no-reply address of the agents' commit trailer, from the review's "Checked and dropped" note. Since decided: no (O42).
- The pull request ref still holds the commit with the `.pyc` (R-001); the owner decides whether that matters.
