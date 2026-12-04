# Runbooks

Operational procedures that someone can follow under pressure without prior context. Skill: `/runbook`.

## When to use

- Writing a procedure for a known operational event (DESIGN.md section 11.4 lists source drift, blocked vintage, correction (parser fix, conformance fix or wrong vintage time), capture gap, landing restore, restore drill and adding a source). Published data is never rolled back, so no runbook does that.
- Exercising an existing runbook to prove it still works, or after an incident used it.

Not for: one-off investigations (use `/postmortem` after an incident) or design decisions (use `/adr`).

## Naming (exception to the run-directory convention)

Runbooks are evergreen documents, not runs: `docs/runbooks/NNN-slug.md`, three digits, next free number. Each has a "Last exercised" date in its header. Every write, update and exercise is a row in [LOG.md](LOG.md).

## What a runbook contains

Trigger, preconditions, numbered steps (each with the exact command and its expected result), verification, rollback or forward-fix, and escalation.

## Exercising a runbook

Run every step as written on the local stack, never against AWS without owner approval. The monthly scheduled restore drill (`restore-drill.yml`, DESIGN.md section 14) is decided at M10 with the cost model (owner decision O21, `docs/PLAN.md` open item 12); it runs in its isolated environment only if the owner approves it then. The read-only Terraform plan role on pull requests already has standing approval (O21). Where reality differs from the text, fix the runbook in the same change. Update "Last exercised" and append a LOG.md row with the outcome.

## Records

- Start from [TEMPLATE.md](TEMPLATE.md).
- Append one row to [LOG.md](LOG.md) per write, update and exercise. Never edit or delete a row.

## Definition of done

- [ ] Every step has an exact command and an expected result
- [ ] Verification proves the system is healthy, not only that commands ran
- [ ] Rollback or forward-fix and escalation are written
- [ ] Exercised end to end at least once; "Last exercised" is current
- [ ] LOG.md row appended
