# Peer reviews

Review of one specific change before merge: a diff, a PR, a contract change or a doc. Skill: `/peer-review`.

## When to use

- Every PR before merge, and any contract or API change.
- A single doc change that alters behaviour or a decision.

Not for: a whole document set or codebase (use `/audit`).

## Naming

Each run is `docs/reviews/YYYYMMDD-slug/` (date the review started, lowercase kebab slug, for example `20261210-pr-42-sdmx-adapter`). Files inside are `NNN-slug.md`, numbered from `001` in the order written.

Usual files:

- `001-review.md`: scope, checks, findings, definition-of-done table and verdict.
- `002-rereview.md`: the follow-up after changes, if the verdict was not a plain approve.

## What a review checks

1. Correctness of the change against its plan task, ADR or contract.
2. Tests-first evidence: the new tests exist, fail on the base commit and pass on the head commit.
3. The non-negotiable rules in CLAUDE.md, one by one.
4. The definition of done in CLAUDE.md, one by one, with evidence.

Verdict: `approve`, `approve with changes`, or `reject`.

## Records

- Start from [TEMPLATE.md](TEMPLATE.md).
- Append one row to [LOG.md](LOG.md) per review and per verdict change. Never edit or delete a row.

## Definition of done

- [ ] Base and head SHAs recorded
- [ ] Reviewers were given the diff and the rules, not the author's summary
- [ ] Tests-first evidence recorded (command and result on base and head)
- [ ] Every rule and every definition-of-done item marked met, not met or not applicable, with evidence
- [ ] Verdict stated; each requested change has a location
- [ ] LOG.md row appended
