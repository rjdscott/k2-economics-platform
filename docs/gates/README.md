# Milestone gates

Evidence that a milestone meets every done-criterion in `docs/PLAN.md`, and the verdict. Skill: `/gate`.

## When to use

- When a milestone's work claims to be complete, before the next milestone starts.
- To re-check after a failed gate's gaps are closed (a new run).

Not for: reviewing a single change (use `/peer-review`) or reflecting on the process (use `/retro`, which normally follows a gate).

## Rules

- Never mark a criterion met without evidence: a command run at a recorded commit, with its output, or a link to a CI run or record at that commit.
- A criterion with no evidence is a gap.
- Verdict is `pass`, or `fail` with the list of gaps. A pass moves the "Current milestone" marker in `docs/PLAN.md` and normally triggers a retro.

## Naming

Each run is `docs/gates/YYYYMMDD-slug/` (date the gate started, lowercase kebab slug with the milestone, for example `20261211-m1`). Usually one file, `001-gate.md`; a re-check after gaps are closed is a new run.

## Records

- Start from [TEMPLATE.md](TEMPLATE.md).
- Append one row to [LOG.md](LOG.md) per gate. Never edit or delete a row.

## Definition of done

- [ ] Every done-criterion quoted from `docs/PLAN.md`, none skipped
- [ ] Every criterion has evidence at a recorded commit SHA
- [ ] Evidence checked by an agent that did not produce it
- [ ] Verdict recorded; each gap on a fail links a plan task
- [ ] On pass: "Current milestone" marker moved in `docs/PLAN.md`, retro scheduled
- [ ] LOG.md row appended
