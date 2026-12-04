---
name: runbook
description: Write or exercise an operational runbook in docs/runbooks/ (trigger, preconditions, numbered steps each with the exact command and expected result, verification, rollback or forward-fix, escalation). Exercising follows the steps on the local stack, fixes what is wrong, updates the "Last exercised" date and appends to LOG.md. Use for the known operational events in DESIGN.md section 11.4, such as source drift, a blocked vintage, a correction after a parser fix or a capture gap. Not for analysing an incident (use postmortem).
argument-hint: "write [topic] | exercise [NNN]"
---

# Runbook

Runbooks are the stated exception to dated run directories: evergreen files `docs/runbooks/NNN-slug.md`, each with a "Last exercised" date, and every exercise logged in `docs/runbooks/LOG.md`. Convention and definition of done: `docs/runbooks/README.md`. Record format: `docs/runbooks/TEMPLATE.md`.

## Inputs

`$ARGUMENTS` is `write [topic]` or `exercise [NNN]`. If empty, ask one question: write a new runbook or exercise an existing one, and which?

## Procedure: write

1. Check `docs/runbooks/` for a runbook on the topic. If one exists, update it instead.
2. Next free number: the highest `NNN` in `docs/runbooks/`, plus one. Derive a slug. Create `docs/runbooks/NNN-slug.md` from the template with "Last exercised: never".
3. Brief an Opus agent with DESIGN.md (section 11.4 and the sections for the affected components), the CLI help (`uv run k2e --help`, once the CLI exists), compose files and alert rules. It drafts trigger, preconditions, steps with exact commands and expected results, verification, rollback or forward-fix, and escalation.
4. Verify every command exists in the repo (help output or source). No invented commands or flags.
5. Append a row to `docs/runbooks/LOG.md` with event `written`, then exercise it.

## Procedure: exercise

1. Use the local stack only. Never run a runbook against AWS or shared resources without owner approval.
2. Brief a Sonnet agent with the runbook text and nothing else, so it proves the runbook can be followed cold. It runs each step as written and records expected versus actual.
3. Check its transcript against the system state yourself.
4. Where reality differs, fix the runbook in the same change. Set "Last exercised" to today (`date +%F`) and the outcome.
5. Append a row to `docs/runbooks/LOG.md` with event `exercised`, the outcome (pass, pass after fixes, fail) and links to the commit and any incident.

## Working model

The lead session plans, briefs, orchestrates and verifies. The work itself (reviewing, researching, drafting, building) is delegated: Opus agents for judgement-heavy work, Sonnet agents for research and mechanical work. Reviewers and auditors are independent and are given the material, not the lead's conclusion. The lead verifies every agent result against the files before recording it. Agent output is never treated as owner approval.

## Definition of done

- [ ] Every step has an exact, verified command and an expected result
- [ ] Verification, rollback or forward-fix, and escalation written
- [ ] Any part that describes relationships, flow, state or architecture has a Mermaid diagram (rules: `docs/README.md`, Diagrams)
- [ ] Exercised end to end; "Last exercised" current
- [ ] LOG.md row appended for each write and exercise
- [ ] Linked from the alerts, incidents and ADRs it relates to
