---
name: research
description: Answer a factual question from primary sources (publisher docs and APIs, official tool docs, release notes, specifications) and record every claim with a status (confirmed, wrong, partly, unconfirmed), source URL and access date in docs/research/, ending with design-impacting findings. Use when a design, ADR or plan depends on a fact about a publisher, licence, API or tool. Never answer from memory. Not for experiments that need running code (use spike) or checking our docs against our rules (use audit).
argument-hint: "[question to answer]"
---

# Research

Rules, convention and definition of done: `docs/research/README.md`. Record format: `docs/research/TEMPLATE.md`.

## Inputs

`$ARGUMENTS` is the question. If empty, ask one question: what fact needs checking, and what decision depends on it?

## Procedure

1. Restate the question and break it into claims to check. For each, note why it matters and where it is asserted (DESIGN.md section, ADR, plan task).
2. Derive a slug from the question. Run `date +%Y%m%d` and create `docs/research/YYYYMMDD-slug/`. If it exists, choose a more specific slug. For more than a few claims, write `001-questions.md` first.
3. Brief Sonnet agents in parallel, one per topic, with the claims and these rules:
   - Primary sources only. A claim without one is `unconfirmed`. Never answer from memory.
   - Record status, source URL, access date (`date +%F`) and a short quote or observation for every claim.
   - Outbound requests carry no personal or project-identifying details: generic client names, no repo, owner or project names in queries or headers.
   - Documentation pages are read with the fetch tool's own client identity or a plain generic client name, never one that imitates a browser, and with no project or personal details. Research never calls publisher data, API or structure endpoints: only `k2e land` calls them, with its identified User-Agent, after the terms are confirmed.
4. Verify: re-open the source for every design-impacting claim and a sample of the rest. Correct or downgrade to `unconfirmed` any claim that does not hold.
5. Write the findings file (`002-findings.md`, or `001-findings.md` for a one-file run) from the template: the claims table, design-impacting findings with the DESIGN.md section or ADR each affects and the follow-up, and what was not checked.
6. Cross-link: each design-impacting finding links the ADR, plan task, contract change or audit finding that acts on it, once that record exists; those records cite `research/YYYYMMDD-slug#C-NNN`.
7. Append one row to `docs/research/LOG.md` (date, run directory, title, outcome, links). A later status change is a new row.

## Working model

The lead session plans, briefs, orchestrates and verifies. The work itself (reviewing, researching, drafting, building) is delegated: Opus agents for judgement-heavy work, Sonnet agents for research and mechanical work. Reviewers and auditors are independent and are given the material, not the lead's conclusion. The lead verifies every agent result against the files before recording it. Agent output is never treated as owner approval.

## Definition of done

- [ ] Every claim has status, URL, access date and evidence
- [ ] Design-impacting claims re-checked by the lead against the source
- [ ] Design-impacting findings listed with affected section and follow-up
- [ ] No personal or project-identifying details sent outbound
- [ ] LOG.md row appended; related records linked
