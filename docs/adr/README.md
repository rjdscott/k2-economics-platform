# Architecture decision records

Each ADR records one significant decision, the options considered and the consequences. Skill: `/adr`.

## When to use

- A choice of technology, data model, interface, invariant or significant dependency (CLAUDE.md rule 9).
- A spike or RFC has reached a conclusion.
- An accepted decision needs to change: write a new ADR that supersedes or amends it.

Not for: plans, task breakdowns or reversible implementation details.

## Naming (exception to the run-directory convention)

ADRs are flat and numbered: `docs/adr/NNNN-slug.md`, four digits, next free number, MADR format. They are cited by number, so they do not use `YYYYMMDD-slug/` run directories. Numbers are never reused.

**Reserved numbers.** A work plan may reserve numbers for ADRs that parallel PRs will write, so they never collide. A reserved number counts as taken: the ADR it was reserved for uses it, and one that ends up unused stays unused. Reserved by the M0 work plan (`docs/plans/20261204-m0-foundations-and-spikes/001-plan.md`): 0028 (YAML library, PLAN M0.0), 0029 (spike S5 result), 0030 (S1), 0031 (S2), 0032 (S3), 0033 (S4), 0034 (spike S6 result, the S3 stand-in).

## Format

Every ADR has exactly this header, as bullet lines under the title `# NNNN: Title`:

- `Status:` one of the statuses below.
- `Accepted when:` only while Proposed and waiting on a spike or condition.
- `Date:` the date written, `YYYY-MM-DD`.
- `Amends: NNNN` only when it amends an earlier ADR (several joined with commas, for example `Amends: 0012, 0017`).

Then exactly five headings, in this order: Context and problem statement, Decision drivers, Considered options, Decision outcome, Consequences. The `adr-lint` pre-commit hook checks the headings and the status.

## Statuses

- `Proposed`: written, not yet accepted by the owner (for example pending a spike).
- `Accepted`: the owner has accepted it.
- `Superseded by NNNN`: replaced entirely by a later ADR.
- `Amended by NNNN`: still in force, with changes recorded in a later ADR (several ADRs joined with "and", for example `Amended by 0020 and 0023`).

An accepted ADR is not rewritten. The only edit allowed is its status line, when a later ADR supersedes or amends it. The one-off in-place reconciliations of 2026-12-04, before any code depended on the ADRs, are recorded in 0001.

## Records

- Start from [TEMPLATE.md](TEMPLATE.md).
- Append one row to [LOG.md](LOG.md) when an ADR is written and one row for every status change. Never edit or delete a row.

## Definition of done

- [ ] Number is the next free one, or the one reserved for it; file name matches `NNNN-slug.md`
- [ ] At least two real options considered, each judged against the decision drivers
- [ ] Consequences include the costs, not only the benefits
- [ ] Related ADRs, spikes, RFCs, research and audit findings linked both ways
- [ ] Superseded or amended ADRs have their status line updated
- [ ] LOG.md row appended; DESIGN.md updated if behaviour changed
