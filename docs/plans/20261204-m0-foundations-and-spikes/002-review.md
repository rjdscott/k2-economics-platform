# Review: M0 Foundations and spikes working plan

- Date: 2026-12-04
- Practice: work-plan
- Status: Final
- Author: independent reviewer (Opus)
- Links: [001-plan.md](001-plan.md); [PLAN.md](../../PLAN.md) section 3, M0; [CLAUDE.md](../../../CLAUDE.md); DESIGN.md sections 4, 5.2 to 5.7, 9.2, 12.3 to 12.7, 13, 15; ADRs [0002](../../adr/0002-monorepo-python-typescript.md), [0003](../../adr/0003-airflow-orchestration.md), [0004](../../adr/0004-iceberg-rest-catalog-duckdb.md), [0006](../../adr/0006-contract-first.md), [0007](../../adr/0007-archetype-adapters.md), [0008](../../adr/0008-quality-and-wap.md), [0009](../../adr/0009-opentelemetry-openlineage.md), [0016](../../adr/0016-dbt-owns-silver-and-gold.md), [0021](../../adr/0021-code-licence.md), [0022](../../adr/0022-review-enforcement.md), [0024](../../adr/0024-telemetry-semantic-conventions.md), [0027](../../adr/0027-public-repository.md); [owner decisions O15 to O26](../20261204-v1-implementation-plan/002-owner-decisions-kickoff.md)

## Summary

30 findings: 1 blocker, 12 major, 17 minor. Every done-criterion maps to at least one task, but one (AC9) is proved in a way the gate cannot accept, and two (AC1, AC6) can fail as specified. The blocker: wave 1 is described as needing nothing from the owner, yet five of its seven tasks only exist or only start early because of PLAN.md changes the plan itself says the owner has not accepted. Verdict: revise, and get the owner decisions in section 7, before wave 1 starts.

## 1. Coverage

| Criterion | Plan tasks | Verdict |
|---|---|---|
| AC1 `clean-checkout` | M0.1, M0.2a, M0.3 (M0.6b joins `make ci`) | Mapped; can fail or pass vacuously as specified (R-03, R-04) |
| AC2 invalid contracts fail lint | M0.4a, M0.4b, M0.5a, M0.5b | Mapped; one DESIGN 5.6 rule unaccounted (R-21) |
| AC3 diff tests; `contracts` job fails on an under-bump | M0.6a, M0.6b, gate | Mapped; the gate run needs M0.9a, so O1 |
| AC4 `assert_emits_signals` | M0.7 | Mapped (R-23) |
| AC5 core stack healthy | M0.12 | Mapped (R-25, R-26) |
| AC6 fixture hygiene, real ABS and RBA, synthetic others | M0.8a, M0.8b, M0.9a, M0.9b, M0.10b, O1 | Mapped; at risk (R-07, R-08, R-28) |
| AC7 seeded hooks, deny and rule-table tests | M0.2a, M0.2b, M0.3b, gate | Mapped (R-15, R-24) |
| AC8 community files, `repo-check` | M0.3c.1, M0.3c.2, O2 | Mapped (R-10) |
| AC9 CodeQL, dependency review, Scorecard on `main`; badge | M0.3, M0.3c.1, O2 | Not met as written for dependency review (R-05) |
| AC10 Apache-2.0 `LICENSE` | M0.3c.1 | Mapped (R-24) |
| AC11 spikes and ADR statuses | M0.13 to M0.17, O4 | Mapped (R-09, R-16 to R-19) |
| AC12 research records | M0.10, M0.10b, M0.11 | Mapped |
| Demo | all | Mapped |

Criteria with no task: none. Criterion whose proof does not match the quoted text: AC9 (R-05).

Tasks that serve no criterion: none outright. Notes:

- M0.0 (ADR 0028) is not strictly needed: `dependency-adr-check` only needs "an ADR" linked, and ADR 0006 already chose YAML contracts. Keep it anyway, because YAML 1.1 coercion (`NO` to `false`) is a real decision about contract integrity.
- Inside tasks, these serve PLAN task text but no done-criterion: `adr-lint`, the `dependency-scan` job, `test_renovate_policy`, `test_pnpm_policy`, `test_codeowners_and_pr_template`. Keep them; PLAN asks for them and they are cheap.
- `test_sources_confirmed` (M0.9a) duplicates lint and hygiene; drop it (R-24).
- `spikes.yml` (M0.17) is needed only for S5 E3; narrow it (R-16).

