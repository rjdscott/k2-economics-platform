---
name: changelog
description: Check the release-please pull request, which owns CHANGELOG.md (Keep a Changelog format), against the Conventional Commits it covers, grouped under Added, Changed, Fixed, Removed and Security, flagging breaking contract or API changes. Use when a release pull request is open or updated, before the owner merges it. Never writes CHANGELOG.md. Not for writing commit messages or release notes elsewhere.
argument-hint: "[optional: release pull request number]"
---

# Changelog

The changelog is the stated exception to dated run directories: one file, `CHANGELOG.md` at the repo root, with no README, TEMPLATE or LOG. The naming convention and exceptions are in `docs/README.md`.

release-please owns `CHANGELOG.md`: it writes each release section from the Conventional Commits, with `changelog-sections` mapped to the Keep a Changelog groups (DESIGN.md section 12.4; `research/20261204-platform-engineering-best-practices#G-28`). This skill checks the release pull request and never edits the file. Entries written before the first release-please release stay as they are.

## Inputs

`$ARGUMENTS` is optional: the release pull request number. If empty, find the open release-please pull request with `gh pr list --label "autorelease: pending"`. If there is none, report that there is nothing to check and stop.

## Procedure

1. Read the release pull request's diff of `CHANGELOG.md` (`gh pr diff <number>`) and the previous release tag (`git describe --tags --abbrev=0`).
2. List the commits it covers: `git log --no-merges --format='%h %s%n%b' TAG..origin/main`.
3. Check that each entry sits in the group its Conventional Commit type maps to:
   - `feat` to Added; `fix` to Fixed; `perf` and user-visible `refactor` to Changed.
   - Removal of a feature, flag, endpoint or field to Removed.
   - Security fixes and vulnerable dependency bumps to Security.
   - Skip `docs`, `test`, `chore`, `ci`, `build` and `style` unless users see the change.
4. Breaking changes (`!` after the type, or a `BREAKING CHANGE:` footer) must be flagged as breaking in the release section. Flag contract and API breaks explicitly: scopes `contracts`, `api` or `mcp`, or changes under `contracts/` or to the OpenAPI spec. Each must link its ADR or RFC and match the major bump from `k2e contracts diff` (once the CLI exists). If not, stop and report to the owner.
5. Brief a Sonnet agent to compare the release section with the commits: every user-visible commit has exactly one entry in the right group, entries read as plain English, and the version bump matches the commit types. Check every finding against its commit.
6. Report findings as a review comment on the release pull request. Fix causes at their source (a commit message convention in later commits, or `release-please-config.json` by PR), never by editing `CHANGELOG.md` by hand. The owner merges the release pull request.
7. There is no LOG.md row. Cross-link instead: entries link PRs, and breaking entries link their ADR or RFC.

## Working model

The lead session plans, briefs, orchestrates and verifies. The work itself (reviewing, researching, drafting, building) is delegated: Opus agents for judgement-heavy work, Sonnet agents for research and mechanical work. Reviewers and auditors are independent and are given the material, not the lead's conclusion. The lead verifies every agent result against the files before recording it. Agent output is never treated as owner approval.

## Definition of done

- [ ] Every user-visible commit in the release has exactly one entry in the release pull request
- [ ] Entries grouped under Added, Changed, Fixed, Removed, Security
- [ ] Breaking changes flagged and linked to an ADR or RFC
- [ ] Each entry cites its PR or short SHA
- [ ] Findings posted on the release pull request; `CHANGELOG.md` not edited by this skill
