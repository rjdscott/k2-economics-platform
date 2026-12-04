# M0 wave 2: findings and their consequences

- Date: 2026-12-04
- Practice: work-plan
- Status: Draft (independent review pending)
- Author: lead session, from the reports of the wave 2 agents (Opus and Sonnet)
- Links: [001-plan.md](001-plan.md), [004-wave-1-findings.md](004-wave-1-findings.md), [006-contract-model-readings.md](006-contract-model-readings.md), [owner decisions O43 and O44](../20261204-v1-implementation-plan/006-owner-decisions-wave-2-start.md)

This file joins up what wave 2 built and found. Each item lives in full in its own record or code; this file says what it means, what is unverified, and who decides. It changes no decision by itself.

## What wave 2 produced

| Task | Output | Result in one line |
|---|---|---|
| M0.2a | `Makefile`, `.pre-commit-config.yaml`, `ops/scripts/commit_msg_lint.py`, `tests/hooks/` | `make bootstrap`, `lint`, `test`, `ci`; seven hooks pinned by commit; Conventional Commit lint; ruamel.yaml locked, `import yaml` banned |
| M0.3b | `.claude/settings.json`, `.github/CODEOWNERS`, `.github/pull_request_template.md`, `tests/repo/test_review_enforcement.py` | Deny rules as defence in depth; owner on every path; definition-of-done checklist |
| M0.4a | `packages/k2e-contracts` | `Source`, `Dataset`, `Calendar` models proven against the DESIGN section 5 examples |
| M0.7 | `packages/k2e-observability`, `packages/k2e-lineage` | Logs, traces, metrics, lineage; `assert_emits_signals` |
| M0.8a | `packages/k2e-cli` (`fixtures.py`, `main.py`) | `k2e fixtures record`, failing closed until M0.8b |
| M0.18 | `docs/spikes/20261204-s6-s3-stand-in-tournament/`, `spikes/20261204-s6-s3-stand-in-tournament/`, ADR 0034 (Proposed) | RustFS recommended; real S3 only not recommended |
| ADR | ADR 0035 (Proposed) | Store a landed response only when it changes outside its volatile fields |

## How the findings touch the design

```mermaid
flowchart LR
  S6["Spike S6 tournament"] --> A34["ADR 0034: local object store"]
  A34 --> M012["PLAN M0.12 compose stack"]
  S6 --> FF["PyIceberg 0.12 has no fast_forward_branch"]
  FF --> D4["DESIGN 4 and 8.2"]
  FF --> S2["Spike S2 brief"]
  LC["Landing cost analysis"] --> A35["ADR 0035"]
  A35 --> A15["Amends ADR 0015, 0017, 0018"]
  A35 --> D74["DESIGN 7.3 to 7.6"]
  LC --> LOOP["Poll trigger would loop"]
  LOOP --> M5["PLAN M5"]
  CM["Contract models"] --> D53["DESIGN 5.3 example corrected"]
  CM --> R6["006 readings: rules DESIGN does not state"]
  CM --> GAP["No ingest fields for rba_table and apra_xlsx"]
  GAP --> M16["PLAN M1.6"]
  OB["Observability"] --> UUID["run_id must be a UUID"]
  UUID --> D73["DESIGN 7.3"]
```

## Findings that need the owner

### W2-1. Local object store: RustFS (ADR 0034, owner accepts)

- Seventeen candidates assessed on paper, eleven dropped with a quoted reason, four run through one unchanged test script. All four passed every must-have: Lakekeeper warehouse, PyIceberg write with branch and fast-forward, DuckDB read, conditional put, multipart, versioning, Object Lock, persistence.
- Scores out of 100: RustFS 99, Silo 93, SeaweedFS 92, Versity 90, real S3 only 71.
- RustFS: Apache-2.0, non-root, vended credentials scoped to one table with no extra setup, 99 MiB peak memory. Runner-up Silo passed the same checks with the same catalog profile, so switching is one compose service; it is AGPL.
- Real S3 only loses on three points: pull requests from forks get no credentials, offline work is impossible, and it costs an estimated 26 US dollars a month with slower tests.
- Risks to weigh: RustFS is a young project with 21 published security advisories since June 2026 (one critical); SeaweedFS has 57 (19 critical). The store holds fixture data in local development and continuous integration only, never production data.
- Parity gap: none of the stores with vended credentials enforces the AWS rule that an upload to an Object Lock bucket carries a checksum. Mitigation at no cost: a unit test in M1.4 that `k2e land` always sends one. A small conformance run against real S3 at milestone gates is optional and needs the owner's approval, because it creates an AWS resource.
- Not tested: arm64 hardware and GitHub-hosted runners.

### W2-2. Landing cost: store on change, in a lossless form (ADR 0035, owner accepts)