## 2. Findings

Index by check area: tests first R-15, R-17, R-24, R-25, R-29; size and order R-01, R-13, R-14, R-20, R-26, R-27, R-30; rules R-02, R-06, R-07, R-08, R-09, R-10, R-11, R-12; spikes R-09, R-16 to R-19; CI and gate R-03, R-04, R-05; contracts R-21, R-22; observability R-23; owner contingency R-28.

### Blocker

**R-01 (blocker). Wave 1 depends on unaccepted PLAN changes.**
- Location: wave schedule, wave 1 ("Now. Nothing from the owner"); task table.
- Problem: under PLAN.md as written, only M0.1 and M0.10 can start now. M0.3c needs M0.1, M0.11 needs M0.9, M0.17 needs M0.1, M0.10b needs M0.8, M0.0 does not exist, and M0.1 must create `k2e-core`. So wave 1 rests on proposed changes 3, 6, 9, 15, 16 and 19, which the plan says are "for the owner to accept or reject". M0.10b's move to wave 1 is not in the list at all. Later waves rest on changes 1, 2, 4, 5, 7, 11, 12, 13, 14 and 18 in the same way. PLAN.md "Changing the plan" requires an edit by PR.
- Fix: the owner accepts or rejects the proposals in one PLAN.md PR before wave 1. Add "M0.10b research needs nothing" to the list. Until then wave 1 is M0.1 and M0.10 only. In the plan, tag each task with the proposal numbers it relies on.

### Major

**R-02 (major). Force push is denied, but the workflow needs it.**
- Location: working rules "Starting work" and "Shared files"; M0.3 "Proves done"; M0.3b deny rules.
- Problem: rebasing a branch that is already pushed, or dropping M0.3's throwaway red commit, needs a force push. M0.3b denies `git push --force` (DESIGN 12.4) from wave 2 on, and a prefix match also catches `--force-with-lease`. Linear history plus several PRs per wave appending to `uv.lock` and `LOG.md` means stale branches are routine.
- Fix: the owner picks squash merge as the only merge method (also what release-please expects, research DS-045). Agents update a stale PR by merging `main` into the branch, never by force push; stacked work is first pushed after its rebase. M0.3's red run uses its own throwaway branch and draft PR, as the gate does for AC3. Under squash merge the PR title becomes the commit on `main`, so CI lints the title (R-04).

**R-03 (major). The 85% coverage floor is not wired.**
- Location: M0.2a `Makefile` `test`; M0.3 ("Does not edit the `Makefile`", `[tool.coverage]` only).
- Problem: `fail_under` does nothing unless pytest runs with `--cov`. M0.2a's `test` target does not mention coverage, and M0.3 may not touch the Makefile or the pytest table. AC1 would pass without the gate, and PLAN M0.3's check ("coverage job fails on a branch below the floor") would not.
- Fix: M0.2a's `test` target runs `pytest --cov=packages` (add `services` once it exists); M0.3 sets `fail_under = 85`; `test_coverage_floor` asserts both the flag and the number.

**R-04 (major). Commit lint and the contract diff break on a fresh runner.**
- Location: M0.2a `ci` target (commit lint over `origin/main..HEAD`); M0.3 `clean-checkout`; M0.6b `contracts-check`.
- Problem: the default checkout is shallow and has no `origin/main`, so the range and `diff against origin/main` fail. On `pull_request`, HEAD is GitHub's synthetic merge commit ("Merge X into Y"), which is not a Conventional Commit. No tool is named for linting a range; a pre-commit commit-msg hook checks one message file.
- Fix: `fetch-depth: 0` in `clean-checkout` and `contracts`; lint `$(git merge-base origin/main HEAD)..HEAD` with merge commits skipped; name the tool and seed it in M0.2a; under squash merge also lint the PR title, passed through an environment variable.

**R-05 (major). AC9 dependency review is proved against a different criterion.**
- Location: done-criteria, AC9 row; proposed change 11.
- Problem: the plan uses `--event pull_request`, while AC9 says `--branch main`. The gate checks PLAN.md as written, so AC9 fails unless the owner accepts change 11.
- Fix: meet AC9 as written. Add a `push` to `main` trigger with `base-ref: ${{ github.event.before }}` and `head-ref: ${{ github.sha }}`, which the dependency review action accepts for non-pull-request events (from memory; confirm in M0.3). Use change 11 only if that fails.

