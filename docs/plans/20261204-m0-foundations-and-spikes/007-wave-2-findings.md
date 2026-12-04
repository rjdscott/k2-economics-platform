# M0 wave 2: findings and their consequences

- Date: 2026-12-04
- Practice: work-plan
- Status: Final
- Author: lead session, from the reports of the wave 2 agents (Opus and Sonnet) and the review fix agents
- Links: [001-plan.md](001-plan.md), [004-wave-1-findings.md](004-wave-1-findings.md), [006-contract-model-readings.md](006-contract-model-readings.md), [008-contract-model-readings-update.md](008-contract-model-readings-update.md), [owner decisions O43 and O44](../20261204-v1-implementation-plan/006-owner-decisions-wave-2-start.md), [wave 2 review](../../reviews/20261204-m0-wave-2/001-review.md), [review fixes](../../reviews/20261204-m0-wave-2/002-fixes.md)

This file joins up what wave 2 built and found. Each item lives in full in its own record or code; this file says what it means, what is unverified, and who decides. It changes no decision by itself.

## What wave 2 produced

| Task | Output | Result in one line |
|---|---|---|
| M0.2a | `Makefile`, `.pre-commit-config.yaml`, `ops/scripts/commit_msg_lint.py`, `tests/hooks/` | `make bootstrap`, `lint`, `test`, `ci`; eight hooks, six from five repositories pinned by commit and two local (mypy, commit message lint); Conventional Commit lint of the pull request title, the commit range and, since R-001, each local commit through the `commit-msg` hook; ruamel.yaml locked, `import yaml` banned |
| M0.3b | `.claude/settings.json`, `.github/CODEOWNERS`, `.github/pull_request_template.md`, `tests/repo/test_review_enforcement.py` | 81 deny rules as defence in depth; owner on every path, nine named; definition-of-done checklist |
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
  CM --> D52["DESIGN 5.2: blank text refused"]
  OB["Observability"] --> UUID["run_id must be a UUID"]
  UUID --> D73["DESIGN 7.3"]
  OB --> D111["DESIGN 11.1: lineage file, metric rule"]
  REC["Fixture recorder"] --> D125["DESIGN 12.5: recorder and sidecar"]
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
- The rule: hash every byte except a short declared list of per-request fields (for SDMX-JSON, `meta.id` and `meta.prepared`), with nothing reordered or normalised. Every manifest records those fields' exact values and byte offsets, where the same fields sit in the stored copy, the full SHA-256 and the length. `k2e land` skips storing only after rebuilding the response from the stored copy plus those values and checking it against the full hash. Any doubt stores. A bug can cost storage, never data. Reading a seen fetch back is a splice of the recorded values into the stored copy at the recorded offsets, so it needs no parser and no code that may later change (revised after review R-009). A stored copy with different bytes serves as a base only while it is under 365 days old, so Object Lock covers at least nine of a seen fetch's ten years (R-017). A response byte-identical to its base is seen with no age test, so the rule converges and an unchanged table raises no daily `PayloadLanded`; its bytes keep that blob's retention (R-034).
- Five-year landing, all datasets (estimates): as designed 2,456 GB; daily poll only 644 GB; daily poll plus store on change 40 GB.
- Consequences beyond storage: the capture role needs read access to the landing bucket (an AWS permission the owner approves by accepting the ADR); `PayloadLanded` fires only for stored responses, which amends ADR 0015; `payload_id` on a "seen" manifest names the stored copy it matched. The ADR lists 14 DESIGN.md edits (16 numbered items, two of them "no change") and 14 PLAN.md edits, none made.
- To measure once ABS terms are confirmed: two responses minutes apart and one a day later, compared byte by byte. Acceptance does not wait for this, because the rule fails safe.

### W2-3. Deny rules go further than the owner's approval (owner confirms or cuts)

