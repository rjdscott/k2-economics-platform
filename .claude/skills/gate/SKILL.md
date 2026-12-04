---
name: gate
description: Check a milestone gate in docs/gates/ by taking every done-criterion for the milestone from docs/PLAN.md, running or citing the command or test that proves it, recording the evidence, and giving a verdict (pass, or fail with the list of gaps). A pass moves the "Current milestone" marker in docs/PLAN.md and normally triggers a retro. Use when a milestone's work claims to be complete. Not for reviewing a single change (use peer-review).
argument-hint: "[milestone id, for example M1]"
---

# Gate

Rules, convention and definition of done: `docs/gates/README.md`. Record format: `docs/gates/TEMPLATE.md`. Never mark a criterion met without evidence.

## Inputs

`$ARGUMENTS` is the milestone id. If empty, ask one question: which milestone is being gated?

## Procedure

1. Read the milestone's done-criteria in `docs/PLAN.md`, the "Current milestone" marker, and the done-criteria table in the milestone's work plan. If the milestone is not the current one, stop and ask the owner.
2. Gates run on `main`: check out `main`, require a clean tree (`git status --short` empty) and record the commit (`git rev-parse HEAD`).
3. Derive a slug from the milestone (for example `m1`). Run `date +%Y%m%d` and create `docs/gates/YYYYMMDD-slug/`. If it exists, choose a more specific slug.
4. Quote every criterion and name the command or test that proves it. Criteria that say "on a clean machine" run in a fresh clone or container.
5. Brief a Sonnet agent to run every command at the recorded commit and capture output excerpts. Cited evidence must be a CI run or record at the same commit.
6. Brief an independent Opus agent with the criteria and the raw evidence only, not your verdict, to judge each criterion met or not met.
7. Reconcile. A criterion with no evidence, or evidence from another commit, is not met.
8. Write `001-gate.md` from the template. Verdict `pass` only if every criterion is met; otherwise `fail` with each gap linked to a new or existing plan task.
9. On pass: move the "Current milestone" marker in `docs/PLAN.md` (that line only) and run `/retro` for the milestone. On fail: hand the gaps to `/work-plan`.
10. Append one row to `docs/gates/LOG.md` and link the gate from the plan run.

## Working model

The lead session plans, briefs, orchestrates and verifies. The work itself (reviewing, researching, drafting, building) is delegated: Opus agents for judgement-heavy work, Sonnet agents for research and mechanical work. Reviewers and auditors are independent and are given the material, not the lead's conclusion. The lead verifies every agent result against the files before recording it. Agent output is never treated as owner approval.

## Definition of done

- [ ] Every criterion quoted; none skipped
- [ ] Every criterion has evidence at the recorded commit
- [ ] Evidence judged by an agent that did not produce it
- [ ] Verdict recorded; gaps linked to plan tasks
- [ ] On pass: marker moved, retro triggered
- [ ] LOG.md row appended
