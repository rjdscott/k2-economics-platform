# Spikes

Timeboxed experiments that answer a technical question with running code. A spike normally ends in an ADR. Skill: `/spike`.

## When to use

- A decision depends on whether something works in practice (for example the M0 spikes S1 to S5 in `docs/PLAN.md`, which decide proposed ADRs 0003, 0004, 0008 and 0016).
- Documentation alone cannot settle a question about performance, compatibility or behaviour.

Not for: facts a primary source can confirm (use `/research`), or production code.

## Rules

- Exit criteria are runnable (a command and its expected result) and written before any code.
- Default timebox is 2 days. At the end of the timebox, stop and record the result; extending it needs owner approval.
- Throwaway code lives in top-level `spikes/YYYYMMDD-slug/`, never in `packages/`, and is never imported by production code. Production code is rewritten test-first.

## Naming

Each run is `docs/spikes/YYYYMMDD-slug/` (date the spike started, lowercase kebab slug; keep a plan id in the slug, for example `20261205-s1-iceberg-catalog`). Files inside are `NNN-slug.md`, numbered from `001` in the order written.

Usual files:

- `001-charter.md`: question, hypothesis, exit criteria, timebox, out of scope.
- `002-results.md`: pass or fail per criterion with evidence, and the recommendation.

## Records

- Start from [TEMPLATE.md](TEMPLATE.md).
- Append one row to [LOG.md](LOG.md) per spike and per status change. Never edit or delete a row.

## Definition of done

- [ ] Charter with runnable exit criteria recorded before the first line of spike code
- [ ] Each criterion marked pass or fail with command output as evidence
- [ ] Timebox respected, or the extension approved by the owner
- [ ] Code only under `spikes/YYYYMMDD-slug/`
- [ ] Recommendation recorded and the ADR it feeds is written or updated
- [ ] LOG.md row appended
