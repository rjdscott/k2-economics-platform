# Re-review: M0 wave 2 (pull request 3, `feat/m0-wave-2`), fixes for R-001 to R-027

- Date: 2026-12-04
- Practice: peer-review
- Status: Final (verdict: approve with changes)
- Author: independent re-reviewer agent (Opus), not the author of 001 or of any fix; briefed with the commit range and the rules, with 002 as claims to check. Two forked helpers of this reviewer checked the documents (part 5) and the deny rules (part 3) in parallel; every finding taken from them was re-checked against the files or re-probed before it was recorded here.
- Links: [pull request 3](https://github.com/rjdscott/k2-economics-platform/pull/3); [001-review.md](001-review.md); [002-fixes.md](002-fixes.md); [007-wave-2-findings.md](../../plans/20261204-m0-foundations-and-spikes/007-wave-2-findings.md); [008-contract-model-readings-update.md](../../plans/20261204-m0-foundations-and-spikes/008-contract-model-readings-update.md); [ADR 0035](../../adr/0035-store-landed-response-on-change.md); shape follows [the wave 1 re-review](../20261204-m0-wave-1/003-rereview.md)

## Scope

- Change: the fixes `de95ce4..0d4176e` (47 commits, 31 files), read in the context of `origin/main...0d4176e`.
- Base SHA: `de95ce41880abfcbf4b26eec27e10ccf3286b1c9` (001's record on top of the reviewed head `ddf1b13`; merge base with `main` still `14fa148`) / Head SHA: `0d4176e177c62e36d17924f36b524939f32bf2bc` (equal to `origin/feat/m0-wave-2`).
- Intent: fix R-001 to R-027 as recorded in 002, plus the later commit-msg stage fix (`a4c677e`, `cf63a80`).
- Method: every run happened in a scratch clone outside the repository, deleted afterwards. Mutations were made in that clone and restored with `git checkout --` after each run.

## Tests-first evidence

Each test commit and its fix commit were checked out in the scratch clone and the named tests run (`uv run --offline pytest -q -p no:cacheprovider -m "not integration" <tests>`). A strict `xfail` that reports `xfailed` means the test failed.

| Finding | Test commit | Result there | Fix commit | Result there |
|---|---|---|---|---|
| R-001 | `aba6fb9` | 1 xfailed (strict) | `c617ed8` | 1 passed |
| R-001 regression (commit-msg stage) | `a4c677e` | 1 failed | `cf63a80` | 1 passed |
| R-002 | `aba6fb9` | 8 xfailed | `4e2082f` | 8 passed |
| R-003 | `11ed92e` | 95 passed, 65 xfailed | `e3dc28e` | 159 passed, 1 xfailed (the CODEOWNERS case, fixed next) |
| R-014 CODEOWNERS | `11ed92e` | 1 xfailed | `c149ea6` | 1 passed |
| R-004 | `6b94bf6` | 8 failed, 125 passed | `aa36d03` | 133 passed |
| R-005 | `6b3ccc4` | 7 failed, 2 passed | `3c7e2e6` | 9 passed |
| R-027 | `2af998c` | 4 failed, 14 passed | `06fc283` | 18 passed |
| R-006 | `c7f8c78` | 9 failed, 34 passed | `a884a1e` | 43 passed; `59eb3cb` came after the fix and was never red (002 says so) |
| R-007 | `71d97dd` | 9 failed, 44 passed | `4e7d718` | 53 passed |
| R-008 | `df0c857` | 6 failed, 53 passed | `7ba35cd` | 59 passed |
| R-016 | `03b6589` | 14 failed, 61 passed | `fc2d297` | 75 passed |
| R-015 | `cc2265e` | 44 failed, 154 passed | `807c596` | 198 passed |
| R-012 | `a107cc5` | 1 xfailed | `50c809a` | 1 passed |
| R-011 | `188e194` | 17 passed (a test-only tightening; its red is shown by mutation below) | | |

Every fix commit that touches a test only removes the strict `xfail` marker its test commit added, except `cf63a80`, which also narrows `CONTAINER_HOME_PATHS` in `tests/repo/test_tracked_files.py`; that narrowing is the R-024 fix itself (see R-035).

### Each fix broken on purpose

Made at the head in the scratch clone, the named test run, then restored.

| Mutation | Result |
|---|---|
| R-001: drop `default_install_hook_types` | `test_bootstrap_installs_both_hook_types` fails |
| R-001: drop `default_stages` | `test_commit_msg_stage_runs_only_the_message_lint` fails |
| R-002: old recipe `--title "$(PR_TITLE)"` | 8 of 8 `test_make_ci_pr_title_executes_nothing` cases fail |
| R-002: keep `override` but drop `$(value ...)` | 4 of 8 fail (the `$(shell ...)` cases) |
| R-003: remove one of `gh pr -R* merge*`, `git -* push *`, `gh api *-iX*`, `git push -d*`, `gh alias set *`, `git remote set-*` | 3, 9, 2, 2, 1 and 1 enforcement cases fail |
| R-004: `_not_blank` accepts anything | 6 blank cases fail |
| R-005: `emit` through `OpenLineageClient` with the file transport again | 7 ambient-configuration cases fail |
| R-006: containment check by `is_relative_to` instead of "no symlink"; `wb` instead of `xb`; no cleanup; `.sidecar.json` names allowed | 2, 2, 2 and 1 cases fail |
| R-007: no parameter check; no userinfo check | 8 and 2 cases fail |
| R-008: `trim_csv` re-serialises with `csv.writer` | 5 of 5 byte cases fail |
| R-011: yamllint without `--strict` | the yamllint seed fails |
| R-011: mypy hook entry without `--strict` | survives, because `pyproject.toml` has `strict = true`; with `strict = false` as well, the mypy seed fails. Equivalent mutant, not a gap |
| R-012: no `unwrap` | the git-subject test fails |
| R-016: `build_opener()` without `_HttpsOnlyRedirects`; any 2xx accepted | 2 and 3 cases fail |
| R-027: filter by `k2e_` name again, not by meter scope | 4 cases fail |
| R-015: no `from` before `to` check; any decimal accepted | 1 and 6 cases fail |
| R-015: drop the `(?!0000)` look-ahead | survives, because `date(0, ...)` already refuses year 0000. Equivalent mutant, not a gap |

## Checks run

All at `0d4176e` in the scratch clone.

| Check | Result |
|---|---|
| `uv sync --locked`, `uv lock --check`, `pnpm install --frozen-lockfile` (pnpm 12.22.0) | exit 0; "Lockfile passes supply-chain policies" |
| `make bootstrap` | exit 0; `.git/hooks` holds `pre-commit` and `commit-msg` |
| Commit after bootstrap with `feat(core): add a scratch file` (staged `.py`, `.yaml`, `.json`, `.md`) | committed; every hook ran, prettier passed, commit message lint passed |
| Commit with `updated stuff` | refused by commit message lint, exit 1 |
| Commit with `Revert "..."` and `fixup! ...` subjects | committed |
| `git merge --no-edit <branch>` (git's default message) | refused by commit message lint (R-028) |
| `make lint` | every hook passed |
| `make test` | 498 passed, none skipped (497 in 002 plus `a4c677e`) |
| `make ci`, and `make -o lint -o test ci PR_TITLE='feat(m0): wave 2 foundations'` | exit 0 |
| Hook tests with an empty `PRE_COMMIT_HOME` and the proxy pointed at a closed port | 11 passed, 20 skipped with the stated reason; nothing fetched |
| Coverage by package (`--cov=packages`) | `k2e-cli` 100%, `k2e-contracts` 100%, `k2e-lineage` 100%, `k2e-observability` 91.6% (`__init__.py` 78%, `testing.py` 99%); total 99%; all above 85% |
| Hygiene over all 280 tracked files | no bytecode, no `.coverage`; no email address in any file; no home path outside `spikes/` (only the container `nonroot` path, now allowed only there); no secret patterns (GitHub, AWS, Slack, OpenAI, Anthropic, Google key forms, private key blocks, key and token assignments) apart from the run-time-assembled test seed; no binary file apart from the empty `py.typed` markers |
| Commits `origin/main..HEAD` | author and committer are the GitHub noreply identity; no trailer, no `Co-authored-by`, no email in any message (O42) |
| DESIGN 5 examples | `test_example_is_verbatim_from_design` and `test_valid_example` pass: still byte-identical and valid |
| Dashes | no em-dash or en-dash in any added line of `origin/main...HEAD` |
| LOG files | `docs/adr`, `docs/research`, `docs/reviews`, `docs/spikes`: rows only appended (7, 1, 2, 2), none edited or removed |
| Mermaid | nine new or changed blocks read: valid types, quoted labels, no `end` ids; names and order agree with the prose (ADR 0035 notes in R-034) |

### Attacks on the fixes

- **`PR_TITLE` (R-002).** A probe Makefile with the branch's two header lines printed what the recipe receives, by argument and by environment, for 14 titles: `$$`, `%`, `$(shell touch ...)`, `$$(touch ...)`, `${HOME}`, `$(value HOME)`, `$(eval ...)`, `#`, `;$(info ...)`, `=`, `:=`, a trailing backslash, a quote, and an embedded newline. Each arrived byte for byte; no canary file was created. A title starting with a dash (`-h`, `--range=HEAD`) makes the linter exit 2, so it fails closed. A title with one trailing newline passes (`$` matches before it); GitHub titles cannot contain one, so this is a note.
- **Lineage `emit` (R-005).** The line equals what `FileTransport(append=True)` writes for the same event, byte for byte, and is pure ASCII (non-ASCII is escaped), so the file encoding cannot change it. Eight processes appending 200 events of about 70 KB each gave 1,600 lines, all valid JSON. A fragment left by a crash mid-write joins the next event's line, so that event is lost (note: the library's transport behaves the same).
- **`trim_csv` (R-008).** Lone CR, mixed endings, CR inside a quoted field, a line break inside a quoted header, header only, no final line break and a BOM before CRLF all keep the original bytes. Empty input and a BOM alone are refused ("header row index is beyond the end"). cp1252 and UTF-16 are refused, never mangled. Blank lines in the data section are dropped (they are not records), and an unbalanced quote keeps the rest of the file as one record. Notes only.
- **Fixture paths (R-006).** A symlink planted at the source directory during the fetch sends both files outside the golden root (R-031). `x.Sidecar.json`, `Data.CSV` beside `data.csv` and `trail.` are accepted names (R-031). A cleanup after a failed sidecar write removes the payload by path, so a file another writer put at that path in between is removed too (note). A failed write leaves the empty source directory (note).
- **URL refusals (R-007).** No false refusal for the parameters the repository's research and DESIGN name for ABS, OECD, BIS, ECB, Eurostat and RBA (`startPeriod`, `endPeriod`, `detail`, `dimensionAtObservation`, `updatedAfter`, `lastNObservations`, `firstNObservations`, `includeHistory`, `format`, `compressed`, `lang`, SDMX 3.0 `c[...]`, `attributes`, `measures`, `asOf`, Eurostat's `sinceTimePeriod`, and an RBA cache-busting `v`); the SDMX key is in the path, so `key` never needs to be a parameter. Refused, and named in the error: `key`, `keyFamily` (SDMX 2.0), `tokenise`, and a `c[...]` filter on a component whose id contains one of the substrings, such as `c[PASS_TYPE]`. No documented parameter of the six publishers is refused (checked from the repository's records and the SDMX REST parameter names, not by contacting any publisher). Not caught (notes): a credential after a `;` separator, a credential in the path, and a fragment such as `#token=...`, which is never sent but is written verbatim into the sidecar's `request.url`.
- **Contract models (R-015).** Accepted as they should be: SDMX keys with empty positions (`1....`), `+` (`1.10001+10002.10.50.Q`), `@`, `$` and `-` in codes; periods `2025-A1` to `2024-D366`, ISO weeks the year has; cron `0 2 * * MON-FRI`, `0 0 * * 0-7`, `5 4 ? * sun`. Refused: SDMX 3.0 key syntax (`*` wildcards, `,` for OR), `ALL`, Quartz cron (`L`, `W`, `#`), `@daily`, `*/0`, `SAT-SUN`, double spaces. The SDMX 3.0 refusal is right while every v1 source uses REST 1.x key syntax (DESIGN 7.1); 008 should say the key is in that syntax (note). `9999-12-31`, `9999-W52` and `9999-D365` crash the validator with `OverflowError` (R-032). `*/90` in the minute field and `0 0 31 2 *` are accepted (notes).
- **ADR 0035 (R-009, R-017 to R-019).** See "ADR 0035, attacked again" below.

## Deny rules

Syntax against the Claude Code permissions documentation (fetched 2026-12-04, https://code.claude.com/docs/en/permissions): all 81 rules are well formed (`Bash(...)` with `*`, no legacy `:*`; `Edit(/build/**)` is anchored at the project root and covers Write). The documentation's own example of a deny rule is `Bash(aws *)`.

Bypasses from 001, retried. "Live" means probed in this session under the repository's rules with harmless arguments (`--help`, a nonexistent repository or host); the rest were evaluated with the repository's emulator and one written from the documentation.

| Form | Now |
|---|---|
| `gh pr -R <repo> merge`, `gh pr --repo <repo> merge` | denied (live) |
| `gh api -iX PUT`, `gh api -if ...` | denied (live) |
| `gh alias set pm 'pr merge'` | denied; aliases already in config stay inherent |
| `gh workflow -R <repo> run` | denied |
| `git push -uf`, `git -c k=v push --force`, `git --git-dir=.git push`, `git --no-pager push origin main`, `git push -d` | denied |
| `git --git-dir=.git config`, `git remote set-url` | denied |
| `git branch --set-upstream-to` | open; listed as inherent |
| `gh run rerun`, `gh repo deploy-key add`, `gh repo create`, `gh release create`, `terraform state rm`, `terraform import` | open; listed in 007 W2-3 for the owner |
| `terraform -chdir=infra apply`, `tofu -chdir=infra destroy`, AWS global options and write verbs | denied |
| Absolute path, `sh -c`, `python3 -c`, `curl` with a token, variables, implicit and glob refspecs, `git push -uvfq`, `git push -ud` | open, inherent, listed |
| Quoting | not a bypass: `"HEAD:main"`, `ma''in`, `ma\in`, a subshell, `timeout 5 git push ... main` and `env git push ... main` were all refused live |

New bypasses: R-029 (major, live) and R-030 (minor). Inherent, at the matcher level: ANSI-C quoting (`git $'config' --get core.bare` ran live; `gh pr $'merge' --help` ran) and brace expansion get past every rule.

False positives, none of which blocks work agents must do under CLAUDE.md:

| Command | Denied | Way round |
|---|---|---|
| `git push -u origin feat/add-pdf` (any dash option with a branch ending in `f`, from `git push -*f`) | yes | `git push origin <branch>`; `git branch --set-upstream-to` is allowed |
| `git -C <worktree> push -u origin feat/x` | yes | `cd` first |
| `git config --get user.name` | yes (live) | `git var` |
| `gh api -X GET ... -f q=v`, `gh api graphql` reads | yes | query string in the path, no `-X` |
| `git -c core.pager=cat log` | yes | `git --no-pager log` |
| `aws s3 ls`, `aws sts get-caller-identity` | yes | none needed by agents (below) |

Allowed as required: `git push -u origin feat/x`, `feat/m0-wave-2`, `feat/maintenance`, `fix/domain-model`, `feat/remain`; `gh pr create --base main ...` (a title containing "merge main" included); `gh pr view`, `diff`, `checks`; `gh run list`, `view`; `uv sync --locked`, `uv run pytest`; `make lint`, `make test`, `make ci`; `git commit -m`; `git merge main` and `git merge origin/main` (the deny rules allow them; the commit-msg hook then refuses the default message, R-028); `git fetch`, `status`, `log`, `diff`, `switch -c`, `worktree add`; `gh api` GET reads without `-X`.

**`aws *`.** It denies every AWS CLI call, reads included, and an allow rule cannot re-open one. It does not block work agents must do: `make test-private` is matched as `make ...` (and the owner runs it with owner credentials), the ADR 0017 capture runner runs outside agent Bash, and Terraform plans run in CI. It is weak as a control (`uv run aws ...`, an absolute path or a boto3 script pass) but fails closed. Acceptable in the interim; it is an owner decision (007 W2-3, owner decision 3), and DESIGN 12.4 still says "AWS write commands" (R-035).

**Emulator.** It matches the documentation on separators, the single trailing ` *` relaxation and heredoc bodies. It does not strip the documented wrappers (`timeout`, `time`, `nice`, `nohup`, `stdbuf`, `command`, `builtin`, `noglob`, bare `xargs`; `env` is stripped live too), does not look inside `( )` or `$( )`, does not remove quotes, and splits on separators inside quotes. No current BLOCKED or ALLOWED case is wrong because of this, but the tests cannot catch the class of R-029 (R-030).

## ADR 0035, attacked again

The splice is sound and lossless. Two responses with equal `stable_hash` have identical bytes outside the declared spans (SHA-256 over the form id and each segment's length and bytes; a field missing, repeated or over 256 bytes gives no stable form). So the seen response is exactly the base blob with each recorded blob span replaced by the response's recorded value, and the land-time check of `response_sha256` makes any fault in the finder cost storage, never bytes. The read path needs only the manifest and the blob.

| Attack | Result |
|---|---|
| Spans that overlap, fall outside the blob or are out of order | refused by the read path, never served; land time cannot produce them for distinct JSON values |
| Two volatile fields adjacent | an empty segment between them; its length is hashed, so boundaries stay unambiguous |
| Value length differs between base and response (for example more fractional seconds in `meta.prepared`) | the splice replaces by span; the result's length is checked against `response_bytes` |
| Base older than 365 days | stored afresh; but for a byte-identical response the put is a no-op on the same key, so the age never resets (R-034) |
| Base manifest missing | stores; a seen manifest already copied the blob spans, so losing a base manifest later does not affect any rebuild |
| Base blob missing | stores (prose and tests); the diagram's READ node has no such edge (R-034) |
| Response whose volatile field is absent | no stable form, stored |
| Compressed transfer encoding | not stated whether spans and hashes are over the decoded body; a body landed still gzip-encoded has no findable field, so it fails safe and saves nothing (R-034, note) |
| Diagram against prose | same four conditions in the same order; READ lacks the missing-blob edge and the no-stable-form STORED path shows spans (R-034) |
| Amendments to 0015, 0017, 0018 | complete for what those ADRs say; 0013 and 0009 are reasoned "not amended", which holds because rows keep `fetch_id` |

## Status of R-001 to R-027

| ID | Status | Evidence |
|---|---|---|
| R-001 | fixed | Both hook types installed by `make bootstrap`; a valid commit succeeds and a bad one is refused after bootstrap; both mutations caught. The fix introduced R-028 |
| R-002 | fixed | 14 hostile titles reach the linter verbatim by argument and environment; two mutations caught; red at `aba6fb9` |
| R-003 | fixed for every reported form | Retried live and emulated; six rule removals caught. The same class has two new live bypasses (R-029) |
| R-004 | fixed | Blank title and evidence refused; mutation caught. A zero-width space still counts as text (note) |
| R-005 | fixed | No client; the line equals the file transport's; 8 x 200 concurrent large appends intact; mutation caught |
| R-006 | fixed for the reported cases | Name checked before the fetch, exclusive creation, all-or-none; four mutations caught. The check is not repeated after the fetch (R-031) |
| R-007 | fixed | Userinfo and credential-like names refused before the fetch and after a redirect; no documented publisher parameter refused; mutations caught. Fragment and `;` notes above |
| R-008 | fixed | Original bytes kept in every case tried; mutation caught |
| R-009 | fixed (ADR text) | Splice over recorded offsets, no finder on the read path; sound under the attacks above |
| R-010 | deferred, owner | C2, C3, C5 and R16 in 007 W2-4; models unchanged meanwhile |
| R-011 | fixed | Strict-only seeds, named rules, skip on a cold cache (20 skipped, nothing fetched); yamllint mutation caught; mypy needs both strict switches dropped, as it should |
| R-012 | fixed | `Revert "..."` and `fixup!`, `squash!`, `amend!` pass locally, never as a title; mutation caught. git 2.43's `Reapply "..."` (revert of a revert) is still refused (note) |
| R-013 | partly; deferred, owner | Nothing narrowed; every false positive recorded with its way round; 007 W2-3 for the owner |
| R-014 | partly | Heredoc, single-wildcard relaxation, pinned owner and named CODEOWNERS paths done; `Edit` rules for generated paths wait for M0.4b; emulator departures remain (R-030) |
| R-015 | partly | Most bounds added and tested; `-0` and a far-future `confirmed_on` still accepted (008 says so); new crash on year 9999 periods (R-032); new bounds with no owner decision (R-033) |
| R-016 | fixed, `rba_table` row-range trim due in M0.8b | Redirect host and scheme, status 200 only, size, headers, `content-length`, golden root; mutations caught. "1 MB is 1,000,000 bytes" awaits the owner (R-035) |
| R-017 | fixed (ADR text), with R-034 | 365-day base age keeps a seen fetch's bytes locked for at least nine years, except when the response is byte-identical to its base |
| R-018 | fixed (ADR text) | Forms in `k2e-core`; the read path reads no form |
| R-019 | fixed (ADR text) | "Not amended" reasoning holds; 007 says 14 DESIGN edits |
| R-020 | not fixed; deferred, owner | No lock change; the ruff `TID251` message still says PyYAML comes only through pre-commit and yamllint (`pyproject.toml:51`), which can be corrected now without the ADR amendment |
| R-021 | no change requested | Fix commits kept test logic in test commits, apart from `cf63a80`'s test narrowing, which is the R-024 fix |
| R-022 | fixed, with stale lines | Overstatements corrected; 007:144 still says R-024 is partly fixed (R-035) |
| R-023 | fixed | M0.18, M0.12, spikes paragraph and diagram, O31 to O44 against 004 to 006: none invented or missing; O39's "carried out under O44" overstates (R-035) |
| R-024 | fixed | `CONTAINER_HOME_PATHS = ("spikes/",)` at `cf63a80`; no other tracked file holds the path; 002 and 007 still call it partly fixed (R-035) |
| R-025 | fixed | Speed note in the S6 results |
| R-026 | fixed | "About 1 s" with the spread, in the results and ADR 0034 |
| R-027 | fixed (test helper) | Exempt by meter scope; mutation caught. A step could still exempt itself by naming its meter `opentelemetry.instrumentation.*` (note); no runtime View, as 002 says |

## Findings

| ID | Severity | Location | Problem | Requested change |
|---|---|---|---|---|
| R-028 | major | `ops/scripts/commit_msg_lint.py:52-54` (file mode), installed as the `commit-msg` hook by the R-001 fix | With the `commit-msg` hook now installed, git's own merge message is refused: in a scratch clone after `make bootstrap`, `git merge --no-edit <branch>` failed with "not a Conventional Commit ... \"Merge branch 'review/side' into review/scratch\"" and left the merge uncommitted. Rule 14 and O30 tell agents to update a stale branch with `git merge main`; `git pull` does the same. Range mode already skips merges (`--no-merges`), so CI never needs them linted; the local hook only adds friction and a reason to reach for `--no-verify`. This branch's own `merge: ...` subjects (not a lint type) show the lead working round it | Skip merge commits in file mode as range mode does: return 0 when `git rev-parse -q --verify MERGE_HEAD` succeeds (or the subject matches git's `Merge (branch\|remote-tracking branch\|tag\|commit) ` forms). Test: in a scratch repository after the hook install line of `make bootstrap`, `git merge --no-ff --no-edit topic` succeeds and a normal commit with a bad message is still refused. Fix before merge |
| R-029 | major | `.claude/settings.json`; `tests/repo/test_review_enforcement.py` BLOCKED | Two live bypasses of the O33 block on merging, in R-003's class. (1) Options before `pr`: `gh -R <owner>/<repo> pr merge <n>` and `gh --repo ... pr merge <n>`. Live, `gh -R nosuch/none pr merge --help` was allowed and `gh -R nosuch-owner-zz/none-zz pr view 1` resolved that repository, so gh 2.45 parses it; the same position gets past `gh secret *`, `gh variable *` and `gh workflow -R*`. (2) `gh api --method Put` (or `Post`, `Patch`, `Delete`, and `--method=Put`): the eight `--method` rules cover only all-upper and all-lower case; live, with `GH_DEBUG=api` against an invalid host, gh sent `> PUT /api/v3/...`. While the ruleset's required approval is off (ADR 0022 interim) and agents push as the owner, `gh api --method Put repos/<owner>/<repo>/pulls/3/merge` would merge | Add `Bash(gh -*)` (way round for `gh --version`: `gh version`) and replace the eight `--method` rules with `Bash(gh api *--method*)` (a GET needs no flag; move `gh api --method GET ...` from ALLOWED to FALSE_POSITIVES). Add `gh -R o/r pr merge 3`, `gh --repo o/r pr merge 3`, `gh -R o/r secret set X`, `gh api --method Put ...` and `gh api --method=Patch ...` to BLOCKED. Fix before merge |
| R-030 | minor | `.claude/settings.json`; `tests/repo/test_review_enforcement.py` docstring and emulator; 007 W2-3 | Remaining gaps and test blind spots: `git push origin :feat` deletes a remote branch while `--delete` and `-d` are denied (allowed live and deleted the branch of a local scratch bare repository); `git subtree push` and `git send-pack --force` push with no rule (send-pack cannot use https, so not this origin today); `gh repo set-default`, `git maintenance register` and `gh auth setup-git` write git configuration and are not in the docstring; ANSI-C quoting `$'...'` and brace expansion get past every rule (live) and are not listed as inherent; the docstring and 007:81 list `env git ...` as a bypass, but `env git push ... main` was refused live. The emulator strips no wrappers, does not look inside `( )` or `$( )`, removes no quotes and splits inside quotes, so it cannot catch R-029's class | Add `Bash(git push * :*)`, `Bash(git subtree push *)`, `Bash(git send-pack *)`. Correct the docstring and 007's inherent list. Teach the emulator the documented wrappers, quote removal and subshells, with one case each |
| R-031 | minor | `packages/k2e-cli/src/k2e_cli/fixtures.py:170-207, 229, 274-276` | The containment check runs before the fetch and is not repeated before the writes. A fetcher that replaced `<root>/abs` with a symlink to another directory (the real fetch may take up to 30 s) got both `x.csv` and its sidecar written outside the golden root; the same when the source directory first appears as a symlink during the fetch. `open("xb")` refuses only a final-component symlink. The module docstring's invariant "through no symlink" is therefore not held at write time. Also, names are case-sensitive: `x.Sidecar.json` is accepted, and `Data.CSV` beside `data.csv` both record, which collide on a case-insensitive checkout; `trail.` is accepted | Repeat `_output_paths` after `mkdir`, immediately before `_create_all`, and create each file with `os.open(name, O_WRONLY \| O_CREAT \| O_EXCL \| O_NOFOLLOW, dir_fd=...)` on a source directory opened with `O_DIRECTORY \| O_NOFOLLOW`. Allow only lower-case names (or refuse a case-insensitive `.sidecar.json` ending and a trailing dot). Test with a fetcher that swaps the directory. Before M0.8b enables recording |
| R-032 | minor | `packages/k2e-contracts/src/k2e_contracts/models.py:129-165, 388-402` | `_period_span` adds a day or a week to the start date, so `9999-12-31`, `9999-W52` and `9999-D365` raise `OverflowError`, which `suppress(ValueError)` does not catch and pydantic does not turn into a validation error: `Dataset.model_validate` crashes. `to: "9999-12-31"` with a `from` crashes `_from_not_after_to` the same way. `9999`, `9999-12` and `9999-Q4` are refused with the period message, and `9998-12-31` is accepted. Before R-015 the value was accepted; now `k2e contracts lint` (M0.5) would crash on it rather than report it | Catch `OverflowError` with `ValueError` in `_period` (and in the `Periods` check), or compute the end of a period without passing `date.max`. Decide whether year 9999 is a valid bound. Tests for the three values and for `to: "9999-12-31"` |
| R-033 | minor | `models.py:186-198, 284, 368`; `008-contract-model-readings-update.md` "Added, with no row in 006" | The R-015 fix enforces numbers no DESIGN text or owner decision gives: `max_retries` at most 10, positive integers at most 2^31-1, cron steps 1 to 99, and `?` accepted in every cron field (standard cron and Airflow accept it in day fields only, if at all). 008 lists them as input for the DESIGN 5 update, but unlike C2, C3, C5 and R16 they are not in the owner queue, and they are already enforced | Add them to 007's owner decisions beside W2-4 (or relax them until decided); restrict `?` to the day-of-month and day-of-week fields if it stays |
| R-034 | minor | `docs/adr/0035-store-landed-response-on-change.md:37, 41, 43, 44, 47-73` | (1) For a response byte-identical to its base, a base 365 days old or older fails the age test, the conditional put is a no-op on the same key, and the blob's `Last-Modified` never moves. From then on every fetch of that request is `stored: true` and emits `PayloadLanded`: daily, for an unchanged RBA or APRA table or any byte-stable format. That contradicts "the Airflow landing asset moves only when content changes" and skews the stored and seen counts; the age rule cannot renew Object Lock for identical bytes anyway, as the ADR says. (2) The flowchart's READ node has no edge for a missing base blob, which the prose and tests store, and its STORED node shows spans on the no-stable-form path, where the prose says `volatile` is empty. (3) The ADR does not say whether offsets and hashes are over the content-decoded body; a gzip body landed as received has no findable field, so it fails safe but saves nothing | Apply the age test only when `response_sha256` differs from the base `payload_id` (identical bytes are seen, as raw-hash keys already share the blob), or set `stored` from whether the conditional put created the object and derive `PayloadLanded` from that. Add `READ -->\|"blob missing"\| PUT` and say "volatile empty" for the no-form path. State that landing and the spans are over the identity-encoded body. Before the owner accepts ADR 0035 |
| R-035 | minor | `002-fixes.md:9, 17, 19, 40, 56, 58`; `007-wave-2-findings.md:78, 81, 144`; `docs/DESIGN.md:1419, 1684, 1733, 1755`; `docs/adr/0009-*.md:28, 43`; `docs/PLAN.md:634` | Documents not in step with the code or with pending decisions. 002:19 and 007:78 say one `aws *` rule replaced 17 AWS rules; `de95ce4` had 15, and other changes added 11. R-024 is fixed at `cf63a80`, but 002:40 says partly fixed, 002:58 still lists it for the lead and 007:144 says partly; 002:17 and 56 still list the R-001 regression as open while 002:57 records it fixed; 002:9's commit range leaves out `a4c677e` and `cf63a80`. DESIGN 12.4 and its rule table say the deny rules cover "AWS write commands"; `Bash(aws *)` denies every `aws` command, pending the owner. DESIGN 12.5 states "1 MB is read as 1,000,000 bytes" as settled while 007 owner decision 5 is open. ADR 0009 (Accepted) still says "the OpenLineage client with file transport" and DESIGN 11.1 says events are "sent to Marquez when `up-obs` runs", but `emit` uses no client and nothing sends to Marquez; 007 only queues the amendment. PLAN's O39 row says "carried out under O44", but O44 records that pull request 2 merged with the setting still off | Correct each line: 15 rules; R-024 and the R-001 regression fixed; the range widened; "every `aws` command (owner to confirm)"; "1 MB read as 1,000,000 bytes, pending owner decision 5"; say how Marquez will get events once `up-obs` exists and propose the 0009 amendment before M7 at the latest; O39 "not met before the merge; enabled afterwards under O44" |

Notes, no change required: a crash mid-write leaves a lineage fragment that swallows the next event's line; a title with one trailing newline passes the linter; the credential check misses `;`-separated parameters, path credentials and fragments (a fragment reaches the sidecar); a zero-width space counts as text in `evidence`; a step can exempt its metrics by naming its meter `opentelemetry.instrumentation.*`; `trim_csv` refuses non-UTF-8 CSV, and RBA's CSV encoding is unverified for M0.8b; the redirect handler allows a port change on the same host; `https://:@host` (empty userinfo) is accepted; `git revert --no-edit` does not run the `commit-msg` hook at all, and a revert of a revert (`Reapply "..."`) fails range lint.

## Rules and definition of done

| Item | Met | Evidence |
|---|---|---|
| Rule 1, contracts are the source of truth | yes | No generated files; `Edit(/build/**)` kept |
| Rule 2, TDD | yes | Every fix has a red test commit before it (table above), except `59eb3cb`, which 002 discloses; no temporal logic changed |
| Rule 3, invariants | yes, on paper | ADR 0035's splice keeps invariants 1 and 5; R-034 concerns events and counts, not bytes |
| Rules 4 to 6 | n/a | No DAGs, core pipeline or adapters |
| Rule 7, golden fixtures and no network in tests | yes | Hook tests skip on a cold cache; recorder still fails closed; trims keep publisher bytes; R-031 before M0.8b |
| Rule 8, strict typing | yes | `mypy --strict` in `make lint`; `docs/research/` exclusion recorded |
| Rule 9, ADR for a new dependency | yes | No dependency added; `uv.lock` unchanged in the fixes; R-020 deferred |
| Rule 10, observability | yes | Lineage cannot be dropped by ambient config; unprefixed step metrics fail the helper; docs drift in R-035 |
| Rule 11, licence and access gates | yes | Blank evidence refused (R-004) |
| Rule 12, security | partly | `PR_TITLE` injection closed; credentials refused; path race in R-031 |
| Rule 13, one writer, no rollback | n/a | |
| Rule 14, merge policy | partly | Nothing pushed to `main`; the deny rules backing it have two live merge bypasses (R-029), and the hook refuses the default `git merge main` (R-028) |
| Ask before | yes | No AWS call, no repository setting, no publisher request in the fixes or this review |
| DoD: tests first, coverage at or above 85% | yes | 498 passed; lowest package 91.6% |
| DoD: lint and types clean | yes | `make lint`, `make ci` exit 0 |
| DoD: contracts valid, `k2e contracts diff` | n/a | No contracts yet (M0.4b) |
| DoD: OpenAPI diff | n/a | |
| DoD: signals for new pipeline steps | n/a | No pipeline step |
| DoD: docs and ADRs updated | partly | R-035 |
| DoD: no secrets, no unpinned dependencies | yes | Scans above; locks unchanged and checked |
| Peer-review DoD: Mermaid where a record shows flow or structure | yes | Nine blocks; R-034 on ADR 0035's diagram detail |
| Peer-review DoD: LOG files append-only | yes | Rows only appended |

## Verdict

Approve with changes. R-001 to R-009, R-011, R-012, R-016 to R-019 and R-022 to R-027 are fixed, each proven by a test that fails when the fix is broken; R-010, R-013 and R-020 wait for the owner; R-014 and R-015 are partly fixed as recorded. No blocker.

Must be fixed before merge:

- R-028: the commit-msg hook refuses git's default merge message, which breaks the required `git merge main` (a regression of the R-001 fix).
- R-029: `gh -R <repo> pr merge` and `gh api --method Put` merge a pull request past the deny rules, while the ruleset's approval is off.

Not required before merge: R-030, R-033 and R-035 can land in this pull request or the next wave's plan, each with an owner named; R-031 before M0.8b enables recording; R-032 before M0.5 lint reads contracts; R-034 before the owner accepts ADR 0035.

## Not checked

- Live push, force-push and merge forms were never run against GitHub; push forms were emulated, and merge forms were probed only with `--help`, a nonexistent repository or an invalid host.
- No publisher was contacted: the parameter names come from the repository's records, DESIGN and the SDMX REST parameter names, not from fetching publisher pages.
- Case-insensitive file systems (macOS, Windows) were reasoned about, not run; concurrency was tested only on a local Linux file system.
- Mermaid rendering on GitHub (read only); the contents of the pinned hook revisions beyond their tags.
- ADR 0035 is a design: the splice, finders and read path have no code yet, so the analysis is on paper.
- RBA and APRA file encodings and byte stability.
