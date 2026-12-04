---
name: adr
description: Record an architecture decision as a numbered MADR file in docs/adr/. Use when a significant choice of technology, data model, interface, invariant or dependency is made or changed, when a spike or RFC concludes, or when an accepted ADR must be superseded or amended. Not for task plans (use work-plan) or proposals that still need review before anyone decides (use rfc).
argument-hint: "[decision title] or [supersede NNNN title] or [amend NNNN title]"
---

# ADR

Record one decision in MADR format. Convention, statuses and definition of done: `docs/adr/README.md`. Record format: `docs/adr/TEMPLATE.md`. ADRs are the stated exception to dated run directories: they stay flat and numbered (`docs/adr/NNNN-slug.md`) because they are cited by number.

## Inputs

`$ARGUMENTS` is the decision title, optionally prefixed with `supersede NNNN` or `amend NNNN`. If empty, ask one question: what decision is being recorded?

## Procedure

1. Read `docs/adr/README.md`, `docs/adr/LOG.md`, every ADR on the same topic and the DESIGN.md sections it touches. If an existing ADR already covers the decision, amend or supersede it rather than writing a duplicate.
2. If the decision is on the CLAUDE.md "Ask before" list (tri-temporal schema, an invariant, a breaking contract or API change, compose infrastructure, AWS), get the owner's direction before drafting.
3. Find the next free number: the highest `NNNN` in `ls docs/adr/` and in LOG.md, plus one. Derive a short lowercase kebab slug from the title. Create `docs/adr/NNNN-slug.md` from `docs/adr/TEMPLATE.md` with status `Proposed` and today's date (`date +%F`).
4. Brief an Opus agent to draft context, decision drivers, at least two real options and the consequences, from the sources (spike results, research claims, the RFC, audit findings). Costs belong in Consequences alongside benefits.
5. Brief a second, independent Opus agent with the draft, DESIGN.md and CLAUDE.md to challenge it: missing options, drivers not addressed, invariants at risk. Do not tell it which option you favour. Resolve every point in the ADR.
6. When superseding or amending, change only the status line of the older ADR to `Superseded by NNNN` or `Amended by NNNN`, and give the new ADR an `Amends: NNNN` header line when it amends. That is the only edit allowed to an accepted ADR.
7. Set status `Accepted` only on explicit owner acceptance.
8. Append one row to `docs/adr/LOG.md`. Every later status change is a new row; never edit a row.
9. Cross-link both ways: the spike, RFC, research claim or audit finding that led here, and any ADR superseded or amended. Update DESIGN.md if behaviour changed.

## Working model

The lead session plans, briefs, orchestrates and verifies. The work itself (reviewing, researching, drafting, building) is delegated: Opus agents for judgement-heavy work, Sonnet agents for research and mechanical work. Reviewers and auditors are independent and are given the material, not the lead's conclusion. The lead verifies every agent result against the files before recording it. Agent output is never treated as owner approval.

## Definition of done

- [ ] Next free number used; file is `docs/adr/NNNN-slug.md`
- [ ] Two or more real options judged against the drivers
- [ ] Independent challenge recorded and resolved
- [ ] Header and the five headings match `docs/adr/README.md` (`adr-lint` passes)
- [ ] Any part that describes relationships, flow, state or architecture has a Mermaid diagram (rules: `docs/README.md`, Diagrams)
- [ ] Older ADR status line updated if superseded or amended
- [ ] LOG.md row appended; related records linked both ways
- [ ] Status is `Proposed` unless the owner accepted it
