# Documentation

Index of the `docs/` tree. Start with `DESIGN.md`; `CLAUDE.md` at the repo root holds the working rules.

## Core documents

| Document | What it is |
|---|---|
| [DESIGN.md](DESIGN.md) | The design: architecture, data model, invariants, engineering practices. Read before any task. |
| [PLAN.md](PLAN.md) | The single living roadmap: milestones, done-criteria and the "Current milestone" marker. |
| [adr/](adr/) | Architecture decisions, one file per decision. |

## Practices

Each practice has a Claude Code skill in `.claude/skills/<name>/SKILL.md` and a records directory with `README.md` (how to use it), `TEMPLATE.md` (the main record) and `LOG.md` (the index of runs).

| Skill | Directory | Use when |
|---|---|---|
| `/adr` | [adr/](adr/) | A significant decision on technology, data model, interface or dependency is being made or changed. |
| `/audit` | [audits/](audits/) | A document set, design or body of code needs an adversarial check against stated rules. |
| `/peer-review` | [reviews/](reviews/) | A specific change (diff, PR, contract change, doc) needs review before merge. |
| `/work-plan` | [plans/](plans/) | A milestone or task needs a detailed plan before building. |
| `/research` | [research/](research/) | A factual question must be answered from primary sources. |
| `/spike` | [spikes/](spikes/) | An open technical question needs a timeboxed experiment with runnable exit criteria. |
| `/rfc` | [rfcs/](rfcs/) | A larger change needs a written proposal and review before a decision. |
| `/handoff` | [handoffs/](handoffs/) | A session is ending and the next one must resume cold. |
| `/retro` | [retros/](retros/) | A milestone gate has been passed (or failed) and the process needs review. |
| `/changelog` | [../CHANGELOG.md](../CHANGELOG.md) | A release-please pull request is open; the skill checks it and never writes the file. |
| `/runbook` | [runbooks/](runbooks/) | An operational procedure needs writing, or an existing one needs exercising. |
| `/postmortem` | [incidents/](incidents/) | An incident or escaped defect needs a blameless postmortem. |
| `/gate` | [gates/](gates/) | A milestone claims to be done and needs evidence for every done-criterion. |

How the practices feed each other: research and spikes supply the facts and evidence behind ADRs and RFCs; an accepted RFC becomes an ADR; work-plans turn decisions into pull requests; every PR gets a peer review before the owner merges it; a milestone closes with a gate and then a retro; every session ends with a handoff that the next session reads; incidents get a postmortem, which uses and improves runbooks; the changelog skill checks the release PR built from merged commits.

```mermaid
flowchart TB
  research["/research<br/>facts from primary sources"]
  spike["/spike<br/>timeboxed experiment"]
  rfc["/rfc<br/>proposal under review"]
  adr["/adr<br/>decision record"]
  audit["/audit<br/>adversarial check"]
  workplan["/work-plan<br/>milestone plan"]
  prs["Pull requests<br/>one task each"]
  review["/peer-review<br/>before the owner merges"]
  changelog["/changelog<br/>checks the release PR"]
  gate["/gate<br/>milestone evidence"]
  retro["/retro<br/>after every gate"]
  handoff["/handoff<br/>end of every session"]
  postmortem["/postmortem<br/>incident or escaped defect"]
  runbook["/runbook<br/>write and exercise"]

  research --> adr
  research --> rfc
  spike -->|result ADR| adr
  rfc -->|accepted| adr
  audit -->|resolutions| adr
  audit -->|resolutions| workplan
  adr --> workplan
  workplan --> prs
  prs --> review
  review -->|merged commits| changelog
  review -->|merged work| gate
  gate --> retro
  retro -->|process and skill changes| workplan
  handoff -->|next session resumes| workplan
  runbook -->|used in an incident| postmortem
  postmortem -->|gaps fixed| runbook
  postmortem -->|actions| workplan
```

## Naming convention

- Each run of a practice is a directory `docs/<practice>/YYYYMMDD-slug/`: the date the run started (`date +%Y%m%d`) and a short lowercase kebab slug.
- Files inside are `NNN-slug.md`: three digits from `001`, numbered in the order written. A run may have one file or many, for example `001-scope.md`, `002-findings.md`, `003-resolutions.md`.
- Never write into another run's directory. If the directory for today and your slug exists, pick a more specific slug.

## Exceptions

1. **ADRs** stay flat and numbered: `docs/adr/NNNN-slug.md` in MADR format (header and headings in `adr/README.md`). They are cited by number, so the number is the identity.
2. **Runbooks** are evergreen: `docs/runbooks/NNN-slug.md`, each with a "Last exercised" date. Every exercise is a row in `docs/runbooks/LOG.md`.
3. **The changelog** is one file, `CHANGELOG.md` at the repo root, in Keep a Changelog format, written by release-please from Conventional Commits and checked with `/changelog`.

Spike code is not a record: it lives in top-level `spikes/YYYYMMDD-slug/` (see `spikes/README.md`). DESIGN.md section 12.6 summarises these practices.

## Diagrams

Any record that describes relationships, flow, state or architecture carries a Mermaid diagram next to its prose (owner decision O25). The diagram uses the same names, states and order as the prose; if drawing it exposes a contradiction, fix the prose first or raise it, never draw around it. Every block must render on GitHub:

- Fence it as ```` ```mermaid ````.
- Quote any node label that contains punctuation, parentheses, slashes, colons or braces: `A["text (x)"]`.
- No HTML except `<br/>`. No em-dashes or en-dashes. Never use `end` as a node id.
- In `erDiagram`, attribute lines are `type name` with optional `PK` or `FK`, and entity ids have no dots (`ops_publishes` for `ops.publishes`, with the real name stated in the prose).
- Keep each diagram under about 25 nodes; split rather than crowd.
- Check every block before committing (a Mermaid parser or `mmdc`), or proofread it line by line and say so.

## Logs are append-only

Every `LOG.md` is an index table. Rows are only ever appended: a status change is a new row, and no row is edited or deleted.

## Working model

The lead session plans, briefs, orchestrates and verifies. Agents do the reviewing, researching, drafting and building. Reviewers and auditors are given the material, not the lead's conclusion. Agent output is never owner approval.
