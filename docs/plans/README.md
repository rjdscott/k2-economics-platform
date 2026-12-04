# Work plans

Detailed working plans for a milestone or task, written before building. `docs/PLAN.md` stays the single living roadmap; a plan run breaks one part of it into ordered, PR-sized work. Skill: `/work-plan`.

## When to use

- At the start of a milestone, after the gates of the milestones it depends on (`docs/PLAN.md` overview) have passed.
- Before any task that spans more than one PR or more than one layer.

Not for: the roadmap itself (edit `docs/PLAN.md` with owner approval), or a proposal that still needs a decision (use `/rfc`).

## Naming

Each run is `docs/plans/YYYYMMDD-slug/` (date the plan started, lowercase kebab slug, for example `20261207-m2-abs-cpi-slice`). Files inside are `NNN-slug.md`, numbered from `001` in the order written.

Usual files:

- `001-plan.md`: the plan.
- `002-review.md`: independent review of the plan against the milestone criteria.
- `003-revisions.md`: changes made after review, or later replanning.

## What a plan contains

- Goal and acceptance criteria quoted from `docs/PLAN.md`, with the section cited.
- Ordered, PR-sized tasks. Each names its failing test first, the files it touches, and the command that proves it done.
- Risks with mitigations; ADRs and spikes needed; done-criteria tied to commands.

## Records

- Start from [TEMPLATE.md](TEMPLATE.md).
- Append one row to [LOG.md](LOG.md) per plan and per status change. Never edit or delete a row.

## Definition of done

- [ ] Every acceptance criterion from `docs/PLAN.md` maps to at least one task
- [ ] Every task names its failing test and its proving command
- [ ] ADRs and spikes needed are listed, with "Ask before" items flagged for the owner
- [ ] Plan reviewed by an independent agent; gaps fixed or recorded
- [ ] LOG.md row appended
