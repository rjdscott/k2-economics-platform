# Revisions: M0 Foundations and spikes working plan

- Date: 2026-12-04
- Practice: work-plan
- Status: Final
- Author: lead session; agents used: Opus (verified the review findings, applied the approved PLAN changes, revised the plan)
- Links: [001-plan.md](001-plan.md) (revised in place); [002-review.md](002-review.md); [owner decisions O27 to O30 and lead rulings](../20261204-v1-implementation-plan/003-owner-decisions-m0-plan.md); [PLAN.md](../../PLAN.md) section 3, M0

## Summary

Every review finding was checked against the files before acting on it. None was wrong; R-08 and R-15 rest on facts the reviewer gave from memory, which stay in the plan's unverified-facts table. All 30 are fixed in the plan or in PLAN.md, three of them with a decision still to come: R-08 and R-28 (AC6, only if RBA F1 or F2 holds a third-party series) and R-09 (wording in PLAN.md and DESIGN.md). All 23 proposed PLAN changes are resolved: 21 applied under owner decision O28, change 13 applied per lead ruling 1, and change 11 dropped and replaced per lead ruling 2.

One consequence shaped the revised waves. The plan now follows PLAN.md's dependency convention strictly: a task without `[P]` depends on every earlier task in the list. M0.5 and M0.6 stay without `[P]`, so M0.5 waits for M0.3, M0.3b, M0.3c and M0.3d, and M0.3b needs the owner's go-ahead (OT5). The plan therefore has seven waves instead of five, M0.5 and M0.6 are each one PR again, and marking M0.5 `[P]` is listed under "Needs lead decision".

The plan's owner tasks are renamed OT1 to OT9 (O1 to O7 in the reviewed draft, plus two new ones), because "O4" and the like already name owner decisions in PLAN.md section 6.

## Review findings

