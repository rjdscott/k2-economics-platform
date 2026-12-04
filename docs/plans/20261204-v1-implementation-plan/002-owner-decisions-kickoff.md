# Owner decisions at kick-off

- Date: 2026-12-04
- Practice: work-plan
- Status: Approved by owner
- Author: lead session
- Links: [001-decision-brief.md](001-decision-brief.md) (O1 to O11), [research 008](../../research/20261204-platform-engineering-best-practices/008-owner-decisions.md) (O12 to O14), [PLAN.md](../../PLAN.md) section 7

## Decisions

- O15. Code licence is Apache-2.0. ADR 0021 becomes Accepted. Closes PLAN open item 11.
- O16. First commit: one root commit of the documents on `main`, pushed to `origin`. Every later change goes through a branch and a pull request.
- O17. Development authority: agents create feature branches, commit, push branches and open pull requests. The owner reviews and merges every pull request. Agents never merge, never push to `main` after the root commit, and never change repository settings or visibility.
- O18. Targets accepted: OpenSSF Scorecard 7.0 or more with zero high CodeQL alerts; platform RTO 4 hours; 120 API requests a minute per IP; 10,000 cells per `/revisions` page; 30 days of snapshot retention. Closes PLAN open item 13.
- O19. Bot identity is deferred. Until it exists, agents push as the owner's account. GitHub does not let an author approve their own pull request, so the required-approval rule stays off until the bot exists; all other ruleset rules (required checks, linear history, no force push, no deletion) apply from M0. Creating the bot (GitHub App recommended) and turning on required approval is a done-criterion of M11 at the latest, and stays PLAN open item 9. ADR 0022 records this interim state.
- O20. Contact: the publisher-facing User-Agent carries the repository URL and no email address. `SECURITY.md` uses GitHub private vulnerability reporting. No mailbox. Closes the contact-address part of PLAN open item 6 (the alert delivery channel stays open).
- O21. Standing AWS approval is granted for the read-only Terraform plan role on pull requests. The monthly scheduled restore drill is decided at M10 with the cost model. Narrows PLAN open item 12 to the drill.
- O22. AWS budget hard stop is decided in the M10.1 cost-model ADR with real prices. PLAN open item 3 stays open until M10.
- O23. The IMF is out of v1 scope. M9 proves scale-out with OECD, BIS and one of ECB or Eurostat, chosen by a `/research` run. Closes PLAN open item 10. The IMF may return after v1 with recorded written permission.
- O24. Fixtures: a publisher's real bytes are committed only when its `Source` contract has a confirmed licence that permits redistribution (ABS, RBA). For every other publisher the repository holds synthetic fixtures: hand-made files with the publisher's real structure and made-up values, marked `synthetic: true` in the sidecar. Real payloads for those publishers live only in the S3 landing bucket. `make test-private` (owner credentials, never in CI on pull requests) runs the adapter tests against the real S3 copies. This replaces the M0.9 rule that OECD and BIS fixtures wait for a person to confirm terms.
- O25. Diagrams: any record that describes relationships, flow, state or architecture carries a Mermaid diagram. This is a standing rule in `CLAUDE.md`, `docs/README.md` and the skill templates.
- O26. Kick-off: after these decisions and the diagrams are applied and committed, run `/work-plan` for M0 and start building the tasks that need nothing from the owner.
