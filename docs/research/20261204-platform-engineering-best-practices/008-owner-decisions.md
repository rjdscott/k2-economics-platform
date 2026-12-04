# Owner decisions on the gap analysis, and fold-in instructions

- Date: 2026-12-04
- Practice: research
- Status: Approved by owner; fold-in complete (2026-12-04)
- Author: lead session
- Links: `006-gap-analysis.md` (gaps G-01 to G-33, bundles B1 to B8), `007-verification.md` (corrections), `docs/plans/20261204-v1-implementation-plan/001-decision-brief.md` (owner decisions O1 to O11)

## Owner decisions (2026-12-04)

- O12. All eight bundles are approved: B1, B2, B3, B4, B5, B6, B7, B8. Every gap G-01 to G-33 is adopted as proposed in `006-gap-analysis.md`, subject to the corrections and rulings below.
- O13. The repository is public from the start. This replaces O9 (visibility decided at launch hardening). The owner makes the repository public; agents never change repository visibility or settings.
- O14. The always-on raw capture (M1) includes APRA files from day one, stored and not served. APRA's access terms are recorded in its `Source` contract first (G-01).

## Consequences of O13 (lead rulings)

1. Bundle B7 moves from M11 to M0, except publishing to PyPI and build provenance on released artefacts, which stay with the first release of each artefact (M9 for `k2e-mcp`, M10 for images).
   - M0 adds: `LICENSE`, `SECURITY.md` with private vulnerability reporting, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, issue and PR templates, `CITATION.cff`, a README with purpose, status, architecture diagram and quickstart placeholder that is kept true at every gate.
   - M0 adds: branch ruleset on `main` (required checks, one CODEOWNERS approval, linear history, no force push or deletion), CodeQL, dependency review, secret scanning with push protection, OpenSSF Scorecard workflow and badge.
   - The owner applies repository settings (visibility, rulesets, security features). The plan lists them as an owner checklist with a verification step an agent can run read-only.
2. Code licence: an ADR (next free number) is written as Proposed, recommending Apache-2.0 for code, with data remaining under each publisher's terms and fixtures under per-source `ATTRIBUTION.md`. The owner accepts or changes it before the first commit is pushed to the public repository.
3. Fixture licence review moves from M11 to a precondition of committing any fixture. A fixture may be committed only when its `Source` contract has a confirmed licence that permits redistribution and confirmed access terms (G-01). RBA fixtures carry the attribution and no-endorsement notice. Tables with third-party content are not committed. The M11 task becomes a final re-check.
4. No secrets and no personal details in the public repository: the capture workflow uses OIDC only; the User-Agent contact is a project address chosen by the owner, never a personal email (open item for the owner).
5. Review enforcement (G-02) uses server-side rulesets from M0, since they are free on public repositories. Claude Code deny rules remain as defence in depth.
6. MCP eval workflow: the model API key is a repository secret; the workflow never runs on pull requests from forks.

## Corrections from verification (apply when folding in)

- G-01: record the IMF wording exactly ("prohibits bulk download of information by automated technology without explicit permission"; site-wide; silent on the API; permission through the Copyright Clearance Center or the IMF copyright contact). The OECD rate limit is unverified, so the limit is a contract value read from the OECD page by a person, not a hard-coded 60. BIS permits API use on conditions and may throttle.
- G-01 and M9: IMF stays in the scale-out proof only with written permission. Default plan: OECD, BIS and one more SDMX publisher whose terms permit automated access, chosen by a `/research` run in M0 (candidates: ECB, Eurostat). Requesting IMF permission is an owner open item.
- G-02: a pull request authored by a bot identity and approved by the owner counts as reviewed for Scorecard. GitHub does not let authors approve their own pull requests, which is why agents push as a bot identity.
- G-05: the header is `CloudFront-Viewer-Address` (IP and port; strip the port), added through an origin request policy. Keying an origin-side limiter on it is our inference, not AWS guidance, so the M10 cost-model ADR also prices an AWS WAF rate-based rule as the alternative.
- G-06: repositories created after 2026-07-15 get ID-based OIDC subject claims by default (`repo:OWNER@ID/REPO@ID:ref:...`). The trust policy is built from the subject actually issued, recorded from one dispatched run.
- G-08: test that grype reads `uv.lock` before relying on it; otherwise scan `uv export` output with `pip-audit`. Use `uv lock --check` and `uv sync --locked`; confirm flags against the pinned uv version.
- G-13: severity definitions are specific and measurable; do not attribute the phrase "metric-driven" to the source.
- G-20: the 95% latency-ratio burn-rate thresholds are our derivation from the SRE workbook method, labelled as such.
- G-21: the core OpenTelemetry Collector distribution includes the host metrics receiver (checked against v0.166.0).
- G-25, G-26: free on public repositories, so they no longer depend on plan.
- G-28: release-please owns `CHANGELOG.md` using `changelog-sections`; the `/changelog` skill checks the release pull request instead of writing the file.

## Fold-in rules

- DESIGN.md is edited first for definitions; PLAN.md for tasks and done-criteria; ADRs for decisions flagged "Needs ADR" in the gap table (G-02, G-16, G-26, G-27, G-33) plus the licence ADR. New ADRs take the next free numbers and are logged in `docs/adr/LOG.md`.
- Each adopted gap is cited where it lands as `research/20261204-platform-engineering-best-practices#G-NN`.
- The decision brief is not edited. O12 to O14 are added to PLAN.md's decision log, with O9 marked as replaced by O13.
- Nothing listed under "Deliberately not adopted" in `006-gap-analysis.md` is added.
