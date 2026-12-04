---
name: retro
description: Run a milestone retrospective in docs/retros/ with measured facts (PRs merged, rework, escaped defects, planned versus actual time), what worked, what did not, and concrete changes to process, skills or CLAUDE.md, each with an owner. Use after every milestone gate, pass or fail. Not for a single incident (use postmortem) or for checking done-criteria (use gate).
argument-hint: "[milestone id, for example M1]"
---

# Retro

Convention, measured facts and definition of done: `docs/retros/README.md`. Record format: `docs/retros/TEMPLATE.md`.

## Inputs

`$ARGUMENTS` is the milestone id. If empty, ask one question: which milestone is this retro for?

## Procedure

1. Read the milestone's gate record, its work plan, the previous retro's actions, and the reviews, audits, incidents and handoffs dated within the milestone window (use each practice's LOG.md).
2. Derive a slug from the milestone (for example `m1`). Run `date +%Y%m%d` and create `docs/retros/YYYYMMDD-slug/`. If it exists, choose a more specific slug.
3. Brief a Sonnet agent to measure facts, each with the command or record that produced it, into `001-facts.md`:
   - PRs merged: `gh pr list --state merged --search "merged:FROM..TO"`.
   - Rework: `git log --oneline FROM..TO` filtered for `fix` and `revert`, plus reopened review or audit findings.
   - Escaped defects: rows in `docs/incidents/LOG.md` and bugs found after the gate.
   - Planned versus actual duration, from the plan and gate dates.
4. Brief an independent Opus agent with the facts and records, not your conclusions, to draft what worked, what did not, and candidate actions.
5. Write `002-retro.md` from the template: status of each previous action (done, dropped with reason, carried); what worked; what did not; actions that are concrete, each with an owner and a due milestone.
6. Changes to CLAUDE.md or a skill are written as proposed diffs for the owner and applied only with approval.
7. Append one row to `docs/retros/LOG.md`; a status change is a new row. Link each action to the plan task, skill or ADR that carries it.

## Working model

The lead session plans, briefs, orchestrates and verifies. The work itself (reviewing, researching, drafting, building) is delegated: Opus agents for judgement-heavy work, Sonnet agents for research and mechanical work. Reviewers and auditors are independent and are given the material, not the lead's conclusion. The lead verifies every agent result against the files before recording it. Agent output is never treated as owner approval.

## Definition of done

- [ ] Facts measured, each with its source
- [ ] Previous actions checked
- [ ] Every action concrete, owned and due
- [ ] CLAUDE.md and skill changes proposed as diffs to the owner
- [ ] LOG.md row appended; actions linked
