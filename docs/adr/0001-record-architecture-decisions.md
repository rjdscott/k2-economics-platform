# 0001: Record architecture decisions

- Status: Accepted
- Date: 2026-12-04

## Context and problem statement

The platform makes decisions with long-lived trade-offs: storage model, write path, orchestration, interfaces. Contributors, including Claude Code sessions, need to know what was decided, why, and which parts are still unproven. How do we record that?

## Decision drivers

- Decisions are reviewed in the same PR as the code they shape.
- A reader can tell a settled decision from one that waits on a spike.
- Low overhead per decision.

## Considered options

1. Decisions recorded only in DESIGN.md.
2. A wiki or issue tracker outside the repo.
3. MADR files in the repo.

## Decision outcome

Chosen: option 3, MADR files at `docs/adr/NNNN-slug.md`, in the format of `docs/adr/README.md`. DESIGN.md describes the current system; ADRs record why it is that way. DESIGN.md section 4 names the ADR for each technology row.

- Every ADR uses the headings Context and problem statement, Decision drivers, Considered options, Decision outcome, Consequences.
- The status line holds exactly one of: `Proposed`, `Accepted`, `Superseded by NNNN`, `Amended by NNNN`. An amended ADR is still in force, as changed by the amending ADR.
- A Proposed ADR that waits on a spike has an `Accepted when:` header line naming the spike, and states the exit criteria. If the spike passes, the status becomes Accepted. If it fails, the ADR is revised before anything is built on it.
- Spike results (S1 to S5, milestone M0 in `docs/PLAN.md`) are recorded as new ADRs that take the next free number.
- An amending ADR states what it changes. The amended ADR keeps its number and names the amendment in its status line.
- ADRs 0001 to 0012 were rewritten in place on 2026-12-04 after a design review, and ADRs 0001 to 0020 were reconciled in place with DESIGN.md v0.2 and then v0.3 the same day, before any code depended on them (the v0.3 pass edited the bodies of 0003, 0006, 0007, 0009, 0011, 0013 and 0017). A last in-place pass the same day, for DESIGN.md v0.4, applied owner decisions O15 to O25 (`docs/plans/20261204-v1-implementation-plan/002-owner-decisions-kickoff.md`): it accepted 0021, added the interim-state note to 0022, edited the bodies of 0007 and 0027, and added Mermaid diagrams that restate the decision under Decision outcome in several ADRs (O25). The four decision changes each have a row in `LOG.md`; the diagrams change no decision and have no row. From now on an Accepted ADR changes only in its status line; a changed decision gets a new ADR.

Option 1 loses the reasoning and the rejected options. Option 2 separates decisions from the code review that should check them.

## Consequences

Good:
- Decisions, and which of them are still unproven, are visible in PRs.
- Spike outcomes become decision records instead of chat history.

Bad:
- Overhead per decision, accepted as part of the quality bar.
- DESIGN.md and the ADRs can drift; a PR that changes one checks the other.
