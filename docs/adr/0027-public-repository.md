# 0027: Public repository from the start

- Status: Accepted
- Date: 2026-12-04
- Amends: 0012, 0017

## Context and problem statement

Owner decision O9 kept the repository private until launch hardening (M11), with a visibility ADR and a fixture licence review there. The gap analysis found that rulesets, CodeQL, dependency review, secret push protection and artifact attestations are free on public repositories but need paid plans on private ones, and that community files and an OpenSSF Scorecard result only pay off in public (`research/20261204-platform-engineering-best-practices#G-24`, `research/20261204-platform-engineering-best-practices#G-25`). The project's purpose is a public showcase and a public data service (DESIGN.md section 1.1, goal 10). On 2026-12-04 the owner decided O13: the repository is public from the start, replacing O9. What must hold for the repository to be public from its first push, and what changes?

## Decision drivers

- The purpose: work visible on GitHub from day one.
- Enforced review and supply chain features at no cost (0022, 0025).
- Nothing in the repository that may not be published: secrets, personal details, or publisher content without redistribution rights (CLAUDE.md rule 12, DESIGN.md section 15).
- Capture (0017) keeps running.
- Repository settings and visibility stay under the owner's control.

## Considered options

1. Public from the start.
2. Private until launch hardening, then a visibility ADR (O9).

## Decision outcome

Chosen: option 1 (owner decision O13). The owner makes the repository public and applies its settings; agents never change visibility or settings, and verify them read-only (0022).

- From M0, community files: `LICENSE` (0021), `SECURITY.md` with private vulnerability reporting, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, issue and PR templates, `CITATION.cff`, and a README kept true at every gate.
- From M0, security features: the ruleset on `main` (0022), CodeQL, dependency review, secret scanning with push protection, and the OpenSSF Scorecard workflow with its README badge.
- PyPI publishing (Trusted Publishing, no stored token) and build provenance (0025) stay with each artefact's first release: M9 for `k2e-mcp`, M10 for images.
- A publisher's real bytes may be committed as a fixture only when its `Source` contract has a confirmed licence that permits redistribution and confirmed access terms (`research/20261204-platform-engineering-best-practices#G-01`). For every other publisher the repository holds synthetic fixtures: hand-made files built from the publisher's published schema or structure message, with made-up values and `synthetic: true` in the sidecar. Their real payloads live only in the S3 landing bucket, and `make test-private` runs the adapter tests against them with the owner's credentials, never in CI on pull requests (owner decision O24, which replaced the earlier rule that such fixtures wait for confirmed terms). RBA fixtures carry the attribution and no-endorsement notice. Tables with third-party content are not committed. The M11 licence review becomes a final re-check.
- No secrets and no personal details in the repository. Capture uses OIDC only. The User-Agent contact is the repository URL, and no email address is used; `SECURITY.md` uses GitHub private vulnerability reporting, with no mailbox (owner decision O20).

```mermaid
flowchart TB
  FIX["A fixture for a publisher"]
  LIC{"Source contract has a confirmed licence<br/>that permits redistribution, and confirmed access terms?"}
  THIRD{"Table with third-party content?"}
  REAL["Commit real bytes<br/>k2e fixtures record, headers scrubbed"]
  SYN["Commit a synthetic fixture<br/>published structure, made-up values, synthetic: true"]
  NONE["Not committed"]
  S3["Real payloads stay in the S3 landing bucket<br/>tested by make test-private"]
  FIX --> THIRD
  THIRD -->|"yes"| NONE
  THIRD -->|"no"| LIC
  LIC -->|"yes"| REAL
  LIC -->|"no"| SYN
  SYN --> S3
```
- The MCP eval model key is a repository secret, and the eval workflow never runs on pull requests from forks (0020).
- GitHub can disable scheduled workflows in a public repository after 60 days without repository activity. The capture watchdog and the CloudWatch alarm on the landing bucket detect a stopped capture (0017); the alarm runs outside GitHub, so it still fires if the watchdog workflow is disabled too.
- Change to 0012: the AWS paths it allows from GitHub (capture from M1, later Terraform) now run from a public repository. Pull requests from forks never receive AWS credentials: OIDC roles trust only this repository's `main` (`research/20261204-platform-engineering-best-practices#G-06`).
- Change to 0017: its open question, whether about 730 hourly runs a month fit the account's included Actions minutes, now concerns a public repository, where standard GitHub-hosted runners are free (to confirm in M1, `docs/PLAN.md` open item 1). The 60-day rule above is a new way for capture to stop.

Option 2 either pays for GitHub plans or does without rulesets, CodeQL, dependency review, push protection and attestations until M11. It hides the work until launch, and leaves the full-history secret scan and fixture review to the end, when fixing history is hardest.

## Consequences

Good:
- Security features and enforced review at no cost from M0, and provenance from each artefact's first release.
- Scorecard and community files show the engineering practice from the first commit.
- No visibility change, and no history clean-up, at M11.

Bad:
- Every commit is public at once and for good; a leaked secret or unlicensed fixture cannot be fully withdrawn, so the rules above hold from the first push.
- Real-payload fixtures wait for a confirmed licence; synthetic fixtures stand in and can drift from the real format, which only the owner-run `make test-private` catches.
- Pull requests from forks are untrusted input, so workflows need hardening (`research/20261204-platform-engineering-best-practices#G-07`) and the owner spends time on outside issues and PRs.
- Capture can be stopped by GitHub after 60 quiet days.
