---
name: rfc
description: Write and run review of a proposal for a larger change before a decision is made, in docs/rfcs/, covering problem, goals and non-goals, proposal, alternatives, impact on invariants and contracts, and open questions, with statuses Draft, In review, Accepted (links the ADR), Rejected, Withdrawn. Use when a change spans several packages or layers, or touches an invariant, the tri-temporal schema, a contract or the API, and the options are still open. Not for a decision that is already clear (use adr).
argument-hint: "[proposal title]"
---

# RFC

Statuses, convention and definition of done: `docs/rfcs/README.md`. Record format: `docs/rfcs/TEMPLATE.md`.

## Inputs

`$ARGUMENTS` is the proposal title or a one-line problem statement. If empty, ask one question: what change is being proposed, and what problem does it solve?

## Procedure

1. Read DESIGN.md, the related ADRs, research and audit findings. If the decision is already clear, stop and use `/adr` instead.
2. Derive a slug from the title. Run `date +%Y%m%d` and create `docs/rfcs/YYYYMMDD-slug/`. If it exists, choose a more specific slug.
3. Brief an Opus agent to draft `001-rfc.md` from the template: problem with evidence, goals, non-goals, proposal, alternatives, impact on each DESIGN.md section 6.5 invariant, on contracts (with the semver bump), on the API and MCP, on operations, cost and migration, and open questions. Status `Draft`. Append a row to `docs/rfcs/LOG.md`.
4. Set status `In review` and append a LOG.md row. Brief two or more independent Opus reviewers in parallel, each with the RFC, DESIGN.md and CLAUDE.md and one lens (for example invariants and data model, contracts and API, operability and cost). Do not share your preferred outcome. Record their comments with IDs in `002-review.md`.
5. Verify each comment against the files. Answer every comment in `003-responses.md` (accepted with the change made, or declined with a reason) and revise `001-rfc.md`.
6. The owner decides. Anything on the CLAUDE.md "Ask before" list always goes to the owner.
7. On `Accepted`: write the ADR with `/adr`, set the status to `Accepted (ADR NNNN)` and link both ways. On `Rejected` or `Withdrawn`: record the reason. The RFC file is then frozen.
8. Append a LOG.md row for every status change. Link related research, spikes and audit findings both ways.

## Working model

The lead session plans, briefs, orchestrates and verifies. The work itself (reviewing, researching, drafting, building) is delegated: Opus agents for judgement-heavy work, Sonnet agents for research and mechanical work. Reviewers and auditors are independent and are given the material, not the lead's conclusion. The lead verifies every agent result against the files before recording it. Agent output is never treated as owner approval.

## Definition of done

- [ ] Problem, goals, non-goals, proposal and alternatives written
- [ ] Any part that describes relationships, flow, state or architecture has a Mermaid diagram (rules: `docs/README.md`, Diagrams)
- [ ] Impact on every invariant and on contracts stated
- [ ] Independent review recorded; every comment answered
- [ ] Owner decision recorded; ADR linked if accepted
- [ ] LOG.md row for each status change
