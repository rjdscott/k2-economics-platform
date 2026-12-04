# M0 wave 2: findings and their consequences

- Date: 2026-12-04
- Practice: work-plan
- Status: Draft (independent review pending)
- Author: lead session, from the reports of the wave 2 agents (Opus and Sonnet)
- Links: [001-plan.md](001-plan.md), [004-wave-1-findings.md](004-wave-1-findings.md), [006-contract-model-readings.md](006-contract-model-readings.md), [owner decisions O43 and O44](../20261204-v1-implementation-plan/006-owner-decisions-wave-2-start.md), [wave 2 review](../../reviews/20261204-m0-wave-2/001-review.md)

This file joins up what wave 2 built and found. Each item lives in full in its own record or code; this file says what it means, what is unverified, and who decides. It changes no decision by itself.

## What wave 2 produced

| Task | Output | Result in one line |
|---|---|---|
| M0.2a | `Makefile`, `.pre-commit-config.yaml`, `ops/scripts/commit_msg_lint.py`, `tests/hooks/` | `make bootstrap`, `lint`, `test`, `ci`; eight hooks, six from five repositories pinned by commit and two local (mypy, commit message lint); Conventional Commit lint of the pull request title and commit range (the local `commit-msg` hook is not installed, R-001); ruamel.yaml locked, `import yaml` banned |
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
  FF --> D4["DESIGN 4, corrected"]
  FF --> S2["Spike S2 brief"]
  LC["Landing cost analysis"] --> A35["ADR 0035"]
  A35 --> A15["Amends ADR 0015, 0017, 0018"]
  A35 --> D74["DESIGN 7.3 to 7.6"]
  LC --> LOOP["Poll trigger would loop"]
  LOOP --> M5["PLAN M5"]
  CM["Contract models"] --> D53["DESIGN 5.3 example corrected"]
  CM --> R6["006 readings: rules DESIGN does not state"]
  R6 --> W24["W2-4: owner decides four readings"]
  CM --> GAP["No ingest fields for rba_table and apra_xlsx"]
  GAP --> M16["PLAN M1.6"]
  OB["Observability"] --> UUID["run_id must be a UUID"]
  UUID --> D73["DESIGN 7.3"]
