---
name: audit
description: Adversarial audit of a document set, a design or a body of code against stated rules (CLAUDE.md, DESIGN.md invariants, ADRs), using independent reviewers, with findings and a resolution for every finding recorded in docs/audits/. Use before building on a design, or when existing docs or code need checking as a whole. Not for a single change before merge (use peer-review) or facts about the outside world (use research).
argument-hint: "[material to audit] [optional: rules to audit against]"
---

# Audit

Convention, finding format and definition of done: `docs/audits/README.md`. Record format: `docs/audits/TEMPLATE.md`.

## Inputs

`$ARGUMENTS` names the material (paths, a directory or a document set) and optionally the rules. If empty, ask one question: what material, and against which rules?

## Procedure

1. Read CLAUDE.md, the material and `docs/audits/README.md`. Fix the scope: exact paths, the commit SHA (`git rev-parse HEAD`), the rules, what is out of scope.
2. Derive a short lowercase kebab slug from the material. Run `date +%Y%m%d` and create `docs/audits/YYYYMMDD-slug/`. If it already exists, choose a more specific slug; never write into another run.
3. Write `001-scope.md` from the template's Scope section: material, rules, reviewer lenses and the exact brief each reviewer will get.
4. Brief independent Opus reviewers in parallel, one per lens (for example correctness and consistency, invariants and temporal logic, security and supply chain, operability). Each gets the material and the rules only, not your view or other reviewers' output. Each returns findings with severity, location, problem, failure scenario and proposed fix.
5. Verify every finding against the files. Drop any that do not hold and say why in the findings file. Merge duplicates. Assign IDs `F-001` upward.
6. Write `002-findings.md`: the findings table and a count by severity.
7. Resolve every finding in `003-resolutions.md`: `accepted` with the change, `rejected` with the reason, or `deferred` with owner and milestone. Resolutions that change an invariant, the tri-temporal schema, or make a breaking contract or API change go to the owner first. A blocker is deferred only with owner sign-off.
8. Cross-link: each accepted finding links the commit, ADR or plan task that resolves it, and that record cites `audits/YYYYMMDD-slug#F-NNN`.
9. Append one row to `docs/audits/LOG.md` (date, run directory, title, outcome, links). A later status change is a new row.

## Working model

The lead session plans, briefs, orchestrates and verifies. The work itself (reviewing, researching, drafting, building) is delegated: Opus agents for judgement-heavy work, Sonnet agents for research and mechanical work. Reviewers and auditors are independent and are given the material, not the lead's conclusion. The lead verifies every agent result against the files before recording it. Agent output is never treated as owner approval.

## Definition of done

- [ ] Scope names exact paths, SHA and rules
- [ ] Reviewers briefed with material, not conclusions
- [ ] Every finding verified against the files
- [ ] Any part that describes relationships, flow, state or architecture has a Mermaid diagram (rules: `docs/README.md`, Diagrams)
- [ ] Every finding resolved; no unmapped IDs
- [ ] Accepted findings linked to their resolving change, both ways
- [ ] LOG.md row appended
