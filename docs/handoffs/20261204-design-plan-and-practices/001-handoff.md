# Handoff: design review, v1 plan, practices scaffold and best-practice fold-in

- Date: 2026-12-04
- Practice: handoff
- Status: Final
- Author: lead session; agents used: Opus (audit, document rewrites, reconciliation, fold-in), Sonnet (research)
- Links: [PLAN.md](../../PLAN.md), [DESIGN.md](../../DESIGN.md), [decision brief](../../plans/20261204-v1-implementation-plan/001-decision-brief.md), [audit](../../audits/20261204-design-docs/), [research: publisher facts](../../research/20261204-publisher-and-tooling-facts/), [research: best practices](../../research/20261204-platform-engineering-best-practices/)

## Done

- Adversarial audit of the v0.1 documents: 75 findings (10 blockers, 44 major, 21 minor), each with a resolution. Evidence: `docs/audits/20261204-design-docs/003-resolutions.md`; one still open (D25, tracked in PLAN V1.2).
- DESIGN.md rewritten to Draft v0.4 with 16 Mermaid diagrams. Evidence: `grep -n "Draft v0.4" docs/DESIGN.md`.
- PLAN.md written: milestones M0 to M11 and v1.1 with test-first tasks and checkable done-criteria (546 lines). Current milestone marker: M0.
- ADRs 0001 to 0027 in MADR form, logged in `docs/adr/LOG.md`. Proposed: 0003, 0004, 0008, 0016 (each waits on an M0 spike).
- Owner kick-off decisions O15 to O26 recorded and folded in. Evidence: `docs/plans/20261204-v1-implementation-plan/002-owner-decisions-kickoff.md`; PLAN decision log.
- Mermaid diagrams added to DESIGN, PLAN, 21 ADRs and the practices index (41 blocks; all parsed and rendered locally with mermaid 11; not yet checked in GitHub's renderer).
- Practices scaffold: 13 skills in `.claude/skills/`, 12 record directories under `docs/` each with README, TEMPLATE and LOG, and the root `CHANGELOG.md`.
- Best-practice research: 215 claims, 33 gaps (G-01 to G-33), all approved by the owner and folded in. Evidence: every gap id is cited in DESIGN, PLAN or an ADR (checked with grep); `docs/research/LOG.md`.
- Lead checks after the fold-in: no dashes in our own text (one en-dash remains inside a verbatim AWS quote in research 007), no week numbers, `vintage_to` and `system_to` appear only as derived, ADR statuses match the LOG.

## Working tree

- Branch: `main` / Head SHA: none (no commits yet)
- Uncommitted: none
- Untracked: `.claude/`, `CHANGELOG.md`, `CLAUDE.md`, `docs/` (everything; nothing is committed)
- Stashes and running services: none

## Next

1. Run `/work-plan` for M0, then build the M0 tasks that need nothing from the owner, each on a branch with a pull request (O17).
2. Owner: apply the repository settings checklist (PLAN M0.3c) when it exists; create the bot identity by M11 at the latest (O19).
3. Unverified, to confirm during M0 and M1: that Actions minutes are free on public repositories, the `autorelease: pending` label the changelog skill reads, the OECD rate limit (a person reads it from the OECD page), and that GitHub renders every Mermaid block.

## Open questions for the owner

- PLAN.md section 7, items still open: 1, 2, 3 (M10), 6 (alert channel), 7, 9 (bot identity), 12 (restore drill, M10).
- DESIGN names no trace backend and no Alertmanager in the `up-obs` profile; both are decided in the M7 work plan.

## Gotchas

- Decision-brief ids (A1 to A18) clash with audit finding ids; cite them as "brief A6" and as the audit file path plus id.
- Parallel document writers drift on names; one reconciliation pass with a fixed authority order (brief and rulings, then DESIGN for names, PLAN for milestones, ADRs) is needed after any parallel rewrite.
- Two audit rows (A14, A22) still describe the old plan (visibility decided in M11, IMF fixtures in M0). Audits are append-only; O13 and research 008 supersede them.
- M2.12b is a conditional task defined inline in M2.12, not as its own numbered task.