| Id | Severity | Verdict | Where fixed |
|---|---|---|---|
| R-01 | blocker | Fixed | O28 approved the PLAN changes; applied in PLAN.md M0. M0.0 and M0.1 are `[P] Needs: nothing`, so M0.0 does not block M0.1; M0.10b research needs nothing (change 14). Wave 1 of the plan is only PLAN tasks with `Needs: nothing` plus one `/research` run |
| R-02 | major | Fixed (O30) | Plan working rules "Branch and PR" and "No force push"; M0.3.2 red run on its own draft PR; PLAN principle 9 and the M0.3c checklist (squash merge only) |
| R-03 | major | Fixed | M0.2a `test` target runs pytest with `--cov=packages`; M0.3.2 sets `fail_under = 85`; `test_coverage_floor` asserts both |
| R-04 | major | Fixed | `fetch-depth: 0` in `clean-checkout` (M0.3.2) and `contracts` (M0.6); `commit-msg-lint`, a stdlib script (M0.2a), lints the merge-base range with merge commits skipped, and the PR title through `PR_TITLE` |
| R-05 | major | Fixed (lead ruling 2) | PLAN M0.3: dependency review also runs on push to `main`; plan M0.3.1; the AC9 proof now matches AC9 as written. If the action refuses push events, the task stops and reports (owner task OT9) |
| R-06 | major | Fixed (lead ruling 3) | Plan working rule "No publisher requests before confirmed terms"; M0.9a order (nothing requested or recorded before the contracts record OT1); M0.11 from documentation; PLAN M0.9 and M0.11 |
| R-07 | major | Fixed (lead ruling 4) | Plan M0.9b: authored from published documentation, nothing copied verbatim, reviewer checks against the cited documentation; M0.8b rejects a synthetic fixture with recorded response headers |
| R-08 | major | Fixed (lead ruling 5); AC6 contingency needs owner | OT1 covers each series in F1 and F2; M0.8a has no column filter; M0.8b rejects an RBA table whose `Source` row names another party; M0.9a stops for such a table; owner task OT9 |
| R-09 | major | Fixed in the plan (lead ruling 6); PLAN and DESIGN wording needs lead decision | Plan S3 section, "Ask before" and risks. PLAN M0 "Risks and fallbacks" and the DESIGN section 4 spike table still say "adopt dbt v2 catalogs"; not in the approved changes, so not edited |
| R-10 | major | Fixed (lead ruling 7) | Plan M0.3b: deny patterns, including `gh api` writes and push variants, tested against sample commands; M0.3d `test_every_gh_call_uses_get` |
| R-11 | major | Fixed (O29) | PLAN M0.3c and open item 9; plan owner tasks. Not verified that the ruleset is applied |
| R-12 | major | Fixed (O27) | Verified locally: the repository's `user.email` and the root commit's author and committer are GitHub noreply addresses. Plan working rule "Commit identity". The reviewer's extra suggestion, GitHub's account option to block pushes that expose a private email, is not part of O27 and is left to the owner |
| R-13 | major | Fixed | YAML library added in M0.2a, and M0.0 precedes M0.2 (PLAN convention); M0.2b is scripts only; M0.12 waits for all of M0.2, so `image-check` exists for its proof; M0.6 depends on every earlier task, M0.4b included |
| R-14 | minor | Fixed | Plan working rule "Lint before CI exists"; M0.2a merges first in wave 2 |
| R-15 | minor | Fixed | Plan M0.2a: each hook seeded in a scratch git repository, run at its own stage; M0.2b seeds `dependency-adr-check` with a base ref |
| R-16 | minor | Fixed | Plan M0.17 and PLAN M0.17 (change 9 condition): `spikes.yml` limited to the S5 directory and `workflow_dispatch`, removed by the gate PR |
| R-17 | minor | Fixed | Plan S5: T and S drawn from recorded boundaries; mutant survival means fixing the generator; ADR 0029 projects the full suite |
| R-18 | minor | Fixed | Plan spikes intro (S1 fallback sends S2 to S4 charters back); S4 prebuilt image and recorded host conditions |
| R-19 | minor | Fixed | Plan working rule "ADR status lines"; Gate updates DESIGN section 4 and `docs/spikes/README.md` |
| R-20 | minor | Fixed | Plan working rule "Shared files": LOG conflicts resolved by hand when merging `main` |
| R-21 | minor | Fixed | PLAN M0.5 deferral list and M6.1 (change 21 with the reviewer's addition); plan M0.5 "Not here" |
| R-22 | minor | Fixed | Plan M0.6: changed type major; changed code mapping as the tool's test for a changed meaning; label text patch |
| R-23 | minor | Fixed | Plan M0.7: allowlist on `k2e_*` metrics, instrumentation exempt |
| R-24 | minor | Fixed | Plan M0.3b (rules parsed from CLAUDE.md; deny patterns tested against commands); M0.9a (`test_sources_confirmed` dropped); M0.3c (SHA-256 of the licence text); M0.0 (heading names and order) |
| R-25 | minor | Fixed | Plan M0.12: `docker compose exec postgres psql` and `docker inspect` through `subprocess` |
| R-26 | minor | Fixed (lead ruling 9) | Plan pre-M0.12 research run in wave 1; owner task OT8 if a replacement ADR is needed |
| R-27 | minor | Fixed | Plan Goal: M1's start condition, and the owner asked to merge the M0.0 to M0.9 chain first and give OT1 and OT5 early |
| R-28 | minor | Fixed; AC6 contingency needs owner | OT1 is a PR comment linked from each `Source` `evidence` (plan OT1, M0.9a); an AC6 amendment only if no clean RBA table exists (owner task OT9) |
| R-29 | minor | Fixed | Plan M0.3.2 `pull_request` types include `edited`; M0.2b notes |
| R-30 | minor | Fixed, in a later wave than proposed | Plan M0.3 split into M0.3.1 (security workflows) and M0.3.2 (CI skeleton). Both sit in wave 4, not wave 2, because PLAN M0.3 depends on all of M0.2 |

Verdict counts: 30 fixed, 0 judged wrong, 0 not applied. Three carry a decision still to come: R-08 and R-28 (owner, only if OT1 finds a third-party series in RBA F1 or F2) and R-09 (lead, wording outside the plan).

## Proposed PLAN changes

| # | Change | Outcome | Where |
|---|---|---|---|
| 1 | M0.4 waits needlessly | Applied: `[P] Needs: M0.1` | PLAN M0.4 |
| 2 | M0.3b needs M0.1, not M0.3 | Applied | PLAN M0.3b |
| 3 | Split M0.3c and start it at once | Applied: M0.3c `Needs: nothing`; new M0.3d `make repo-check`, `Needs: M0.2, M0.3c` | PLAN M0.3c, M0.3d, section 5, Appendix A |
| 4 | M0.8's precondition needs the contracts | Applied: recorder needs M0.1; `test_fixture_hygiene` also needs M0.4 and M0.5 | PLAN M0.8 |
| 5 | M0.9 waits needlessly on M0.7 | Applied with the reviewer's addition: `[P] Needs: M0.5, M0.8`; nothing requested or recorded, even locally, before the `Source` contract records the confirmations; real bytes never pushed before then | PLAN M0.9 |
| 6 | M0.11 should need nothing | Applied with the reviewer's condition as refined by lead ruling 3: no request to a publisher before its contract records confirmed access terms; payload figures are estimates until then | PLAN M0.11 |
| 7 | S1 and S2 wait on research they do not use | Applied: M0.13 `[P] Needs: M0.11, M0.12`; M0.14 `[P] Needs: M0.13` | PLAN M0.13, M0.14, spikes graph |
| 8 | S4 omits a dependency | Applied: `Needs: M0.12, M0.13` | PLAN M0.16 |
| 9 | S5 needs a runner, not the workspace | Applied with the reviewer's condition: `Needs: nothing`; `spikes.yml` scoped to S5 and removed after the gate | PLAN M0.17 |
| 10 | `clean-checkout` has no task | Applied: M0.3 names the job; its check now reads "`clean-checkout` fails below the floor" | PLAN M0.3 |
| 11 | Check dependency review on pull requests for AC9 | Dropped (O28); replaced per lead ruling 2: dependency review also runs on push to `main`, and the task stops and reports if the action does not support it. AC9 unchanged | PLAN M0.3 |
| 12 | Add `licence.redistribution` | Applied: `permitted` or `not_permitted` | PLAN M0.4, M0.8; DESIGN 5.2, 15 |
| 13 | Classify `Source` changes | Applied per lead ruling 1: `archetype`, `licence.id`, the redistribution flag or access terms major; documentation fields patch; anything else minor | PLAN M0.6; DESIGN 5.7 |
| 14 | Third publisher's `Source` contract in M9 | Applied with the reviewer's addition: M0.10b research `Needs: nothing`; its synthetic fixture moves to M0.9; its contract is written in M9.4 | PLAN M0.9, M0.10b |
| 15 | `k2e-core` unused in M0 | Applied: M1.1 creates it | PLAN M0.1 |
| 16 | No ADR covers the YAML library | Applied: new M0.0 (ADR 0028), with the reviewer's note on transitive PyYAML | PLAN M0.0, section 2 |
| 17 | Owner checklist gaps | Applied: Renovate app, CodeQL advanced setup with default setup off, required checks after their first green run | PLAN M0.3c |
| 18 | AC3's seeded under-bump runs at the gate | Applied | PLAN M0.6 and the AC3 done-criterion |
| 19 | Reserve spike ADR numbers | Applied with the reviewer's condition | PLAN sections 2 and 4, M0 spikes paragraph; `docs/adr/README.md`; DESIGN section 4 |
| 20 | OTLP push in M0.7 only with an endpoint | Applied | PLAN M0.7 |
| 21 | M0.5 lint scope | Applied with the reviewer's addition (product licence propagation, R-21): deferred rules named with their first consumer | PLAN M0.5, M4.4, M6.1 |
| 22 | Spike prerequisites | Applied: Docker needed for M0.12 and S1 to S4 | PLAN M0 spikes paragraph |
| 23 | List numbering | Applied: M0 list numbered 1 to 22 | PLAN M0 |

## Matching edits beyond the 23

PLAN.md:

- M0.1 is marked `[P] Needs: nothing`. Without it, the PLAN convention would make M0.1 depend on M0.0, now first in the list (change 16).
- O29 and O30 are reflected where the decision log says they are recorded: principle 9 (squash merge, no force push, update by merging `main`), the M0.3c checklist (minimal ruleset first, squash merge only) and open item 9.
- Section 2 overview, the overview Mermaid label and M1 "Starts when" read "M0.0 to M0.9".
- Section 5 measure 15 and Appendix A cite M0.3d for `make repo-check`.
- Conventions and the section 6 introduction cite the 003 owner-decisions file; the decision log gains O27 to O30.
- Both M0 Mermaid graphs are redrawn to the revised dependencies.

DESIGN.md (smallest matching edits; no change to the tri-temporal schema or any invariant):

1. Section 4, spikes sentence: result ADRs use the numbers reserved in the M0 work plan (change 19).
2. Section 5.2, source contract example: `redistribution: permitted` under `licence` (change 12).
3. Section 5.7: a `Source` classification bullet (change 13, lead ruling 1).
4. Section 15: `Source.licence` gains `redistribution` (change 12).

`docs/adr/README.md`: a "Reserved numbers" paragraph listing 0028 to 0033, and the definition-of-done line allows a reserved number (change 19's condition). No Accepted ADR body was edited.

## Needs lead decision

1. **M0.5 `[P]`.** M0.5 and M0.6 keep their PLAN status without `[P]`, so M0.5 waits for M0.3, M0.3b, M0.3c and M0.3d, and through M0.3b for OT5. Marking M0.5 `[P] Needs: M0.0, M0.4` would move the contracts chain from wave 5 to wave 3. M1 still waits for M0.3b, because it needs all of M0.0 to M0.9.
2. **S3 fallback wording (R-09).** PLAN M0 "Risks and fallbacks" ("S3: adopt dbt v2 catalogs if they passed the comparison") and the DESIGN section 4 spike table ("If it fails: Adopt dbt v2 catalogs ...") contradict rule 13 and lead ruling 6. Suggested wording: "S3: if it fails, the spike record says so and the owner decides; dbt v2 catalogs writing Iceberg would be a second writer and amend rule 13".
3. **Lead ruling 1 and M1.6.** "A change to access terms is major" makes M1.6's re-read of `abs` and `rba` access terms (a new `confirmed_on`) a major contract change, which is an "Ask before" item. Suggested: treat `confirmed_on` and `evidence` of `licence` and `access_terms` as documentation fields (patch).
4. **Reading of lead ruling 3.** The plan reads "a request to a publisher" as a request to its data, API or structure endpoints. Reading published documentation and terms pages for `/research` (M0.10, M0.10b, M0.11, M0.9b) is treated as allowed; otherwise M0.10b could never run, since the third publisher's contract arrives in M9. Please confirm.
5. **Synthetic structure source.** PLAN M0.9 and DESIGN 12.5 say synthetic fixtures are built from the publisher's "published structure message". Under lead ruling 3 no agent fetches one from OECD, BIS or the third publisher in M0, so M0.9b works from published documentation. Confirm, or have a person supply the structure details.
6. **Accepted ADR wording, not edited.** ADR 0006 lists `licence = {id, url, confirmed, confirmed_on, evidence}` without `redistribution`; ADR 0001 says spike results take the next free number. Neither blocks work. An amending ADR can make them exact if wanted.
7. **CLAUDE.md, outside `docs/`, not edited.** Its "Never" line does not mention force push (O30), and rule 14 does not mention squash merge. The deny rules (M0.3b) and the plan's working rules cover both meanwhile.

## Still open for the owner

- OT1 (ABS and RBA terms, and the F1 and F2 series check) and OT5 (go-ahead for `.claude/settings.json`), both asked for early; OT2 and OT4 before the gate.
- Conditional: OT8 (S3 stand-in ADR, if MinIO has no maintained image) and OT9 (S3 spike failure; AC6 if RBA has no clean table; AC9 if dependency review cannot run on push).
- Optional, from R-12: GitHub's account setting that blocks pushes exposing a private email.

## Verification

- Each finding was checked against PLAN.md, DESIGN.md, CLAUDE.md, the ADRs and the plan before acting; R-12 was also checked against the local git configuration and the root commit.
- The changed Mermaid blocks (PLAN.md section 2 and the two M0 graphs; 001-plan.md's two graphs) were rendered with a Mermaid CLI already cached on this machine, with no download.
- No em-dashes or en-dashes in the files touched; task ids and section references touched were checked to resolve.
- Not verified, because they need network access: whether the O29 ruleset is applied, whether the dependency review action accepts push events, MinIO's image status, the RBA F1 and F2 series sources, Claude Code's deny-rule pattern syntax, and how GitHub renders the diagrams.
