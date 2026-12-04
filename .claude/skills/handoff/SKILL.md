---
name: handoff
description: Write a short end-of-session handoff note in docs/handoffs/ so the next session can resume cold, covering what was done with evidence, the state of the working tree, what is next, open questions for the owner, and gotchas. Use at the end of any session that changed files or made decisions, or before handing work to another person or agent. Not for decisions (use adr), plans (use work-plan) or milestone reviews (use retro).
argument-hint: "[optional: focus or slug for the work]"
---

# Handoff

Convention and definition of done: `docs/handoffs/README.md`. Record format: `docs/handoffs/TEMPLATE.md`.

## Inputs

`$ARGUMENTS` optionally names the work or the slug. If empty, derive the slug from the current branch and the session's work; ask one question only if the focus is unclear.

## Procedure

1. Gather the state (a Sonnet agent can run these): `git branch --show-current`, `git rev-parse --short HEAD`, `git status --short`, `git stash list`, `git log --oneline -15`, the last lint and test results, and running services (`docker compose ps`, once the compose stack exists).
2. Derive a slug naming the work (for example `m0-compose-stack`). Run `date +%Y%m%d` and create `docs/handoffs/YYYYMMDD-slug/`. If it exists, choose a more specific slug.
3. Write `001-handoff.md` from the template:
   - Done: each item with evidence (SHA, or command and result). Anything without evidence goes under Next as "unverified".
   - Working tree: from step 1, as observed now.
   - Next: ordered; the first step concrete enough to start without reading anything else.
   - Open questions for the owner.
   - Gotchas that cost time.
4. Keep it under one page. Link records (plans, reviews, ADRs, research) rather than repeating them.
5. Verify each Done item against the repo before saving.
6. Append one row to `docs/handoffs/LOG.md`. Link the plan tasks and records touched this session, and link this handoff from the plan run if one is active.

## Working model

The lead session plans, briefs, orchestrates and verifies. The work itself (reviewing, researching, drafting, building) is delegated: Opus agents for judgement-heavy work, Sonnet agents for research and mechanical work. Reviewers and auditors are independent and are given the material, not the lead's conclusion. The lead verifies every agent result against the files before recording it. Agent output is never treated as owner approval.

## Definition of done

- [ ] Every Done item has evidence
- [ ] Working tree state taken from git at the time of writing
- [ ] First next step is concrete
- [ ] Open questions listed, or "none"
- [ ] LOG.md row appended; records touched are linked