- The lead's proposal (ruling 1 in the wave 1 review decisions) was wrong in three places, and the ADR corrects them:
  1. The canonical content hash of ADR 0018 is computed over parsed rows for the contract's scope. It does not exist in M1 and ignores changes outside scope. The comparison must be on bytes.
  2. Without the per-request field values in the manifest, the exact bytes of an unchanged response are lost.
  3. The base for comparison is the latest stored response of the same request, not of the dataset, or data and structure fetches never match.
- The rule: hash every byte except a short declared list of per-request fields (for SDMX-JSON, `meta.id` and `meta.prepared`), with nothing reordered or normalised. Every manifest records those fields' exact values, the full SHA-256 and the length. `k2e land` skips storing only after rebuilding the response from the stored copy plus those values and checking it against the full hash. Any doubt stores. A bug can cost storage, never data.
- Five-year landing, all datasets (estimates): as designed 2,456 GB; daily poll only 644 GB; daily poll plus store on change 40 GB.
- Consequences beyond storage: the capture role needs read access to the landing bucket (an AWS permission the owner approves by accepting the ADR); `PayloadLanded` fires only for stored responses, which amends ADR 0015; `payload_id` on a "seen" manifest names the stored copy it matched. The ADR lists 16 DESIGN.md edits and 14 PLAN.md edits, none made.
- To measure once ABS terms are confirmed: two responses minutes apart and one a day later, compared byte by byte. Acceptance does not wait for this, because the rule fails safe.

### W2-3. Deny rules go further than the owner's approval (owner confirms or cuts)

- O33 approved deny rules for force push, pushes to `main`, `gh pr merge`, GitHub API writes and `git config` changes.
- The task also denies, following DESIGN section 12.4: `terraform apply` and `destroy`, AWS write commands, `gh secret`, `gh variable` and `gh workflow` writes, `gh repo edit`, `delete`, `archive` and `rename`, and edits under `build/`. All are restrictions that match existing CLAUDE.md rules.
- Limits: the patterns are best effort (a command run through `sh -c` or by absolute path is not matched), and the tests check the file against the documented matching rules, not Claude Code's enforcement. The server-side ruleset stays the control.
- Effect on the lead: once merged, the lead session can no longer apply repository settings or edit a pull request body through the API. `git config` reads are denied along with writes.

## Design errors and gaps found (no owner decision; fixed here or queued)

- DESIGN 5.3 example wrote exact decimals unquoted, which is invalid under ADR 0028. Corrected in this wave, with one sentence stating the rule.
- DESIGN section 4 says PyIceberg 0.12 has `fast_forward_branch`. It does not. The publish step works with `set_current_snapshot` plus an ancestry check, shown on four stores in spike S6. DESIGN 4 and 8.2 need correcting, and spike S2 is briefed with this.
- DESIGN 7.4: the poll DAG triggered by a landing event calls `k2e ingest`, which fetches and lands again; with an event on every manifest that never ends. The trigger should run `k2e ingest --no-fetch`. Queued for the M5 work plan.
- DESIGN documents no ingest fields for the `rba_table` and `apra_xlsx` archetypes. A contract cannot yet say what to fetch from the RBA or APRA. Needs designing before M1.6.
- `run_id` must be a UUID, because the OpenLineage run id must be one. DESIGN 7.3 does not say so.
- New setting `K2E_LINEAGE_FILE` (default `build/openlineage/events.jsonl`), not in DESIGN section 11 or 13.
- The contract models enforce about twenty rules DESIGN section 5 does not state. They are listed in [006-contract-model-readings.md](006-contract-model-readings.md), each marked for whether DESIGN should state it.
- The fixture sidecar file name (`<name>.sidecar.json`), its field names and the response-header allowlist were chosen by the task, because DESIGN 12.5 does not specify them. M0.8b reads the same names; DESIGN 12.5 should state them.

## Process notes

- M0.8a arrived as one commit, so history does not show its tests failing first (rule 2). The other tasks show test commits before implementation.
- The hook tests download hook environments on first use; after `make bootstrap` they run from cache. The reviewer judges whether that meets "tests never hit the network" or needs a marker.
- Integration found three things the task agents could not see: the home-path hygiene test fired on `/home/nonroot/` (the Lakekeeper image's service account; a narrow exception is recorded in the test), prettier and yamllint failed on spike files (now excluded, as ruff already was), and the verbatim DESIGN examples fail the YAML style rules (excluded, because a test keeps them byte-identical to DESIGN).
- The spike S6 branch was built on the unsquashed wave 1 branch; its five commits were cherry-picked so that old history did not return.

## Verification status

- Run by the lead on the merged branch: `make bootstrap`, `make lint`, `make test` (275 passed, 98% coverage), `make ci`.
- Not yet independently verified: every claim in this file that rests on an agent's report, including the tournament results, the storage estimates and the Claude Code permission syntax. The independent review re-runs what can be re-run.