**R-06 (major). Real bytes recorded before access terms are confirmed.**
- Location: owner-only tasks, O1 row ("M0.9a may be prepared locally"); M0.11 ("Read from publisher structure and data endpoints").
- Problem: DESIGN 15 says "Capture and recording a real fixture need `automated_access: permitted` with evidence and a confirmation date." Recording ABS or RBA bytes locally before O1 breaks that, pushed or not. M0.11 also makes automated requests for full payloads before anyone has read the access terms.
- Fix: M0.9a records nothing before O1; "prepared" means tests and contract skeletons only. M0.11 starts after O1, or keeps to a few human-paced requests with the project User-Agent and lists them in its record. Ask the owner to do O1 during wave 1.

**R-07 (major). Synthetic structure fixtures may be real publisher bytes.**
- Location: M0.9b ("hand-made from each publisher's published structure message").
- Problem: a structure message (codelists, names, descriptions) is publisher content. A copied or trimmed structure file is real bytes, yet with `synthetic: true` in its sidecar it passes `test_fixture_hygiene`. OECD, BIS and the third publisher have no `Source` contract with a confirmed licence, so committing one breaks O24 and rule 7, and a public push cannot be withdrawn (ADR 0027). OECD pages also refuse automated fetches (DESIGN 7.2).
- Fix: the owner decides whether a trimmed verbatim structure message counts as "real structure" under O24. Until then, structure files are written by hand: the ids and codes parsing needs, with made-up labels and descriptions. Add this to the M0.9b peer-review checklist, since hygiene cannot detect it. A person downloads the OECD structure if fetches are refused.

**R-08 (major). RBA tables may carry third-party series that a row filter cannot remove.**
- Location: M0.8a (trim "by a recorded row filter"); M0.9a; O1.
- Problem: RBA tables are wide: metadata rows on top, one column per series. A row filter trims dates but cannot drop a series. From memory, not checked here, F1 and F2 include series whose `Source` metadata row names a party other than the RBA. DESIGN 15 keeps that party's conditions, and PLAN M0.9 commits "no table with third-party content".
- Fix: O1 also checks the `Source` row of every series in F1 and F2. If any is third-party, M0.8a adds a column filter that keeps the metadata rows, with a test, and M0.8b fails an RBA fixture that keeps a series whose `Source` row is not the RBA. If no clean table exists, the owner decides how AC6 is met.

**R-09 (major). The S3 fallback breaks non-negotiable rule 13.**
- Location: spikes, S3 fallback ("adopt dbt v2 catalogs if E3 passed"); "Ask before" section.
- Problem: dbt writing Iceberg through a catalog makes dbt a second writer. Rule 13 says only PyIceberg writes Iceberg tables, and ADR 0016 rejected option 4 for that reason. The plan treats adoption as an agent fallback recorded in ADR 0032. The engine and licence behind dbt v2 catalogs are also unverified.
- Fix: adopting dbt v2 catalogs is an owner decision that amends rule 13, ADR 0004 and ADR 0016. Until the owner rules, ADR 0032 stays Proposed and the fallback is "revisit 0016". Say so in the S3 section and under "Ask before".

**R-10 (major). `gh api` writes are not guarded, and agents hold an admin token.**
- Location: M0.3c.2 (`repo_check.py`, "GET requests only"); M0.3b deny rules.
- Problem: agents act with the owner's token (O19), which has admin rights. `gh api` switches to POST as soon as `-f` or `-F` fields are added, so "GET only" is not the default. The deny list names `gh repo edit` and `gh pr merge` but not `gh api` writes, so `gh api -X PUT .../pulls/N/merge` or a ruleset change gets past both.
- Fix: `repo_check.py` passes `--method GET` on every call, with a test that asserts it. Add deny patterns for `gh api` with `-X`, `--method` other than GET, `-f`, `-F` and `--input`, and for push variants (`git push -f`, a refspec ending in `:main`); `test_claude_settings_deny` checks them.