- O33 approved deny rules for force push, pushes to `main`, `gh pr merge`, GitHub API writes and `git config` changes.
- Final count: 81 rules in `.claude/settings.json`, against 84 before the review fixes (`e3dc28e`). The fixes close every bypass the review listed under R-003: options before the subcommand (`gh pr -R`, `gh pr --repo`, `gh workflow -R`, `git -c`, `git -C`, `git --git-dir`, `git --no-pager`, `git -p`), short-flag clusters (`gh api -iX`, `-if`, `-iF`; `git push -uf`, `-vf`), abbreviated long options (`--mir`, `--del`, `--al`), `git push -d`, `heads/main`, `gh alias set` and `import`, `git -c alias.*` and `--config-env`, every `git remote` change, and `gh repo sync`.
- Beyond O33, following DESIGN section 12.4: `terraform` and `tofu` `apply` and `destroy` wherever they appear in the line; every `gh secret` and `gh variable` command, reads included; `gh workflow run`, `enable` and `disable`; `gh repo edit`, `delete`, `archive` and `rename`; edits under `build/`.
- **Every `aws` command is now denied to agents, reads included** (`aws *`). It replaces 15 rules for AWS write verbs, which missed global options before the service and verbs such as `aws lambda invoke`. This is the fix agent's own broadening, beyond what the review asked. The owner confirms it, or asks for write verbs only.
- New false positives from the fixes, each refused although harmless: every AWS read (`aws s3 ls`, `aws sts get-caller-identity`); any option before `push` or `remote` (`git -C . push -u origin feature`, `git -C . remote -v`); any `git -c` (`git -c core.pager=cat log`); a push that has a dash option and ends in `f` (`git push -u origin fix/perf`); any `gh pr -R` command with `merge` later in the line (`gh pr -R o/r create --title 'feat: merge the wave'`); `terraform plan -destroy`.
- False positives from before, kept and recorded with a way round (R-013; no rule was narrowed): `git config` reads (`git var GIT_AUTHOR_IDENT`); `gh secret list` and `gh variable list`; `gh api -X GET` (drop `-X`; GET is the default); `--method GET` with a lower-case verb in the path, such as `branches/patch-1`; read-only `gh api graphql`; a `+` in a branch name. Deny rules beat allow rules, so none can be re-allowed.
- Bypasses inherent to prefix matching, which only the server-side ruleset closes (listed in the test's docstring): another spelling of the program (`sh -c`, `python3 -c` with `subprocess`, `exec`, `eval`, `xargs`, a Makefile recipe or script, `git push --exec`); `curl` with `$(gh auth token)` against the REST API; values the text does not show (shell variables, implicit refspecs such as `git push` while on `main`, glob refspecs, aliases already in git or gh configuration, `GIT_CONFIG_COUNT` and `GIT_CONFIG_PARAMETERS`); short-flag clusters the rules cannot enumerate (`git push -uvfq`, `git push -ud`); git commands that write `.git/config` as a side effect (`git push -u`, `git branch --set-upstream-to`, `git checkout --track`, `git worktree add`). Plain quoting is not a bypass (`git push origin 'main'` was denied live), and `env git` and an absolute path to `git` were refused live on Claude Code 2.1.336, which the documentation does not promise. ANSI-C quoting (`$'merge'`) and brace expansion are bypasses and are inherent.
- Not added, pending the owner: `gh run rerun`, `gh repo deploy-key add`, `gh repo create`, `gh release create`, `terraform state rm` and `terraform import`. The review's other gaps beyond O33 (`terraform -chdir=infra apply`, `tofu -chdir=infra destroy`, AWS global options, other AWS write verbs) are closed.
- Limits: the tests check the file with an emulator written from the documented matching rules, not against Claude Code's enforcement. Since R-014 the emulator treats a heredoc body as data and applies the bare-command relaxation only to a single trailing ` *`. The server-side ruleset stays the control.
- Effect on the lead: once merged, `gh api` writes in the denied forms are refused, which covers applying repository settings through the API; `gh pr edit --body` stays allowed. `git config` reads and every `aws` command are refused too.

### W2-4. Contract model readings enforced before a decision (owner decides, or the models relax)

- The review (R-010) found four readings in [006-contract-model-readings.md](006-contract-model-readings.md) that go beyond or against DESIGN and are enforced now: C2 and C3 close the dimension and attribute role lists (OECD, BIS and RBA may need more roles); C5 requires `archetype` on every dataset, while DESIGN 5.1 calls the Source's archetype a default; R16 extends DESIGN 8.1's "dimension" to attributes.
- Options: confirm each, so DESIGN states it, or relax the models to DESIGN's wording until decided (C5: optional, defaulting to the Source's archetype). O1, a field table per kind in DESIGN 5, is queued for the DESIGN update that 006 feeds.
- The R-004 and R-015 fixes tightened other readings and left these four as they were; [008-contract-model-readings-update.md](008-contract-model-readings-update.md) lists what changed.