```

## Findings that need the owner

### W2-1. Local object store: RustFS (ADR 0034, owner accepts)

- Seventeen candidates assessed on paper, eleven dropped with a quoted reason, four run through one unchanged test script. All four passed every gate (G1 to G16): licence and maintenance, pinned multi-platform non-root images, cold start, Lakekeeper warehouse and PyIceberg write, DuckDB read, conditional put, multipart, credential modes, persistence, versioning, DuckDB staging writes, paginated listing, deletes and memory. They also passed two checks that are not gates: branch `audit` with `main` moved to it (T6, information only; PyIceberg 0.12 has no fast-forward, so S6 used `set_current_snapshot`), and Object Lock retention, refused delete and bypass (T10, scored), apart from the checksum rule below.
- Scores out of 100: RustFS 99, Silo 93, SeaweedFS 92, Versity 90, real S3 only 71.
- RustFS: Apache-2.0, non-root, vended credentials scoped to one table with no extra setup, 99 MiB peak memory. Runner-up Silo passed the same checks with the same catalog profile, so switching is one compose service; it is AGPL.
- Real S3 only loses on three points: pull requests from forks get no credentials, offline work is impossible, and it costs an estimated 26 US dollars a month with slower tests.
- Risks to weigh: RustFS is a young project with 21 published security advisories since June 2026 (one critical); SeaweedFS has 57 (19 critical). The store holds fixture data in local development and continuous integration only, never production data.
- Parity gap: none of the stores with vended credentials enforces the AWS rule that an upload to an Object Lock bucket carries a checksum. Mitigation at no cost: a unit test in M1.4 that `k2e land` always sends one. A small conformance run against real S3 at milestone gates is optional and needs the owner's approval, because it creates an AWS resource.
- Not tested: arm64 hardware and GitHub-hosted runners.

### W2-2. Landing cost: store on change, in a lossless form (ADR 0035, owner accepts)

- The lead's proposal (ruling 1 in the wave 1 review decisions) was wrong or incomplete in four places, and the ADR corrects them:
  1. The canonical content hash of ADR 0018 is computed over parsed rows for the contract's scope. It does not exist in M1 and ignores changes outside scope. The comparison must be on bytes.
  2. Without the per-request field values in the manifest, the exact bytes of an unchanged response are lost.
  3. The base for comparison is the latest stored response of the same request, not of the dataset, or data and structure fetches never match.
  4. The consequences it left out: `payload_id` in manifests and silver rows, `PayloadLanded`, `--integrity`, the restore drill and the capture role's read access all change.
- The rule: hash every byte except a short declared list of per-request fields (for SDMX-JSON, `meta.id` and `meta.prepared`), with nothing reordered or normalised. Every manifest records those fields' exact values and byte offsets, where the same fields sit in the stored copy, the full SHA-256 and the length. `k2e land` skips storing only after rebuilding the response from the stored copy plus those values and checking it against the full hash. Any doubt stores. A bug can cost storage, never data. Reading a seen fetch back is a splice of the recorded values into the stored copy at the recorded offsets, so it needs no parser and no code that may later change (revised after review R-009). A stored copy serves as a base only while it is under 365 days old, so Object Lock covers at least nine of a seen fetch's ten years (R-017).
- Five-year landing, all datasets (estimates): as designed 2,456 GB; daily poll only 644 GB; daily poll plus store on change 40 GB.
- Consequences beyond storage: the capture role needs read access to the landing bucket (an AWS permission the owner approves by accepting the ADR); `PayloadLanded` fires only for stored responses, which amends ADR 0015; `payload_id` on a "seen" manifest names the stored copy it matched. The ADR lists 14 DESIGN.md edits (16 numbered items, two of them "no change") and 14 PLAN.md edits, none made.
- To measure once ABS terms are confirmed: two responses minutes apart and one a day later, compared byte by byte. Acceptance does not wait for this, because the rule fails safe.

### W2-3. Deny rules go further than the owner's approval (owner confirms or cuts)

- O33 approved deny rules for force push, pushes to `main`, `gh pr merge`, GitHub API writes and `git config` changes.
- The task also denies, following DESIGN section 12.4: `terraform apply` and `destroy`, AWS write commands, every `gh secret` and `gh variable` command (reads included), `gh workflow run`, `enable` and `disable`, `gh repo edit`, `delete`, `archive` and `rename`, and edits under `build/`. All are restrictions that match existing CLAUDE.md rules.
- Limits: the patterns are best effort, and the review found forms that pass them (listed under "After independent review"). The tests check the file with an emulator written from the documented matching rules, not against Claude Code's enforcement, and the emulator departs from those rules in two ways: it treats a heredoc body as commands, and it applies the bare-command relaxation to patterns with more than one wildcard (R-014). The server-side ruleset stays the control.
- Effect on the lead: once merged, the lead session's `gh api` writes in the denied forms are refused, which covers applying repository settings through the API, though the review found forms that still pass (R-003). `gh pr edit --body` stays allowed. `git config` reads are denied along with writes.

### W2-4. Contract model readings enforced before a decision (owner decides, or the models relax)

- The review (R-010) found four readings in [006-contract-model-readings.md](006-contract-model-readings.md) that go beyond or against DESIGN and are enforced now: C2 and C3 close the dimension and attribute role lists (OECD, BIS and RBA may need more roles); C5 requires `archetype` on every dataset, while DESIGN 5.1 calls the Source's archetype a default; R16 extends DESIGN 8.1's "dimension" to attributes.
- Options: confirm each, so DESIGN states it, or relax the models to DESIGN's wording until decided (C5: optional, defaulting to the Source's archetype). O1, a field table per kind in DESIGN 5, is queued for the DESIGN update that 006 feeds.

## Design errors and gaps found (no owner decision; fixed here or queued)

- DESIGN 5.3 example wrote exact decimals unquoted, which is invalid under ADR 0028. Corrected in this wave, with one sentence stating the rule.
- DESIGN section 4 said PyIceberg 0.12 has `fast_forward_branch`. It does not (research [20261204-s6-s3-stand-in-candidates](../../research/20261204-s6-s3-stand-in-candidates/001-findings.md) I-009). Spike S6 moved `main` with `set_current_snapshot` after an ancestry check on all four stores. The PyIceberg row of DESIGN 4 is corrected in this pull request, after the review. DESIGN 8.2 describes fast-forwarding `main` as a behaviour, which still holds; spike S2 is briefed with this and decides the method.
- DESIGN 7.4: the poll DAG triggered by a landing event calls `k2e ingest`, which fetches and lands again; with an event on every manifest that never ends. The trigger should run `k2e ingest --no-fetch`. Queued for the M5 work plan.
- DESIGN documents no ingest fields for the `rba_table` and `apra_xlsx` archetypes. A contract cannot yet say what to fetch from the RBA or APRA. Needs designing before M1.6.
- `run_id` must be a UUID, because the OpenLineage client raises on a run id that is not one. DESIGN 6.2 already makes run ids UUIDv7; DESIGN 7.3 does not say that lineage depends on it.
- New setting `K2E_LINEAGE_FILE` (default `build/openlineage/events.jsonl`), not in DESIGN section 11 or 13.
- The contract models enforce about twenty rules DESIGN section 5 does not state. They are listed in [006-contract-model-readings.md](006-contract-model-readings.md), each marked for whether DESIGN should state it; four of them need the owner (W2-4).
- The fixture sidecar file name (`<name>.sidecar.json`), its field names and the response-header allowlist were chosen by the task, because DESIGN 12.5 does not specify them. M0.8b reads the same names; DESIGN 12.5 should state them.
- ADR 0028 says PyYAML is present only through pre-commit and yamllint. Since openlineage-python 1.55.0 it is also a runtime transitive (R-020). An accepted ADR is not rewritten, so the sentence needs an amending ADR; the `TID251` ban on `import yaml` stays.

## Process notes

- M0.8a arrived as one commit, so history does not show its tests failing first (rule 2). The other tasks show test commits before implementation, though test logic was also changed inside implementation commits `2141b1b`, `7d7c997` and `d41cd57`, and three intermediate commits fail `uv sync --locked` (R-021).
- The hook tests download hook environments on first use; after `make bootstrap` they run from cache. With an empty hook cache and no network, 9 of 19 fail, and the "fails on seeded violation" cases pass without proving anything, because the hook could not install (R-011).
- mypy excludes `docs/research/`, which the plan does not list; `docs/research/20261204-sizing/size.py` has 34 `--strict` errors (R-011). The reason for the exclusion is not recorded yet.
- Integration found three things the task agents could not see: the home-path hygiene test fired on `/home/nonroot/` (the Lakekeeper image's service account; a narrow exception is recorded in the test), prettier and yamllint failed on spike files (now excluded, as ruff already was), and the verbatim DESIGN examples fail the YAML style rules (excluded, because a test keeps them byte-identical to DESIGN).
- The independent review found three faults that neither the task agents nor integration saw, all to be fixed before merge: the `commit-msg` hook is never installed, so local commits are not linted (R-001); `make ci PR_TITLE=...` runs shell commands when the title holds a double quote, a backtick or `$(...)` (R-002); and an `openlineage.yml` in the working directory, or `OPENLINEAGE__*` variables, can silently drop or change lineage events (R-005).
- The spike S6 branch was built on the unsquashed wave 1 branch; its five commits were cherry-picked so that old history did not return.

## Verification status

- Run by the lead on the merged branch: `make bootstrap`, `make lint`, `make test` (275 passed, 98% coverage), `make ci`.
- The independent review re-ran what could be re-run; its results are summarised below. Not re-run by it: the S6 tournament for SeaweedFS and Versity, arm64 hardware and GitHub-hosted runners, the S6 paper round, and live enforcement of every deny-rule form.

## After independent review

The [wave 2 review](../../reviews/20261204-m0-wave-2/001-review.md) gave **approve with changes**: 0 blockers, 9 majors (R-001 to R-009) and 18 minors (R-010 to R-027). R-001 to R-005 are to be fixed before merge; R-006 to R-008 cannot be reached while recording fails closed, so they may move to the M0.8b plan as its first failing tests; R-009 must be resolved before the owner accepts ADR 0035. Every check it could re-run reproduced. The overstatements it found in this record (R-022) are corrected above.

**RustFS re-run.** The reviewer ran the committed `tournament.sh`, unchanged, from a copy of the spike directory on the same host as the recorded runs:

| Measure | RustFS recorded | RustFS re-run |
|---|---|---|
| Gate failures | 0 | 0 |
| T14 cold start, median | 1.33 s (1.20, 1.33, 1.42) | 0.61 s (0.61, 0.55, 1.22) |
| T1 stack healthy | 5.1 s | 5.0 s |
| T15 store idle | 36 MiB | 36.9 MiB |
| T15 store peak | 99 MiB | 103 MiB |
| T15 stack peak, at most | 223 MiB | 224 MiB |
| `run.py` wall time | 7.7 s | 9.9 s |

Every gate, scored and information line matched, and Silo's re-run matched too. The 9.9 s wall time is just over twice the fastest recorded (Versity, 4.9 s), which by the rubric costs one speed point (99 to 98); the ranking does not change (R-025). The cold-start median varies by a factor of two between runs, always far inside the 3-second band, so ADR 0034 now says about 1 s (R-026).

**Deny-rule limits**, from the review's "Deny rules" section:

- Bypasses of the O33 blocks that more rules can close (R-003): `gh pr -R <repo> merge` and `gh pr --repo <repo> merge`; `gh api -iX PUT`, `gh api -if field=value` and any short-flag cluster ending in `X`, `f` or `F`; `gh alias set` followed by the alias; `gh workflow -R <repo> run`; `git push -uf` and other clusters containing `f`; options before `push` (`git -c <key>=<value> push --force`, `git --git-dir=.git push`, `git --no-pager push origin main`); `git push -d`; `git --git-dir=.git config`, `git remote set-url` and `git branch --set-upstream-to`.
- Gaps beyond O33, in DESIGN 12.4's spirit, raised as minor follow-ups: `gh run rerun`, `gh repo deploy-key add`, `gh repo create`, `gh release create`; `terraform -chdir=infra apply`, `tofu -chdir=infra destroy`, `terraform state rm`, `terraform import`; AWS global options before `s3` (`--profile`, `--region`); `aws s3api`, `ec2`, `iam` and other write verbs.
- Bypasses inherent to prefix matching, which only the server-side ruleset closes: an absolute path, `sh -c '...'` or `python3 -c` with `subprocess`; `curl` with `$(gh auth token)` against the REST API; shell variables (`B=main; git push origin $B`); implicit refspecs (`git push` or `git push origin HEAD` while on `main`); glob refspecs. Quoting is not a bypass: `git push <remote> 'main'` was denied live.
- False positives (R-013), each refused although harmless: every `git config` read; `gh secret list` and `gh variable list`; `gh api -X GET` and GET queries with `-f` or `-F`; read-only `gh api graphql`; `--method GET` paths containing `put`, `post`, `patch` or `delete` in lower case (for example `branches/patch-1`); `aws s3 cp` downloads; branch names containing `+`. Deny rules take precedence over allow rules, so these cannot be re-allowed; the cheap ones are to be narrowed under R-013 and the rest recorded as accepted costs.
