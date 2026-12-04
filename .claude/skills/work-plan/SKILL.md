---
name: work-plan
description: Write a detailed working plan for a milestone or task before building, in docs/plans/, with the goal and acceptance criteria quoted from docs/PLAN.md, ordered PR-sized tasks each with its failing test first, risks, ADRs and spikes needed, and done-criteria tied to commands. Use at the start of a milestone or before work spanning several PRs or layers. Not for editing the roadmap in docs/PLAN.md itself, or for proposals that still need a decision (use rfc).
argument-hint: "[milestone id, for example M1, or task name]"
---

# Work plan

`docs/PLAN.md` is the single living roadmap; a plan run is the detailed working plan for one part of it. Convention and definition of done: `docs/plans/README.md`. Record format: `docs/plans/TEMPLATE.md`.

## Inputs

`$ARGUMENTS` is a milestone id (for example `M1`) or a task name. If empty, ask one question: which milestone or task should be planned?

## Procedure

1. Read the milestone in `docs/PLAN.md` (goal, acceptance criteria, "Current milestone" marker), the DESIGN.md sections it cites, the ADRs it depends on, and any audit findings deferred to it, open retro actions and the last handoff.
2. Check `docs/gates/LOG.md`: if a milestone this one depends on (`docs/PLAN.md` overview, "Depends on") has not passed its gate, say so and ask the owner whether to proceed.
3. Derive a slug (for example `m2-abs-cpi-slice`). Run `date +%Y%m%d` and create `docs/plans/YYYYMMDD-slug/`. If it exists, choose a more specific slug.
4. Brief an Opus agent with the milestone text, DESIGN.md and CLAUDE.md to draft `001-plan.md` from the template: goal; acceptance criteria quoted with their section; ordered PR-sized tasks, each with its failing test first, files touched, proving command and dependencies; risks; ADRs and spikes needed; done-criteria tied to commands. Temporal logic tasks name property tests against the DESIGN.md section 6.5 invariants.
5. Brief a second, independent Opus agent with only the milestone criteria and the plan. It maps every criterion to tasks and reports gaps, oversized tasks, missing tests and "Ask before" items. Record this in `002-review.md`.
6. Verify each review point against the files, revise the plan, and record what changed in `003-revisions.md`.
7. Do not edit `docs/PLAN.md`. If the plan changes a milestone's scope or criteria, propose the change to the owner.
8. Append one row to `docs/plans/LOG.md`; a status change is a new row. Cross-link: deferred audit findings and retro actions link to the task that resolves them, and tasks link the ADRs and spikes they need.

## Working model

The lead session plans, briefs, orchestrates and verifies. The work itself (reviewing, researching, drafting, building) is delegated: Opus agents for judgement-heavy work, Sonnet agents for research and mechanical work. Reviewers and auditors are independent and are given the material, not the lead's conclusion. The lead verifies every agent result against the files before recording it. Agent output is never treated as owner approval.

## Definition of done

- [ ] Every acceptance criterion maps to at least one task
- [ ] Every task names its failing test and proving command
- [ ] Any part that describes relationships, flow, state or architecture has a Mermaid diagram (rules: `docs/README.md`, Diagrams)
- [ ] ADRs, spikes and "Ask before" items listed
- [ ] Independent review recorded and resolved
- [ ] LOG.md row appended; related records linked