## Design errors and gaps found (no owner decision; fixed here or queued)

- DESIGN 5.3 example wrote exact decimals unquoted, which is invalid under ADR 0028. Corrected in this wave, with one sentence stating the rule.
- DESIGN section 4 said PyIceberg 0.12 has `fast_forward_branch`. It does not (research [20261204-s6-s3-stand-in-candidates](../../research/20261204-s6-s3-stand-in-candidates/001-findings.md) I-009). Spike S6 moved `main` with `set_current_snapshot` after an ancestry check on all four stores. The PyIceberg row of DESIGN 4 is corrected in this pull request, after the review. DESIGN 8.2 describes fast-forwarding `main` as a behaviour, which still holds; spike S2 is briefed with this and decides the method.
- DESIGN 7.4: the poll DAG triggered by a landing event calls `k2e ingest`, which fetches and lands again; with an event on every manifest that never ends. The trigger should run `k2e ingest --no-fetch`. Queued for the M5 work plan.
- DESIGN documents no ingest fields for the `rba_table` and `apra_xlsx` archetypes. A contract cannot yet say what to fetch from the RBA or APRA. Needs designing before M1.6.
- `run_id` must be a UUID, because the OpenLineage event model (`Run`) raises on a run id that is not one. DESIGN 6.2 already makes run ids UUIDv7; DESIGN 7.3 does not say that lineage depends on it.
- New setting `K2E_LINEAGE_FILE` (default `build/openlineage/events.jsonl`). DESIGN 11.1 states it after the review fixes; section 13 does not list it yet.
- The contract models enforce about twenty rules DESIGN section 5 does not state. They are listed in [006-contract-model-readings.md](006-contract-model-readings.md), each marked for whether DESIGN should state it; four of them need the owner (W2-4). The review fixes changed some of them ([008-contract-model-readings-update.md](008-contract-model-readings-update.md)). DESIGN 5.2 now states one, a plain consequence of the licence gate: blank text is refused.
- The fixture sidecar file name (`<name>.sidecar.json`), its field names and the response-header allowlist were chosen by the task, because DESIGN 12.5 did not specify them. DESIGN 12.5 now states them, with the rest of the recorder's behaviour; M0.8b reads the same names.
- ADR 0028 says PyYAML is present only through pre-commit and yamllint. Since openlineage-python 1.55.0 it is also a runtime transitive (R-020). See "Queued amending ADRs".

## Queued amending ADRs

For a later wave. An Accepted ADR is not rewritten, so each needs an amending ADR.

- **ADR 0028**, the sentence "No code imports PyYAML. pre-commit ... and yamllint depend on it": PyYAML is also a runtime transitive of openlineage-python 1.55.0 (R-020). The ruff `TID251` message repeats the sentence and changes with it; the ban on `import yaml` stays.
- **ADR 0009**, "the OpenLineage client with file transport" in its decision and the "File transport" node in its diagram: since R-005, `k2e_lineage.emit` writes each event's JSON line with the library's event model and serialiser, and no client is used. Due before M7 at the latest, when M7.5 brings Marquez: it also says how the `k2e` events reach Marquez, which nothing does today.
- **ADR 0024**, the exemption for instrumentation metrics, stated by attribute and metric name: since R-027, `assert_emits_signals` exempts by meter scope (`opentelemetry.instrumentation.*`) and fails on any other step metric not named `k2e_*`.

