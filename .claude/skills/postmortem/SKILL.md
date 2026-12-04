---
name: postmortem
description: Write a blameless postmortem in docs/incidents/ for an incident or escaped defect, with impact, a UTC timeline from logs and traces, detection, root cause by five whys, what went well, and actions with owner and due milestone. Required for every sev1 incident (unaudited publish, rebuild mismatch, capture gap, correction of publicly served data), every capture gap, every alert that failed to fire, any incident that consumed more than 20% of an error budget, and any defect found after a gate passed (DESIGN.md section 11.4); also useful after other pipeline failures, SLO breaches or late publishes. Not for routine failures the system handled as designed, or milestone process reviews (use retro).
argument-hint: "[incident description or ops.incidents id]"
---

# Postmortem

Convention, triggers and definition of done: `docs/incidents/README.md`. Record format: `docs/incidents/TEMPLATE.md`. Severities and postmortem triggers: DESIGN.md section 11.4.

## Inputs

`$ARGUMENTS` describes the incident or gives its id in `ops.incidents` (once that table exists). If empty, ask one question: which incident, and when did it start?

## Procedure

1. Collect evidence: the `ops.incidents` row (once that table exists), alerts, structured logs and traces filtered by `run_id`, `dataset_id` and `vintage_id`, affected releases, and the commits deployed at the time.
2. Derive a slug (for example `cpi-late-publish`). Run `date +%Y%m%d` and create `docs/incidents/YYYYMMDD-slug/`. If it exists, choose a more specific slug.
3. Brief a Sonnet agent to build the UTC timeline from logs, traces and alerts, each event with its source.
4. Brief an Opus agent with the timeline and evidence to draft `001-postmortem.md` from the template: severity (`sev1`, `sev2` or `sev3`, DESIGN.md section 11.4; when unsure, the higher), the trigger that required the postmortem, impact (datasets, products, vintages, duration, whether wrong data was served, error budget consumed), detection and time to detect (including any alert that should have fired and did not), five whys, what went well. Blameless: systems and decisions, not people.
5. Check each DESIGN.md section 6.5 invariant: held or broken, with evidence. A broken invariant goes to the owner immediately.
6. Brief an independent Opus reviewer with the timeline and evidence only, not the draft root cause. Compare its root cause with the draft and record the comparison in `002-review.md`.
7. Actions: each with an owner, a due milestone and a link to a plan task or ADR. A code fix starts with a regression test that reproduces the incident.
8. If a runbook was used, append its exercise to `docs/runbooks/LOG.md` and fix any gaps found.
9. Append one row to `docs/incidents/LOG.md`; status changes (Reviewed, Actions closed) are new rows. When all actions are done, record the evidence in `003-actions-closed.md`.

## Working model

The lead session plans, briefs, orchestrates and verifies. The work itself (reviewing, researching, drafting, building) is delegated: Opus agents for judgement-heavy work, Sonnet agents for research and mechanical work. Reviewers and auditors are independent and are given the material, not the lead's conclusion. The lead verifies every agent result against the files before recording it. Agent output is never treated as owner approval.

## Definition of done

- [ ] Severity and trigger recorded
- [ ] Impact and UTC timeline sourced from evidence
- [ ] Any part that describes relationships, flow, state or architecture has a Mermaid diagram (rules: `docs/README.md`, Diagrams)
- [ ] Root cause reviewed independently
- [ ] Every invariant checked
- [ ] Every action owned, due and linked; regression test for code fixes
- [ ] LOG.md row appended; runbook and incident id linked
