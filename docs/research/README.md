# Research

Answers to factual questions from primary sources: publisher documentation and APIs, official tool documentation, release notes, specifications. Skill: `/research`.

## When to use

- A design or plan depends on a fact about the outside world (a publisher's API, a licence, a tool's capability or version).
- A claim in DESIGN.md, an ADR or a plan has not been checked against its source.

Not for: experiments that need running code (use `/spike`), or checking our own docs against our rules (use `/audit`).

## Rules

- Never answer from memory. A claim without a primary source is `unconfirmed`.
- Every claim has a status (`confirmed`, `wrong`, `partly`, `unconfirmed`), a source URL and an access date.
- Outbound requests carry no personal or project-identifying details: generic client names, no repo names, no owner details.
- Documentation pages are read with the fetch tool's own client identity or a plain generic client name, never one that imitates a browser, and with no project or personal details. Research never calls publisher data, API or structure endpoints: only `k2e land` calls them, with its identified User-Agent, after the terms are confirmed.

## Naming

Each run is `docs/research/YYYYMMDD-slug/` (date the research started, lowercase kebab slug). Files inside are `NNN-slug.md`, numbered from `001` in the order written.

Usual files:

- `001-questions.md`: the question, the claims to check and why each matters. Optional when the question is small.
- `002-findings.md`: one row per claim, then design-impacting findings. A one-file run puts both in `001-findings.md`.

## Records

- Start from [TEMPLATE.md](TEMPLATE.md).
- Append one row to [LOG.md](LOG.md) per run and per status change. Never edit or delete a row.

## Definition of done

- [ ] Every claim has status, source URL, access date and a short quote or observation
- [ ] Design-impacting claims spot-checked by the lead against the source
- [ ] Design-impacting findings listed, each with the DESIGN.md section or ADR it affects and the follow-up (ADR, plan task, contract change)
- [ ] No personal or project-identifying details sent outbound
- [ ] LOG.md row appended
