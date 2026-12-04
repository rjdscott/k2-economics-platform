---
name: peer-review
description: Review one specific change before merge (a PR, branch, commit range, contract change or doc) for correctness, tests-first evidence, the CLAUDE.md non-negotiable rules and the definition of done, and record a verdict (approve, approve with changes, reject) in docs/reviews/. Use before merging any PR and for every contract or API change. Not for a whole document set or codebase (use audit). The built-in code-review command can feed this review but does not replace it.
argument-hint: "[PR number, branch, commit range or path]"
---

# Peer review

Convention, checks and definition of done: `docs/reviews/README.md`. Record format: `docs/reviews/TEMPLATE.md`.

## Inputs

`$ARGUMENTS` identifies the change: a PR number, a branch, a commit range or a file path. If empty, ask one question: which change should be reviewed?

## Procedure

1. Resolve the change (`gh pr view N` and `gh pr diff N`, or `git diff BASE...HEAD`, or the path). Record base and head SHAs. Find the plan task, ADR or contract it implements.
2. Derive a slug from the PR or branch (for example `pr-42-sdmx-adapter`). Run `date +%Y%m%d` and create `docs/reviews/YYYYMMDD-slug/`. If it exists, choose a more specific slug.
3. Tests-first evidence: check that the new tests were committed before or with the implementation, then run them on the base commit (expect fail) and the head commit (expect pass) in a separate worktree. Record commands and results.
4. Brief independent reviewers in parallel with the diff, its plan task, CLAUDE.md and the relevant DESIGN.md sections. Do not pass on the author's summary or your view.
   - Opus: correctness, edge cases, DESIGN.md section 6.5 invariants.
   - Opus: each CLAUDE.md non-negotiable rule, one by one.
   - Sonnet: mechanical definition-of-done items, by running the commands in CLAUDE.md (lint, types, tests, coverage, `k2e contracts diff`, OpenAPI diff, secret scan) once they exist.
5. Verify every finding against the diff. Drop those that do not hold, noting why.
6. Write `001-review.md` from the template: tests-first table, findings with severity and location, one row per rule and per definition-of-done item with evidence, and the verdict. Verdict: `reject` if any blocker or the approach is wrong; `approve with changes` if only major or minor findings remain; `approve` if none remain.
7. After changes, re-review only the delta and the open findings in `002-rereview.md`.
8. Append one row to `docs/reviews/LOG.md`; a verdict change is a new row. Link the plan task, ADR or audit finding the change resolves, and add the review link to the PR description if the owner wants it.

## Working model

The lead session plans, briefs, orchestrates and verifies. The work itself (reviewing, researching, drafting, building) is delegated: Opus agents for judgement-heavy work, Sonnet agents for research and mechanical work. Reviewers and auditors are independent and are given the material, not the lead's conclusion. The lead verifies every agent result against the files before recording it. Agent output is never treated as owner approval.

## Definition of done

- [ ] Base and head SHAs recorded
- [ ] Tests-first evidence on base and head
- [ ] Every rule and definition-of-done item marked with evidence
- [ ] Docs in the change that describe relationships, flow, state or architecture have a Mermaid diagram (rules: `docs/README.md`, Diagrams)
- [ ] Findings verified; verdict stated
- [ ] LOG.md row appended; related records linked
