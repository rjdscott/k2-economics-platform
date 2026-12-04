# Audits

Adversarial audits of a document set, a design or code against stated rules (CLAUDE.md, DESIGN.md invariants, ADRs). Skill: `/audit`.

## When to use

- Before a milestone that builds on a document set or design.
- When a body of existing code or docs needs checking against the rules as a whole.

Not for: a single change before merge (use `/peer-review`), or a factual question about the outside world (use `/research`).

## Naming

Each run is `docs/audits/YYYYMMDD-slug/` (date the run started, lowercase kebab slug). Files inside are `NNN-slug.md`, numbered from `001` in the order written.

Usual files:

- `001-scope.md`: material with paths and commit SHA, rules audited against, reviewer lenses and the brief each reviewer got.
- `002-findings.md`: merged findings from all reviewers.
- `003-resolutions.md`: every finding mapped to an outcome.

## Findings and resolutions

Each finding has an ID unique within the run (`F-001`), cited elsewhere as `audits/YYYYMMDD-slug#F-001`, plus severity (`blocker`, `major`, `minor`), location, problem, failure scenario and proposed fix.

Each resolution is one of: `accepted` (with the commit, ADR or plan task that makes the change), `rejected` (with the reason), or `deferred` (with owner and milestone). No finding is left unmapped.

## Records

- Start from [TEMPLATE.md](TEMPLATE.md).
- Append one row to [LOG.md](LOG.md) per run and per status change. Never edit or delete a row.

## Definition of done

- [ ] Scope names the exact material (paths and SHA) and the rules
- [ ] Reviewers were independent and briefed with material, not conclusions
- [ ] Every finding verified against the files before it was recorded
- [ ] Every finding has a resolution; no blocker is deferred without owner sign-off
- [ ] Accepted findings link the change that resolves them, and that change links back
- [ ] LOG.md row appended
