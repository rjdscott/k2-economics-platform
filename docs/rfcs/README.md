# RFCs

Proposals for a larger change, written and reviewed before a decision is made. An accepted RFC is recorded as an ADR. Skill: `/rfc`.

## When to use

- A change spans several packages or layers, or touches an invariant, the tri-temporal schema, a contract or the API.
- The options are open and need review before anyone builds.

Not for: a decision that is already clear (write the ADR directly with `/adr`), or an experiment (use `/spike`).

## Statuses

`Draft`, `In review`, `Accepted` (links the ADR), `Rejected`, `Withdrawn`. The owner decides acceptance. Once Accepted, Rejected or Withdrawn, the RFC file is frozen.

## Naming

Each run is `docs/rfcs/YYYYMMDD-slug/` (date the RFC was started, lowercase kebab slug). Files inside are `NNN-slug.md`, numbered from `001` in the order written.

Usual files:

- `001-rfc.md`: the proposal, revised in place while Draft or In review.
- `002-review.md`: independent review comments.
- `003-responses.md`: the author's response to each comment and the resulting changes.

## Records

- Start from [TEMPLATE.md](TEMPLATE.md).
- Append one row to [LOG.md](LOG.md) when the RFC is opened and one row per status change. Never edit or delete a row.

## Definition of done

- [ ] Problem, goals, non-goals, proposal and at least one real alternative written
- [ ] Impact on each DESIGN.md section 6.5 invariant and on contracts (with semver bump) stated
- [ ] Independent review recorded and every comment answered
- [ ] Open questions resolved or carried into the ADR
- [ ] Final status recorded; if Accepted, the ADR is linked both ways
- [ ] LOG.md rows appended for each status change
