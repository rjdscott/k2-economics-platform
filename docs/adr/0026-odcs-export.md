# 0026: ODCS export of contracts

- Status: Accepted
- Date: 2026-12-04
- Amends: 0006

## Context and problem statement

0006 chose our own contract format over the Open Data Contract Standard (ODCS) and said an ODCS export could be generated later if consumers asked for it. ODCS v3.2.0, released 2026-09-08, is current and requires only `apiVersion`, `kind`, `id` and `version`; it has quality rule types and an SLA vocabulary including `latency` and `frequency`. The Data Contract Specification is deprecated after 2026, which leaves ODCS as the open standard tools read. "ODCS compatible" has no conformance programme that we found, so validity against the published JSON Schema is the claim that can be checked (`research/20261204-platform-engineering-best-practices#G-33`). How do we offer our contracts in ODCS without authoring in it?

## Decision drivers

- Contracts stay the single source of truth; everything else is generated (CLAUDE.md rule 1, 0006).
- Tools that read ODCS can use our contracts without custom code.
- Only claims that CI can check.
- Low cost: one more compiler output, no new runtime component.

## Considered options

1. No export (0006 as written).
2. A generated ODCS export from our contracts, validated against the pinned ODCS JSON Schema.
3. Author contracts in ODCS, with custom extensions for what it lacks.

## Decision outcome

Chosen: option 2, because it gives interoperability at the cost of one generator, while our format keeps what ODCS cannot express.

- `k2e contracts build` also writes `build/odcs/{id}.odcs.yaml` for every `Dataset` and `Product` contract (DESIGN.md section 5.6). Generated, never hand-edited.
- Mapping: the schema from key dimensions, attributes and the value column; quality checks as ODCS `library` rules where one fits and `custom` rules otherwise; the SLA as `latency` and `frequency`; temporal fields (valid, vintage and system time, vintage precision and origin) under custom properties, since ODCS has no temporal vocabulary.
- CI validates every export against the ODCS v3.2.0 JSON Schema, pinned to that release; an invalid export fails the build. Moving to a later ODCS release is a deliberate change with its own PR.
- The catalog links each export from its dataset or product page (DESIGN.md section 10.4).
- The claim, wherever it is made, is "validates against ODCS v3.2.0", never "compliant".
- Lands in M8, with the catalog.
- Authoring in ODCS stays rejected, for the reasons in 0006.

Option 1 leaves ODCS tools unable to read our contracts. Option 3 would put archetype ingest, vintages, completeness scope, calendars and product alignment into custom extensions that no ODCS tool understands, and give up the compiler checks in 0006.

## Consequences

Good:
- Interoperability with ODCS tools at the cost of one generator and one schema check.
- The claim is narrow and checkable.

Bad:
- One more generated output whose mapping must be tested and kept in step with both our format and ODCS.
- Our richest semantics (temporal fields, alignment) appear only as custom properties, which ODCS tools pass through without understanding.
- Upgrading ODCS means a new pinned schema and a review of the mapping.