## Owner decisions on this pull request

1. **ADR 0034**: accept RustFS as the local S3 stand-in (OT8), which M0.12 waits for. The optional conformance run against real S3 at gates is a separate approval, because it creates an AWS resource (W2-1).
2. **ADR 0035, as revised** after R-009, R-017, R-018 and R-019: accept store on change. Acceptance also approves the capture role's read access to the landing bucket, an AWS permission, and starts its 14 DESIGN.md and 14 PLAN.md edits (W2-2).
3. **Deny rules beyond O33** (W2-3): confirm or cut the extras that follow DESIGN 12.4; confirm or narrow `aws *`, which denies every AWS command to agents, reads included; accept the false positives listed; decide whether to add `gh run rerun`, `gh repo deploy-key add`, `gh repo create`, `gh release create`, `terraform state rm` and `terraform import`.
4. **Contract model readings** C2, C3, C5 and R16 (W2-4): confirm each, so DESIGN states it, or relax the models.
5. **1 MB as 1,000,000 bytes**: the recorder reads rule 7's "1 MB" as decimal, not 1 MiB (R-016), and DESIGN 12.5 records it as the recorder's current reading, pending this decision. Confirming it also needs CLAUDE.md rule 7 to say so, which only the owner edits.
6. **Python lock release age**, for the owner or the lead (R-020, not fixed): re-lock with uv's `exclude-newer` 14 days back, as DESIGN 12.5 sets for Renovate and pnpm, or record an exception per package.
7. **Numeric limits in the contract models** (R-033), enforced by the R-015 fix with no DESIGN text or owner decision behind them: `max_retries` at most 10; positive integers at most 2^31-1 (2,147,483,647); cron steps 1 to 99; `?` accepted in every cron field, where standard cron and Airflow accept it in the day fields only, if at all. Confirm, change or relax each; if `?` stays, restrict it to the day-of-month and day-of-week fields.

## Process notes

- M0.8a arrived as one commit, so history does not show its tests failing first (rule 2). The other tasks show test commits before implementation, though test logic was also changed inside implementation commits `2141b1b`, `7d7c997` and `d41cd57`, and three intermediate commits fail `uv sync --locked` (R-021). The review fixes kept test logic in test commits: each fix commit that touches a test removes only the strict `xfail` marker its test commit added, and no fix commit changes the lock. One fix test, `59eb3cb` (R-006), came after its fix, so it was not red first.
- The hook tests download hook environments on first use; after `make bootstrap` they run from cache. Before R-011, with an empty hook cache and no network, 9 of 19 failed, and the "fails on seeded violation" cases passed without proving anything, because the hook could not install. Now they skip on a cold cache, and a seeded failure counts only when the output names the seeded rule.
- mypy excludes `docs/research/`, which the plan did not list; `docs/research/20261204-sizing/size.py` has 34 `--strict` errors (R-011). The reason, that its scripts are kept as written as the record that cites them, is now in the config comment and the M0 plan note.
- Integration found three things the task agents could not see: the home-path hygiene test fired on the nonroot home path inside the Lakekeeper image (its service account; a narrow exception is recorded in the test), prettier and yamllint failed on spike files (now excluded, as ruff already was), and the verbatim DESIGN examples fail the YAML style rules (excluded, because a test keeps them byte-identical to DESIGN).
- The independent review found three faults that neither the task agents nor integration saw, all fixed before merge: the `commit-msg` hook was never installed, so local commits were not linted (R-001); `make ci PR_TITLE=...` ran shell commands when the title held a double quote, a backtick or `$(...)` (R-002); and an `openlineage.yml` in the working directory, or `OPENLINEAGE__*` variables, could silently drop or change lineage events (R-005).
- R-002, the lesson: the Makefile pasted an untrusted value into a recipe line, the fault DESIGN 12.5 already forbids in workflows (`${{ github.event.* }}` inside `run:`). No linter checks a Makefile for it. The rule now holds for recipes too: untrusted text reaches a recipe only as an environment variable that the shell quotes, and `test_make_ci_pr_title_executes_nothing` proves it for `PR_TITLE`.
- R-005, the lesson: the task wrapped a library client without checking what configuration the client reads on its own, and its tests passed because their environment had none. A client that reads files or environment variables is an untested input. The fix bypasses the client and writes the event line itself, and the test runs `emit` under seven hostile configurations.
- Found while committing the review fixes record: with both hook types installed (R-001), every hook without a `stages` key also runs at the `commit-msg` stage, because `.pre-commit-config.yaml` sets no `default_stages`. prettier is then given the message file, finds no matching file and fails, so every commit fails. `test_bootstrap_installs_both_hook_types` checks only that both hook files exist. The fix, `default_stages: [pre-commit]`, and a test that a commit succeeds with both hooks installed are for the lead; until then the documentation commits of this pass skip prettier with `SKIP=prettier`, after prettier passed at the `pre-commit` stage.
- Resolved by the lead after this record: `default_stages: [pre-commit]` added (commits a4c677e test, cf63a80 fix); `test_commit_msg_stage_runs_only_the_message_lint` failed before and passes after, and the fix commit itself went through both hooks with nothing skipped. The nonroot path exception in `tests/repo/test_tracked_files.py` is narrowed to `spikes/` (R-024).
- The spike S6 branch was built on the unsquashed wave 1 branch; its five commits were cherry-picked so that old history did not return.

