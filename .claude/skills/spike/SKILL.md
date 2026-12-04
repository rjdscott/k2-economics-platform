---
name: spike
description: Run a timeboxed experiment (default 2 days) that answers a technical question with throwaway code, using runnable exit criteria written before starting, and record pass or fail per criterion in docs/spikes/. Use when a decision depends on whether something works in practice (performance, compatibility, behaviour), such as the M0 spikes behind proposed ADRs. Not for facts a primary source can settle (use research) or production code.
argument-hint: "[question or plan spike id, for example S1]"
---

# Spike

Rules, convention and definition of done: `docs/spikes/README.md`. Record format: `docs/spikes/TEMPLATE.md`.

## Inputs

`$ARGUMENTS` is the question, or a spike id from `docs/PLAN.md` (for example `S1`). If empty, ask one question: what question must the spike answer, and which decision waits on it?

## Procedure

1. Read the source of the question (plan task, the proposed ADR waiting on it, related research).
2. Derive a slug, keeping any plan id (for example `s1-iceberg-catalog`). Run `date +%Y%m%d` and create `docs/spikes/YYYYMMDD-slug/`. If it exists, choose a more specific slug.
3. Before any code, write `001-charter.md` from the template: question, hypothesis, timebox with an end date (default 2 days), out of scope, and exit criteria that are each a command and an expected result.
4. Brief an independent Opus agent with the charter and the ADR it feeds, asking whether the criteria are runnable and would actually decide the question. Tighten the charter, then append a `Chartered` row to `docs/spikes/LOG.md`.
5. Brief build agents (Opus for design-heavy work, Sonnet for setup) to work only in top-level `spikes/YYYYMMDD-slug/`, with a README there on how to run it. Never in `packages/`; nothing in `packages/` may import it; no dependency enters the main lockfile.
6. Run every exit-criterion command yourself and capture the output and commit SHA.
7. At the end of the timebox, stop. Unmet or unrun criteria are `fail`. An extension needs owner approval and a new LOG.md row.
8. Write `002-results.md`: pass or fail per criterion with evidence, and a recommendation.
9. Record the outcome in a new result ADR with the next free number, using `/adr` (it stays `Proposed` until the owner accepts), and link it from the Proposed ADR the spike decides. Link the ADR and spike both ways.
10. Append a `Pass` or `Fail` row to `docs/spikes/LOG.md` with the ADR link.

## Working model

The lead session plans, briefs, orchestrates and verifies. The work itself (reviewing, researching, drafting, building) is delegated: Opus agents for judgement-heavy work, Sonnet agents for research and mechanical work. Reviewers and auditors are independent and are given the material, not the lead's conclusion. The lead verifies every agent result against the files before recording it. Agent output is never treated as owner approval.

## Definition of done

- [ ] Charter with runnable exit criteria written before any code
- [ ] Any part that describes relationships, flow, state or architecture has a Mermaid diagram (rules: `docs/README.md`, Diagrams)
- [ ] Code only under `spikes/YYYYMMDD-slug/`
- [ ] Every criterion pass or fail, with output as evidence
- [ ] Timebox respected or extension approved
- [ ] ADR written or updated and linked
- [ ] LOG.md rows appended
