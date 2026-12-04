# Owner decisions after the M0 wave 2 review

- Date: 2026-12-04
- Practice: work-plan
- Status: Approved by owner
- Author: lead session
- Links: [006-owner-decisions-wave-2-start.md](006-owner-decisions-wave-2-start.md) (O43, O44), [wave 2 findings](../20261204-m0-foundations-and-spikes/007-wave-2-findings.md), [wave 2 reviews](../../reviews/20261204-m0-wave-2/), [ADR 0034](../../adr/0034-local-object-store.md), [ADR 0035](../../adr/0035-store-landed-response-on-change.md)

## Owner decisions

- O45. ADR 0034 is accepted: RustFS is the local object store for development and continuous integration. The optional conformance run against real S3 is not approved by this decision.
- O46. ADR 0035 is accepted as revised: a daily ABS poll, and a landed response is stored only when its bytes change outside its declared volatile fields. This approves `s3:GetObject` under `landing/` for the capture role. Only the owner runs `terraform apply`.
- O47. The Claude Code deny rules beyond O33 are kept as they stand in pull request 3, including the rule that denies every `aws` command to agents. Six further categories are added in the next wave: `gh run rerun`, `gh repo create`, `gh release create`, `gh repo deploy-key add`, `terraform state rm`, `terraform import`.
- O48. Contract models: the closed lists of dimension roles and attribute roles are confirmed, and `codes_in_codelist` covers attributes as well as dimensions. `archetype` on a dataset becomes optional and defaults to its Source's archetype, as DESIGN 5.1 says. DESIGN section 5 states all of this.
- O49. In the fixture rule, 1 MB means 1,048,576 bytes. The recorder changes from 1,000,000 in the next wave. The wording in `CLAUDE.md` rule 7 is the owner's to apply.
- O50. Contract numeric limits: the cap of 10 retries, the integer cap of 2^31-1 and cron steps of 1 to 99 are kept. `?` is refused in cron expressions.
- O51. The owner merges pull request 3. Wave 3 starts from the new `main`.

## What follows, and where

```mermaid
flowchart LR
  O45["O45: ADR 0034 accepted"] --> E34["Acceptance edits: DESIGN 4, 12.3, 13, 14; PLAN M0.12, M0.13, M1.4, M1.9, M4.9; ADRs 0004, 0012, 0017"]
  O46["O46: ADR 0035 accepted"] --> E35["Acceptance edits: 14 in DESIGN, 14 in PLAN; status lines of ADRs 0015, 0017, 0018"]
  O47["O47: six more deny rules"] --> W3["Wave 3 pull request"]
  O48["O48: archetype defaults"] --> W3
  O49["O49: 1 MiB"] --> W3
  O50["O50: refuse ? in cron"] --> W3
  E34 --> W3
  E35 --> W3
  O49 --> OWN["Owner: CLAUDE.md rule 7 wording"]
```

Pull request 3 carries only the status change of the two ADRs and this record. Every edit that follows from the decisions is made in the wave 3 pull request, test first where it is code.

## Lead rulings

1. The amending ADR for the ADR 0028 PyYAML sentence, the ADR 0009 wording and the ADR 0024 exemption wording is drafted in wave 3 and comes to the owner as Proposed.
2. Review finding R-037 (the slow period sweep) is fixed in wave 3.
