# Owner decisions on the M0 work plan

- Date: 2026-12-04
- Practice: work-plan
- Status: Approved by owner
- Author: lead session
- Links: [002-owner-decisions-kickoff.md](002-owner-decisions-kickoff.md) (O15 to O26), [M0 plan](../20261204-m0-foundations-and-spikes/001-plan.md), [M0 plan review](../20261204-m0-foundations-and-spikes/002-review.md)

## Owner decisions

- O27. Commit metadata carries no personal email. The repository's local git email is the owner's GitHub noreply address. The root commit was rewritten once and force-pushed to `main` on the owner's instruction, before any branch rule existed. No force push to `main` happens again.
- O28. The 21 changes to `PLAN.md` that the M0 plan proposed and the independent reviewer agreed with are approved, with the reviewer's conditions on changes 6, 9, 19 and 21. Change 11 is dropped. Change 13 is ruled by the lead below.
- O29. The owner applies a minimal ruleset on `main` now: require a pull request, block force pushes, restrict deletions. The full checklist follows in M0.3c.
- O30. Pull requests are squash-merged by the owner. Agents never force push. An agent updates a stale branch by merging `main` into it.

## Lead rulings on review findings

These follow from existing rules and owner decisions; none changes scope.

1. Change 13 (classifying `Source` contract changes): a change to `archetype`, `licence.id`, the redistribution flag or access terms is major; a change to documentation fields is patch; anything else is minor.
2. Change 11 is replaced by the reviewer's fix for R-05: the dependency review workflow also runs on push to `main`, if the action supports it. This is an unverified fact to confirm in the task; if it does not, the task stops and reports.
3. R-06: no agent sends a request to a publisher, and no real publisher bytes are recorded even locally, until the owner has confirmed that publisher's licence and access terms in its `Source` contract. M0.11 sizing uses published documentation and the synthetic fixtures until then.
4. R-07 (refines O24): a synthetic fixture is authored by us. It follows the publisher's documented structure, but no publisher file, including a structure message, is copied verbatim unless that publisher's licence permits redistribution. The hygiene test checks this where it can; the pull request review checks the rest.
5. R-08: before any RBA fixture is committed, the owner's confirmation covers each series in the recorded table, because RBA tables hold one column per series and some series come from third parties. A table with any third-party series is not committed; a synthetic fixture is used instead.
6. R-09: dbt writing Iceberg through dbt v2 catalogs would break rule 13 (one writer). It is not a fallback agents may adopt. If spike S3 fails, the spike record says so and the owner decides.
7. R-10: agent tooling that calls the GitHub API is read-only. `repo_check.py` passes `--method GET` on every call. The Claude Code deny rules cover `gh api` writes, `gh pr merge`, `git push --force` and pushes to `main`. Writing `.claude/settings.json` needs the owner's direct go-ahead.
8. R-02, R-03, R-04, R-13 and the minor findings are fixed in the plan as the reviewer proposes.
9. If MinIO has no maintained community image, the replacement S3 stand-in is chosen by a `/research` run and recorded in an ADR, as rule 9 requires.