## Verification status

- Run by the lead on the merged branch: `make bootstrap`, `make lint`, `make test` (275 passed, 98% coverage), `make ci`.
- Run after the review fixes, on `ccec7f2` with this record's documentation changes: `uv sync --locked`, `uv run pre-commit install-hooks`, `make lint` (every hook passed) and `make test` (497 passed, none skipped, 99% coverage).
- The independent review re-ran what could be re-run; its results are summarised below. Not re-run by it: the S6 tournament for SeaweedFS and Versity, arm64 hardware and GitHub-hosted runners, the S6 paper round, and live enforcement of every deny-rule form.

## After independent review

The [wave 2 review](../../reviews/20261204-m0-wave-2/001-review.md) gave **approve with changes**: 0 blockers, 9 majors (R-001 to R-009) and 18 minors (R-010 to R-027). R-001 to R-005 are to be fixed before merge; R-006 to R-008 cannot be reached while recording fails closed, so they may move to the M0.8b plan as its first failing tests; R-009 must be resolved before the owner accepts ADR 0035. Every check it could re-run reproduced. The overstatements it found in this record (R-022) are corrected above.

**Fixes.** Every finding has a row in [002-fixes.md](../../reviews/20261204-m0-wave-2/002-fixes.md). R-001 to R-005 are fixed before merge. R-006 to R-008 are fixed in this pull request rather than moved to M0.8b. R-009 is resolved in ADR 0035, ahead of the owner's decision. R-013, R-014 and R-015 are partly fixed, R-024 was partly fixed and is now fixed at `cf63a80`, R-020 is not fixed (owner decision 6), and R-010 is W2-4.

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

**Deny rules.** The review's lists of bypasses, gaps, inherent bypasses and false positives (R-003, R-013, R-014) are in its "Deny rules" section; their state after the fixes is in W2-3.

## After re-review

The [re-review](../../reviews/20261204-m0-wave-2/003-rereview.md) gave **approve with changes**, with no blocker. It re-ran every fix red and green and broke each on purpose: R-001 to R-009, R-011, R-012, R-016 to R-019 and R-022 to R-027 are fixed; R-010, R-013 and R-020 wait for the owner; R-014 and R-015 are partly fixed. It found two majors, both being fixed before merge, and six minors.