**R-11 (major). Nothing on the server guards `main` during waves 1 and 2.**
- Location: owner-only tasks, O2 row ("the deny rules (M0.3b) and the CLAUDE.md 'Never' line guard `main` meanwhile").
- Problem: the deny rules arrive in wave 2, and only after O5. In wave 1, seven agents push as an admin account with no ruleset on `main`, so prose is the only guard, and anything pushed is public at once.
- Fix: the owner applies the ruleset on `main` now with "require a pull request", "block force pushes" and "restrict deletions". Required checks are added later per runbook 001. This needs no CI and no runbook.

**R-12 (major). Every agent commit publishes a personal email address.**
- Location: working rules, "Branch and PR" (agents push as the owner's account).
- Problem: the root commit and the local git configuration carry a personal email address as author and committer. Every agent commit republishes it, against O20 and DESIGN 12.7 ("no email address is used anywhere") and rule 12. No test covers commit metadata. The address is not repeated here.
- Fix: owner decision before wave 1: set `user.email` for this repository to the GitHub noreply address, and turn on GitHub's option to block command-line pushes that expose a private email. Whether to leave the root commit or rewrite it (a force push to `main`, owner only) is also the owner's call.

**R-13 (major). Dependency errors in wave 3.**
- Location: task table, M0.3 and M0.12 "Depends on"; M0.6b; "Shared files".
- Problem: `test_ci_policy` must parse workflow YAML and `pnpm-workspace.yaml`, but the YAML library enters the workspace with M0.2b in the same wave; without it the test would use PyYAML pulled in by pre-commit and yamllint, which is undeclared. M0.12's proof "`image-check` passes on the compose file" needs M0.2b, also in wave 3. M0.6b's `test_build_leaves_committed_schema_unchanged` needs M0.4b, which it does not list; only the wave gate covers it.
- Fix: make M0.0 a dependency of M0.2a and move the dev-group YAML addition into M0.2a; M0.2b keeps only its scripts. Move M0.12's `image-check` proof to the gate, or add M0.2b to its dependencies. List M0.4b under M0.6b.

The corrected edges:

```mermaid
flowchart LR
  T00["M0.0 ADR 0028, YAML library"]
  T02A["M0.2a Make and pre-commit<br/>adds the YAML library to the dev group"]
  T02B["M0.2b Local hooks, scripts only"]
  T03["M0.3 CI skeleton"]
  T12["M0.12 Compose core stack"]
  T04B["M0.4b Models II and JSON Schema"]
  T06B["M0.6b contracts build"]
  GATE["Gate: image-check on the compose file"]
  T00 --> T02A
  T02A --> T02B
  T02A --> T03
  T02A --> T12
  T02B --> GATE
  T12 --> GATE
  T04B --> T06B
```

### Minor

**R-14 (minor). About twelve PRs merge before CI exists.**
- Location: waves 1 and 2.
- Problem: `ci.yml` arrives with M0.3 in wave 3, so "lint and types clean" is checked by no machine until then, and M0.2a's first `make lint` may fail on wave-2 code merged before it.
- Fix: merge M0.2a first in wave 2. Until M0.3 merges, each PR description pastes the output of `make lint` (before M0.2a: `uv run ruff check`, `ruff format --check`, `mypy --strict`), and the reviewer agent re-runs it.

**R-15 (minor). Some seeded hook tests cannot work as described.**
- Location: M0.2a `test_hook_fails_on_seeded_violation`; M0.2b joins the parametrization.
- Problem: seeding with `pre-commit run <hook> --files <tmp>` does not suit every hook. From memory, the gitleaks hook ignores file names and scans staged changes; the commit-message hook needs `--hook-stage commit-msg --commit-msg-filename`; `dependency-adr-check` needs git history and a base ref. Those cases would never go red, or never go green.
- Fix: run each hook in a scratch git repository in `tmp_path` with this repository's config, stage the seed, and use the hook's own stage and arguments.

**R-16 (minor). `spikes.yml` triggers on every spike.**
- Location: M0.17 (`pull_request` paths `spikes/**`).
- Problem: S1 to S4 PRs also touch `spikes/**` but need the compose stack, so the job fails or runs the wrong script on them.
- Fix: limit the trigger to the S5 directory plus `workflow_dispatch` with a directory input; remove it after the gate.

**R-17 (minor). S5's oracle check and timing can mislead.**
- Location: S5, E1 to E3.
- Problem: E2's mutant (`<=` to `<` on system time) survives unless query times equal recorded system times, which random timestamps rarely do, and no action is defined if E2 fails. E3 times one `as_of` macro, while ADR 0016 and DESIGN 4 ask for the temporal suite (invariants 1 to 5 and 8) under 60 seconds.
- Fix: draw T and S from recorded boundaries as well as random values. An E2 failure means fixing the generator inside the timebox. ADR 0029 records per-example time and projects the full suite before fixing the PR and nightly counts.

**R-18 (minor). S1 fallback effects and S4 measurement conditions are unstated.**
- Location: S1 fallback; S4 E1 and E3.
- Problem: if S1 adopts a fallback (Arrow scan or SQL catalog), S2's Lakekeeper ref questions and S3's attach change shape. S4's peak depends on the host (cgroup v1 or v2 memory accounting) and on whether Airflow installs packages at start-up.
- Fix: an S1 fallback sends the S2 to S4 charters back for review before code. S4 uses a prebuilt image, and its results record host memory, cgroup version and Docker version.

**R-19 (minor). Ownership of ADR status lines and DESIGN section 4 is unclear.**
- Location: note under M0.14 to M0.16 ("no two spike PRs edit the same ADR"); O4; "ADRs and spikes needed".
- Problem: a failed S1 or S5 amends 0004 or 0016 from its own PR (ADR README definition of done), so the note does not hold in every outcome. DESIGN section 4 states the four Proposed statuses in one sentence that three wave-5 spike PRs would each edit. Who sets Accepted after O4, removes the `Accepted when:` line and appends the LOG row is not said.
- Fix: each result-ADR PR edits only the status lines it changes; the gate PR updates DESIGN section 4 and `docs/spikes/README.md`. After the owner's acceptance comment, that PR's agent sets the status, removes `Accepted when:` and appends the `docs/adr/LOG.md` row.

**R-20 (minor). LOG conflicts in wave 1 happen before the union driver exists.**
- Location: "Shared files" (`merge=union` from M0.1).
- Problem: M0.10, M0.10b and M0.11 append to `docs/research/LOG.md`, and M0.0 and M0.17 to `docs/adr/LOG.md`, before M0.1 puts `.gitattributes` on `main`. The plan itself notes GitHub's merge button ignores merge drivers.
- Fix: state that LOG conflicts are resolved by hand when `main` is merged into the branch (R-02); the union driver helps only local merges.

**R-21 (minor). One DESIGN 5.6 lint rule has no home.**
- Location: M0.5b invalid files; proposed change 21.
- Problem: DESIGN 5.6 says a public product needs every input dataset to pass the licence gate. The rule is neither in M0.5b nor in change 21's deferrals.
- Fix: add an invalid file (public product with a non-public input) to M0.5b, or add the rule to change 21 with M6 as its first consumer.

**R-22 (minor). Diff classification cases are incomplete.**
- Location: M0.6a `test_classify`.
- Problem: "changed type" (major in DESIGN 5.7) is missing. "Changed code meaning: major" and "label: patch" cannot be told apart by a tool.
- Fix: add the type case. Define a meaning change as a changed code mapping (`maps_to` or the source mapping), and keep label text patch.

**R-23 (minor). The label allowlist ignores ADR 0024's exception.**
- Location: M0.7 `test_disallowed_metric_label_raises`.
- Problem: ADR 0024 applies the allowlist to `k2e_*` metrics only and says its test names the exception. An allowlist on every metric breaks once M7 adds instrumentation.
- Fix: apply the allowlist to `k2e_*` names and name the OpenTelemetry instrumentation exception in the test.

**R-24 (minor). Weak or redundant checks.**
- Location: M0.3b, M0.9a, M0.3c.1 and M0.0.
- Problem: `test_rule_check_table` hard-codes "rules 1 to 14", so a new rule 15 without a row passes. `test_claude_settings_deny` checks strings are present, not that they match risky commands. `test_sources_confirmed` restates what lint and hygiene already enforce. "`LICENSE` is the Apache-2.0 text" has no stated comparison. M0.0's `grep -c '^## '` printing 5 checks neither names nor order.
- Fix: parse the numbered rules from CLAUDE.md; test each deny pattern against sample commands; drop `test_sources_confirmed`; compare a SHA-256 of the canonical licence text; check the five headings by name and order.

**R-25 (minor). The integration test's tools are unnamed.**
- Location: M0.12 `test_core_stack_healthy`.
- Problem: checking databases and container users needs a Postgres client or a Docker library. Neither is named, and a new one needs an ADR (rule 9).
- Fix: use `docker compose exec postgres psql` and `docker inspect` through `subprocess`; no new dependency.

**R-26 (minor). The MinIO question is found out on the critical path.**
- Location: risks, MinIO row ("Confirm in M0.12").
- Problem: the image's status is learned in wave 3, on the path M0.12 to S1 to S2, S3 and S4. A replacement is an "Ask before" item and also touches M1's Object Lock tests.
- Fix: check image availability in wave 1 (a short `/research`, or inside M0.11), so the owner can decide before M0.12 starts.

**R-27 (minor). M1's early start is not planned for.**
- Location: goal; wave schedule.
- Problem: PLAN section 2 lets M1 start once M0.1 to M0.9 merge, and principle 2 puts capture first because vintages are lost for good. The plan never says so, and M0.9a sits in the last wave.
- Fix: add one line naming M1's start condition, and ask the owner to merge the M0.1 to M0.9 chain and do O1 first.

**R-28 (minor). No contingency for RBA in AC6, and O1 evidence is not durable.**
- Location: O1; risks.
- Problem: AC6 requires real RBA fixtures. If O1 finds the RBA terms do not permit redistribution, PLAN's risk line ("its fixtures are synthetic, so nothing waits") contradicts AC6. A "session message" is neither durable nor public evidence.
- Fix: O1 is given as a PR comment, linked from each `Source` `evidence`. If RBA fails, the owner amends AC6.

**R-29 (minor). Editing a PR description does not rerun `dependency-adr-check`.**
- Location: M0.2b notes (CI reads the PR body).
- Problem: `pull_request` workflows do not rerun on description edits unless `edited` is listed, so a fixed description leaves the check red until the next push.
- Fix: list `types: [opened, synchronize, reopened, edited]` for the job that runs the check.

**R-30 (minor). M0.3 is too large for one review.**
- Location: M0.3.
- Problem: four workflows, Renovate, the pnpm policy, the coverage floor, five tests and a grype experiment in one PR. CodeQL, dependency review and Scorecard need nothing from M0.2a.
- Fix: split the three security workflows into a wave-2 PR, so AC9 evidence and first green runs come earlier; M0.3 keeps `ci.yml`, coverage, the scan and the policies.

## 3. Tests first

Every build task names a failing test and a proving command; ADR and research tasks rightly have none. No test needs the network: the recorder uses a fake fetcher, `repo-check` uses recorded responses, and the diff test uses a local git repository. Problems are in R-15 (hooks that cannot be seeded as described), R-17 (a mutant that may survive), R-24 (tests that restate config or cannot catch a missing row) and R-25.

## 4. Size, order and wave 1

- Too large: M0.3 (R-30). M0.7 at "about 300 lines" is likely low but still one reviewable PR. M0.2b could split `adr-lint` (no done-criterion) from the three AC7 hooks if review drags.
- Dependency errors: R-13. Same-wave file overlaps not covered by the plan's rules: wave-1 LOG files (R-20) and DESIGN section 4 in wave 5 (R-19). The plan's one-editor rule otherwise holds for the `Makefile`, `main.py`, `.pre-commit-config.yaml` and `ci.yml`; I checked each wave.
- Wave 1 cannot start with nothing from the owner: it needs the proposals accepted (R-01), and should have the minimal ruleset (R-11) and the commit email decision (R-12) first. M0.11 should wait for O1 or stay human-paced (R-06).

## 5. Spikes

- Runnable and falsifiable: S1 E1 to E4, S2 E1 to E5, S4 E1 to E3 and S5 E1 to E3 are commands with assertions and fail cleanly. S3 E3 is "recorded either way", which matches PLAN's "compared" wording but decides nothing alone; acceptable, since E1 and E2 decide.
- Timeboxes: S1, S2 and S5 are realistic at 2 days. S3 is tight because E3 is open-ended. S4 is tight: an Airflow 3.4 image with PyIceberg and DuckDB, three services, digest pins and a measurement script.
- ADRs decided: S1 with S2 decide 0004, S2 decides 0008, S3 with S5 decide 0016, S4 decides 0003, matching PLAN AC11. Gaps: R-09 (an S3 fallback the agents may not adopt), R-17 (S5 times one macro, not the suite), R-18 and R-19.

## 6. Proposed changes to PLAN.md

| # | Verdict | Reason |
|---|---|---|
| 1 | Agree | Models need only M0.1; merge after M0.2a so lint covers them (R-14). |
| 2 | Agree | CODEOWNERS, the template and deny rules use nothing from CI. |
| 3 | Agree | `LICENSE` is urgent because the root commit is public; `repo-check` needs the Makefile. |
| 4 | Agree | The precondition reads `Source` contracts, so hygiene needs M0.4 and the M0.5 loader. |
| 5 | Agree | M0.9 uses nothing from M0.7; also add "never record before access terms are confirmed" (DESIGN 15, R-06). |
| 6 | Agree with a condition | Sizing does not need trimmed fixtures, but full-payload requests should follow O1 or stay human-paced (R-06). |
| 7 | Agree | S1 and S2 use neither M0.10 nor M0.10b; without `[P]` S1 also waits on O1 through M0.9. |
| 8 | Agree | S4's exit runs S1's script. |
| 9 | Agree with a condition | Spike code has its own environment; scope the workflow to S5 (R-16). |
| 10 | Agree | AC1 names a job no PLAN task creates. |
| 11 | Disagree | A push trigger with `base-ref` and `head-ref` should meet AC9 as written (R-05); unverified, so fall back to this change only if it fails. |
| 12 | Agree | A separate field is needed: overloading `confirmed` would mark a confirmed but non-redistributable licence as unconfirmed and blur the serving gate. Decide before M0.4a. |
| 13 | Unsure | A rule is needed, but "anything else minor" under-classifies a changed `archetype` or `licence.id`, which changes every dataset of the source. |
| 14 | Agree | Lint needs access terms confirmed by a person, which an agent cannot supply; also state that M0.10b's research no longer needs M0.8 (R-01). |
| 15 | Agree | An empty package is scaffolding for later; M1.1 creates it. |
| 16 | Agree | Rule 9, and the YAML 1.1 question is real; the ADR should also say no code imports the PyYAML that pre-commit and yamllint bring in transitively. |
| 17 | Agree | Renovate config does nothing without the app; default CodeQL setup conflicts with `codeql.yml`; early required checks block merges. |
| 18 | Agree | A diff against `origin/main` needs a contract on `main`, which arrives with M0.9a. |
| 19 | Agree with a condition | Also amend PLAN section 4 ("next free numbers") and note the reservation in `docs/adr/README.md`, so other ADR writers skip 0028 to 0033. |
| 20 | Agree | Matches ADR 0009 ("exporters are disabled by settings") and the PLAN observability track. |
| 21 | Agree with an addition | Add the product licence propagation rule (R-21). |
| 22 | Agree | It is a plan assumption more than a PLAN change. |
| 23 | Agree | The list does repeat 4, 5 and 11. |

## 7. New owner decisions

1. Accept or reject the proposed PLAN changes before wave 1, including the missing M0.10b dependency change (R-01).
2. Merge method (squash recommended) and how agents update stale branches without force push (R-02).
3. Apply the minimal ruleset on `main` now (R-11).
4. Commit author email: switch to the noreply address; keep or rewrite the root commit (R-12).
5. Whether a trimmed verbatim structure message may be committed for OECD, BIS and the third publisher (R-07).
6. dbt v2 catalogs as an S3 fallback, which would amend rule 13 (R-09).
7. If the RBA terms or F1 and F2 series block real RBA fixtures, how AC6 is met (R-08, R-28).
8. An S3 stand-in if MinIO has no maintained image (R-26, conditional).

## 8. Not checked

- No network: I did not confirm the dependency review action's push inputs, the gitleaks hook's behaviour, `gh api`'s POST default, the RBA F1 and F2 series sources, the MinIO image status, Scorecard's workflow restrictions or what dbt v2 catalogs need. Each is marked "from memory" where used.
- I did not render the Mermaid blocks, in the plan or here; I proofread this one line by line.
- I read DESIGN sections 4, 5, 9.2, 12, 13 and 15 and parts of 7.2, 7.7 and 11.1, not the whole document. I did not read the decision brief or research records beyond targeted searches, and did not check every PLAN M0.4 contract field against M0.4a.
- I read ADRs 0002 to 0004, 0006 to 0009, 0016, 0021, 0022, 0024, 0025 and 0027, and checked the headings and statuses of all 27 with grep (the plan's claim that all have the five headings in order holds).
