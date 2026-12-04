# Handoffs

End-of-session notes so the next session can resume cold, without the previous conversation. Skill: `/handoff`.

## When to use

- At the end of every working session that changed files or made decisions.
- Before a long pause, or when handing work to another person or agent.

Not for: decisions (use `/adr`), plans (use `/work-plan`) or milestone reviews (use `/retro`).

## Naming

Each run is `docs/handoffs/YYYYMMDD-slug/` (date the session ended, lowercase kebab slug naming the work, for example `20261205-m0-compose-stack`). Usually one file, `001-handoff.md`.

## What a handoff contains

Short, under one page:

- Done, with evidence (commit SHAs, command and result).
- State of the working tree: branch, uncommitted and untracked files, stashes, running services.
- Next: ordered steps; the first one concrete enough to start without reading anything else.
- Open questions for the owner.
- Gotchas: anything surprising that cost time.

## Records

- Start from [TEMPLATE.md](TEMPLATE.md).
- Append one row to [LOG.md](LOG.md) per handoff. Never edit or delete a row.

## Definition of done

- [ ] Every "done" item has evidence
- [ ] Working tree state taken from `git status` at the time of writing
- [ ] First next step is concrete
- [ ] Records touched this session are linked
- [ ] LOG.md row appended
