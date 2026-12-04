# Incidents

Blameless postmortems for incidents and escaped defects. Skill: `/postmortem`.

## When to use

A postmortem is required for (DESIGN.md section 11.4, `research/20261204-platform-engineering-best-practices#G-13`):

- Every `sev1` incident: `unaudited_publish`, `rebuild_mismatch`, `capture_gap`, or any correction of data already served publicly.
- Every capture gap, because the vintage is lost for good.
- Every alert that failed to fire when its condition held.
- Any single incident that consumed more than 20% of an error budget (DESIGN.md section 11.2).
- A defect found after a milestone gate passed.

It is also useful for other pipeline failures, SLO breaches, or wrong or late publishes. When unsure of the severity, use the higher one.

Not for: a routine failure that the system handled as designed, or the process review at a gate (use `/retro`).

## Blameless

Describe systems, signals and decisions, not people. Ask why the system allowed the mistake, not who made it.

## Naming

Each run is `docs/incidents/YYYYMMDD-slug/` (date the postmortem started, lowercase kebab slug, for example `20261215-cpi-late-publish`). Files inside are `NNN-slug.md`, numbered from `001` in the order written.

Usual files:

- `001-postmortem.md`: the postmortem.
- `002-review.md`: independent review of the timeline and root cause.
- `003-actions-closed.md`: evidence that each action was done.

Once the platform's `ops.incidents` table exists, the postmortem header links the incident id.

## Records

- Start from [TEMPLATE.md](TEMPLATE.md).
- Append one row to [LOG.md](LOG.md) per postmortem and per status change. Never edit or delete a row.

## Definition of done

- [ ] Severity and trigger recorded
- [ ] Impact states datasets, products, vintages and duration affected
- [ ] Timeline in UTC from logs and traces (`run_id`), not memory
- [ ] Root cause reached by five whys, reviewed independently
- [ ] Each DESIGN.md section 6.5 invariant checked: held or broken
- [ ] Every action has an owner, a due milestone and a regression test where code changes
- [ ] LOG.md row appended