| ID | Severity | Finding | State |
|---|---|---|---|
| R-028 | major | With the `commit-msg` hook installed, git's own merge message is refused, which breaks the `git merge main` that rule 14 and O30 require | Being fixed before merge |
| R-029 | major | `gh -R <repo> pr merge` and `gh api --method Put` (mixed case) merge a pull request past the deny rules while the ruleset's approval is off | Being fixed before merge |
| R-030 | minor | Deny-rule gaps (`git push origin :branch`, `git subtree push`, `git send-pack`) and emulator blind spots; W2-3's inherent list names `env git ...`, which was refused live, and omits ANSI-C quoting and brace expansion | Open; W2-3's inherent list is to be corrected with the rule and emulator fix |
| R-031 | minor | The recorder's path check is not repeated before the writes, so a directory swapped during the fetch sends both files outside the golden root; names are case-sensitive | Before M0.8b enables recording |
| R-032 | minor | Periods in year 9999 (`9999-12-31`, `9999-W52`, `9999-D365`) crash the validator with `OverflowError` | Before M0.5 lint reads contracts |
| R-033 | minor | Numeric limits enforced with no DESIGN text or owner decision | Owner decision 7 |
| R-034 | minor | ADR 0035: a response byte-identical to a base 365 days old or older never converged and raised `PayloadLanded` daily; the diagram lacked the missing-blob edge; the encoding of the landed body was not stated | Fixed in ADR 0035 (`fe43fa2`): the identical case comes first and needs no age test, the diagram has both edges, and every hash and offset is over the body as landed, identity encoding requested |
| R-035 | minor | Documents out of step: the AWS rule count, R-024 and the R-001 regression still open in 002 and here, DESIGN 12.4's "AWS write commands", 12.5's 1 MB reading stated as settled, DESIGN 11.1's Marquez sink, PLAN's O39 row | Fixed in this record, 002 ("After re-review"), DESIGN 11.1, 12.4 and 12.5, and PLAN's O39 row. ADR 0009 is Accepted and is not rewritten; its amendment is queued above, due before M7 |

The re-review also notes that the ruff `TID251` message on PyYAML (R-020) can be corrected now, without waiting for the ADR 0028 amendment.

## After the re-review fixes

Dated 2026-12-04, added by the lead after merging the second fix round. `make lint` and `make ci` pass on the merged branch (847 tests, 99% coverage).

| Finding | State | Commits | Proof |
|---|---|---|---|
| R-028 | Fixed | 2f753f1, 93145cb | `test_merge_keeps_gits_message_through_the_installed_hooks` runs a real merge with both hooks installed; a bad ordinary message is still refused |
| R-029 | Fixed | 122f7e8, 85348ff | `gh -R` and `gh --repo` before the subcommand, and `gh api --method` in any case, are in the blocked cases |
| R-030 | Fixed | 122f7e8, 85348ff | Rules for colon-refspec deletes, `git subtree push` and `git send-pack`; the inherent list now drops `env git` (refused) and names ANSI-C quoting and brace expansion |
| R-031 | Fixed | e1bcfb1, 05c628a | Containment held at write time without following symlinks; names differing only by case refused |
| R-032 | Fixed | c6dd2b6, 1a82c02 | Year 9999 periods validate; a sweep of 8 years by 36 forms raises nothing but validation errors |
| R-033 | Owner decision 7 | none | Limits unchanged. `?` in cron fields is wrong against standard cron and Quartz; the lead recommends removing it |
| R-034 | Fixed in the ADR | fe43fa2 | ADR 0035: identical bytes are seen with no age test |
| R-035 | Fixed | 92b44b1, 897cd99, 3d669b9, abf1d7c | Records and DESIGN corrected |
| R-020 | Partly | 52d0398 | Ruff message corrected; the ADR 0028 sentence waits for an amending ADR |

Deny rules after this round: 79, still only `permissions.deny`. The reviewer's proposed rule for colon-refspec deletes would never have fired, because a rule ending in `:*` is read as the legacy prefix form; the rule used ends in `:**`, and a test refuses any rule in the legacy form. New false positives: `gh --version` and `gh --help` (use `gh version`, `gh help`), `gh -R <repo> ...` before the subcommand (put it after), and every `gh api --method GET` (drop the flag).

Not yet independently confirmed: this round. A confirmation pass on R-028 and R-029 follows.
