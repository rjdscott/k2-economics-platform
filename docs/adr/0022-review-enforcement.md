# 0022: Enforced review with a bot identity, ruleset and CODEOWNERS

- Status: Accepted
- Date: 2026-12-04

## Context and problem statement

AI agents write most changes and the owner reviews them. Until now "owner review of every PR" was prose: nothing enforced it, and the identity agents push under was unstated. GitHub does not let authors approve their own pull requests, so if agents push as the owner, the owner cannot approve their work. Scorecard does not count reviews by bots, but a bot-authored PR approved by a human counts as reviewed (`research/20261204-platform-engineering-best-practices#G-02`, with the DS-017 correction in `007-verification.md`). Rulesets are free on public repositories (0027). How is review enforced so that no agent change reaches `main` without the owner's approval?

## Decision drivers

- No agent change reaches `main` without the owner's approval.
- Rules that must always hold are enforced by tooling, not prose or agent discipline (`research/20261204-platform-engineering-best-practices#G-03`).
- The owner must be able to approve every agent PR, which GitHub forbids for the PR's author.
- Credit on Scorecard's Code-Review and Branch-Protection checks.
- No cost, and settings stay under the owner's control.

## Considered options

1. Agents work under the owner's identity; Claude Code deny rules and prose policy only (the fallback the gap analysis named for a private repository on the Free plan).
2. Agents work under the owner's identity, with a server-side ruleset on `main`.
3. Agents work under a bot identity, with a server-side ruleset, CODEOWNERS and a PR template; Claude Code deny rules kept as defence in depth.

## Decision outcome

Chosen: option 3, because it is the only option where the server enforces an owner approval the owner is allowed to give.

- Identity: agents commit, push and open PRs as a bot identity (a GitHub App or a machine user) with write permission on this repository only, never admin, so it cannot change settings, rulesets or visibility. Its credential lives in the agent's environment, never in the repository (0027).
- Ruleset on `main`, from M0, applied by the owner: required CI checks (DESIGN.md section 12.4), a pull request with one approval from a code owner, approval of the most recent push by someone other than the last pusher, linear history, no force push, no deletion. There is no bypass list; the owner, as admin, can still change the ruleset, like any setting.
- `.github/CODEOWNERS` assigns the owner to every path (`*`) and names `contracts/`, `transforms/macros/temporal/`, `infra/`, `.github/` and `docs/adr/` explicitly, so the high-risk paths stay owner-reviewed even if the catch-all line changes. Because only the owner is a code owner, an approval from any other account does not satisfy the rule.
- `.github/pull_request_template.md` carries the definition of done from CLAUDE.md.
- Defence in depth: deny rules in `.claude/settings.json` block pushing to `main`, `gh pr merge`, `git push --force`, `terraform apply`, AWS write commands, repository settings or visibility changes (for example `gh repo edit`) and writes under `build/`.
- The owner applies every repository setting. Agents never change settings or visibility; an agent may verify them read-only, since anyone with read access can view a repository's active rulesets.
- A bot-authored PR approved by the owner counts as reviewed for Scorecard.
- Flow (owner decisions O16 and O17): the documents go to `main` as one root commit; after that every change goes through a feature branch and a PR. Agents create branches, commit, push branches and open PRs; the owner reviews and merges every PR; agents never merge, never push to `main`, and never change settings or visibility.

**Interim state (owner decision O19).** The bot identity is deferred. Until it exists, agents push as the owner's account. Because GitHub does not let an author approve their own pull request, the ruleset's two approval rules (code-owner approval, and approval of the most recent push by someone other than the last pusher) stay off; the required checks, linear history, no force push and no deletion apply from M0. In this state the controls are the owner merging every PR, the required checks and the deny rules, and Scorecard does not credit reviews. `make repo-check` expects the approval rules off until then. Creating the bot (a GitHub App is recommended) and turning required approval on is a done-criterion of M11 at the latest (`docs/PLAN.md` M11.6, open item 9). This note was added in place by owner decision O19 (`docs/plans/20261204-v1-implementation-plan/002-owner-decisions-kickoff.md`).

```mermaid
stateDiagram-v2
  [*] --> Interim : root commit of the documents, O16
  Interim : Interim state, O19
  Interim : agents push branches as the owner's account
  Interim : approval rules off, every other ruleset rule on
  Interim : the owner merges every PR
  Target : Target state
  Target : agents push branches as the bot
  Target : code-owner approval and last-pusher approval required
  Target : the owner approves and merges every PR
  Interim --> Target : bot created and approval rules on, by M11
```

Option 1 relies on client-side rules that bind only Claude Code sessions using that settings file, and Scorecard sees no review. Option 2 cannot work: an approval rule would block every agent PR, because the owner would be its author.

## Consequences

Good:
- Owner approval is a server-side merge condition, not a habit.
- Scorecard credits both review and branch protection.
- Agents cannot weaken the controls, because the bot identity has no admin rights.

Bad:
- The bot identity is one more credential for the owner to create, scope and rotate.
- The owner's review time bounds throughput: nothing merges while the owner is away.
- The owner does not push fixes to agent branches, since the last pusher cannot approve; requested changes go back to the agent.
- With one human, a change the owner writes has no second reviewer: pushed by the bot and approved by the owner, it satisfies the rules but is self-review.
- Deny rules match command patterns and can be sidestepped, which is why they are not the primary control.
- In the interim state the server does not require the owner's approval, and Scorecard does not credit reviews, until the bot exists (by M11).
