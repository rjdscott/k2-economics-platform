# Retrospectives

Review of how a milestone went, held at each milestone gate, ending in concrete changes to process, skills or CLAUDE.md. Skill: `/retro`.

## When to use

- After every milestone gate, pass or fail.
- After an incident that exposed a process gap, if no postmortem action already covers it.

Not for: a single incident (use `/postmortem`) or the gate check itself (use `/gate`).

## Naming

Each run is `docs/retros/YYYYMMDD-slug/` (date the retro started, lowercase kebab slug with the milestone, for example `20261211-m1`). Files inside are `NNN-slug.md`, numbered from `001` in the order written.

Usual files:

- `001-facts.md`: measured facts for the milestone window.
- `002-retro.md`: what worked, what did not, and the actions.

## Measured facts

At least: PRs merged, rework (fix commits and reverts against work in the same milestone, reopened review or audit findings), escaped defects (incidents and bugs found after the gate), planned versus actual duration, and the status of the previous retro's actions.

## Records

- Start from [TEMPLATE.md](TEMPLATE.md).
- Append one row to [LOG.md](LOG.md) per retro and per status change. Never edit or delete a row.

## Definition of done

- [ ] Facts measured with the command or record that produced each
- [ ] Previous retro's actions checked: done, dropped with reason, or carried
- [ ] Each action is concrete, has an owner and a due milestone
- [ ] Proposed changes to CLAUDE.md or skills written as diffs for the owner
- [ ] LOG.md row appended
