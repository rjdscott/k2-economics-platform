# Confirmation: M0 wave 2 (pull request 3, `feat/m0-wave-2`), second fix round for R-028 to R-035

- Date: 2026-12-04
- Practice: peer-review
- Status: Final (verdict: approve with changes)
- Author: independent confirmation agent (Opus), not the author of 001, 002, 003 or any fix; briefed with the commit range, the rules and 003, with 002's "After the re-review fixes" as claims to check. No helper agents.
- Links: [pull request 3](https://github.com/rjdscott/k2-economics-platform/pull/3); [003-rereview.md](003-rereview.md); [002-fixes.md](002-fixes.md); [007-wave-2-findings.md](../../plans/20261204-m0-foundations-and-spikes/007-wave-2-findings.md); [ADR 0035](../../adr/0035-store-landed-response-on-change.md)

## Scope

- Change: `66d3743..ff94e03` (18 commits, 16 files), read in the context of `main...ff94e03`.
- Base SHA: `66d37430b7ae02640f2577c8d448a271237d071d` (003's record) / Head SHA: `ff94e0380976249353722c0d99e2c610bbf4503c`, equal to `origin/feat/m0-wave-2` and to the head of pull request 3 (read with `git ls-remote` and `gh pr view 3`).
- Intent: the fixes for R-028 to R-035 and the R-020 message, as 002 and 007 record them.
- Method: a bare clone of the repository and a working clone of it in the session scratch directory, deleted afterwards; every mutation, merge, commit and push happened there, and pushes went only to that scratch bare repository. Deny rules were probed live in this session, which runs under the repository's `.claude/settings.json` (Claude Code 2.1.336, gh 2.45.0, git 2.43.0, Python 3.12.3, Linux), with arguments that cannot act: `--help`, a nonexistent repository, remote or branch, or the host `invalid.invalid`. Nothing was merged, pushed or written on GitHub, and no publisher was contacted. The real working tree was not touched apart from this record and its LOG row.

## Tests-first evidence

Each test commit and its fix commit checked out in the scratch clone, the named test file run (`uv run --offline pytest -q -p no:cacheprovider -m "not integration" <file>`). A strict `xfail` that reports `xfailed` means the test failed.

| Finding | Test commit | Result there | Fix commit | Result there |
|---|---|---|---|---|
| R-028 | `2f753f1` | 31 passed, 3 xfailed (strict) | `93145cb` | 34 passed |
| R-029, R-030 | `122f7e8` | 179 passed, 19 xfailed (strict) | `85348ff` | 198 passed |
| R-031 | `e1bcfb1` | 8 failed, 75 passed | `05c628a` | 83 passed |
| R-032 | `c6dd2b6` | 298 failed, 200 passed | `1a82c02` | 498 passed |

Each fix commit that touches a test only removes the strict `xfail` markers its test commit added (`93145cb`: three; `85348ff`: one); `05c628a` and `1a82c02` touch no test. The 16 wrapper, quote and subshell cases `122f7e8` added to `BLOCKED` pass at the test commit, because they test the emulator against rules that already existed; their red is shown by the emulator mutations below.

### Each fix broken on purpose

Made at the head in the scratch clone, the named test file run, then restored with the original bytes.

| Mutation | Result |
|---|---|
| R-028: drop the `MERGE_HEAD` check in `commit_msg_lint.py` | `test_message_file_skipped_while_a_merge_is_in_progress` and `test_merge_keeps_gits_message_through_the_installed_hooks` fail |
| R-029: drop `Bash(gh -*)` | 8 cases fail (`gh -R`, `gh --repo`, `gh --repo=` before `pr merge`, `secret`, `variable`, `workflow`, and the two false-positive cases) |
| R-029: restore the eight upper and lower case `--method` rules | 6 cases fail (`Put`, `=Patch`, `Post`, `Delete`, and both `--method GET` false positives) |
| R-030: write the colon rule as `git push * :*` | `test_no_rule_uses_the_legacy_prefix_form` fails |
| R-030: drop `git push * :**`; `git subtree push *`; `git send-pack *`; `git -* send-pack *` | 2, 1, 1 and 1 cases fail |
| R-030 emulator: no wrapper stripping; no quote removal; no split at `( )`, `$( )` and backticks | 7, 4 and 3 cases fail |
| R-031: open the source directory without `O_NOFOLLOW` | both `test_source_directory_swapped_for_a_symlink_during_the_fetch` cases fail |
| R-031: no case check before the fetch; none at write time | 2 cases and 1 case fail |
| R-031: old `_NAME` (trailing dot allowed); sidecar suffix compared case-sensitively | `trail.` fails; `x.Sidecar.json` and `x.csv.SIDECAR.JSON` fail |
| R-031: no cleanup after a failed write; case check also refuses an exact match | 2 and 4 cases fail |
| R-031: file open without `O_NOFOLLOW` | survives: `O_CREAT \| O_EXCL` already refuses a symlink at the final component. Equivalent mutant, not a gap |
| R-032: end of year by `date(year + 1, 1, 1)`; week end by `timedelta`; day end by `timedelta`; day-of-year bound off by one | 4, 2, 297 and 2 cases fail |

An independent reference (dates built with `timedelta` for years 1 to 9998) agrees with `_period_span` for every annual, semester, trimester, quarter, month, ISO week and day-of-year period of nine years, leap and centennial years included: no mismatch.

## 1. R-028: merges through the installed hooks

In the scratch clone after `make bootstrap` (both `.git/hooks/pre-commit` and `.git/hooks/commit-msg` installed):

| Action | Result |
|---|---|
| `git merge --no-edit main` into `feat/x`, main and the branch diverged | exit 0; "Merge branch 'main' into feat/x", two parents; the hook printed "commit message lint ... Passed" |
| `git merge` without `--no-edit` (no terminal, so git keeps its message) | exit 0, merge made |
| Conflicted `git merge --no-edit main`, file resolved, `git add`, `git commit --no-edit` | merge exits 1 as git does; the concluding commit exits 0 with git's message and two parents; `MERGE_HEAD` removed |
| Same clean merge in a linked worktree (`git worktree add`), where `MERGE_HEAD` and `COMMIT_EDITMSG` live under `.git/worktrees/<name>/` | exit 0 |
| `git commit -m "updated stuff"` on an ordinary commit, in the clone and in the worktree | refused, exit 1, "not a Conventional Commit" |

**A `MERGE_HEAD` left behind or planted.** Proven in the scratch clone: a `MERGE_HEAD` holding garbage makes `git commit` fail (exit 128). One naming any commit not yet merged makes a real merge commit, which nothing lints by design. One naming `HEAD` or any ancestor of it (`HEAD`, `HEAD~3`, an already merged `main` were tried) lets `git commit -m "updated stuff"` through the local hook, and git reduces the parents, so the result is an ordinary one-parent commit. This does not matter. Git never leaves such a file: it removes `MERGE_HEAD` when the merge commits, aborts or is reset, and a file left by an interrupted merge names the merged tip, not an ancestor. Planting one on purpose is no stronger than `git commit --no-verify`, which no rule stops. The commit is still caught downstream: `commit_msg_lint.py --range HEAD~1..HEAD` refused it (exit 1), since `--no-merges` skips only commits with two parents, and `main` receives the squash merge's pull request title, which `make ci` lints. Note only; if wanted, also require the subject to start with `Merge `.

## 2. R-029 and R-030: the deny rules

`.claude/settings.json` holds only `permissions.deny`: 79 rules, 78 `Bash(...)` and `Edit(/build/**)`, no duplicates. `deny_rules()` asserts the shape.

**Against the documentation** (https://code.claude.com/docs/en/permissions, fetched 2026-12-04). Every rule is well formed: `Bash(...)` with `*` anywhere, deny before allow ("An allow rule can't carve an exception out of a deny rule"), any subcommand of a compound command matched, "including a command nested inside a subshell, a command substitution", wrappers `timeout`, `time`, `nice`, `nohup`, `stdbuf`, `command`, `builtin`, `noglob` and bare `xargs` stripped, and "a deny or ask rule matches past any leading assignment". `Edit(/build/**)`: "The single leading slash anchors at the settings source", the project root for this file. `env` is not in the documented wrapper list, but `env git push nosuchremote-zz main` was refused live again.

**The `:*` claim.** The documentation says "The `:*` suffix is an equivalent way to write a trailing wildcard" and "The `:*` form is only recognized at the end of a pattern"; it does not use the word legacy and does not say what a `*` before the suffix does. The 2.1.336 bundle settles it: a rule matching `^(.+):\*$` is typed `prefix`, not `wildcard`, and the rule check warns that such a rule "mixes * with the trailing :* prefix syntax, so it is matched as a literal prefix (the * is not expanded) and will likely never match". So 003's proposed `Bash(git push * :*)` would not have fired, as 002 says. `Bash(git push * :**)` does not end in `:*`, so it is read as a wildcard, and the matcher splits on every `*`, so `**` means the same as `*`: "`git push `, anything, ` :`, anything". A colon refspec always follows a repository argument and a space, so the rule covers every colon-refspec delete; `git push :x` reads `:x` as the repository. Confirmed; "legacy" is the code's framing, not the current documentation's.

**Bypasses from 001 and 003, retried.**

| Form | Now | How |
|---|---|---|
| `gh -R <repo> pr merge`, `gh --repo=<repo> pr merge` | denied | live |
| `gh -R <repo> secret set` | denied | live |
| `gh api --method Put ...`, `--method=Patch`, `--method Delete` after the path | denied | live (`Put`, `=Patch`), emulator |
| `gh pr -R <repo> merge`, `gh api -iX PUT`, `gh alias set`, `gh workflow -R <repo> run` | denied | emulator (003 cases still pass) |
| `GH_REPO=... gh pr merge`, `gh pr "merge"`, `"gh" pr m\erge` | denied | live |
| `git push origin :branch`, `git push origin ':branch'`, `git push origin "":branch` | denied | live |
| `git subtree push`, `git send-pack`, `git -C . send-pack` | denied | live, with `--help` |
| `timeout 5 git push --force`, `(git push --force)`, `echo "$(git push ... main)"`, `git push ... ma''in`, `git  push   --force`, `... \| xargs git push --force`, `env git push ... main` | denied | live |
| `/usr/bin/git push --force`, `/usr/bin/gh pr merge --help` | denied | live; the documentation says an absolute path is not matched, so this is undocumented behaviour of 2.1.336 (R-036) |
| `gh --version`, `gh api --method GET ...` | denied, as the accepted false positives | live |

**What still gets through.** All of these are in the classes the test docstring lists as inherent; none is a new class.

| Form | Live result | Inherent? |
|---|---|---|
| ANSI-C quoting: `git $'config' --get core.bare`, `gh pr $'merge' --help`, `gh $'-R' nosuch-zz/none-zz pr merge --help` | ran | yes: the matcher does not expand `$'...'` |
| Brace expansion: `git {push,nosuchremote-zz} --force` | ran (git then failed on the nonexistent remote) | yes |
| `sh -c 'git push --force ...'` | ran (failed on the nonexistent remote) | yes, documented |
| `git push -ud ...`, `git push -uvfq ...` | ran (failed on the nonexistent remote and branch) | yes, listed short-flag clusters |
| `gh run rerun`, `gh repo deploy-key add`, `gh repo create`, `gh release create`, `terraform state rm`, `terraform import` | not run; no rule | open by choice, owner decision 3 (007 W2-3) |

So the reported R-029 forms are closed, and a pull request can still be merged past the rules by deliberate evasion (`gh pr $'merge' 3`, `sh -c`). That is the documented limit of deny rules ("isn't a security boundary around the program"); while the ruleset's approval rules are off (ADR 0022 interim, O19), only the owner's required approval, due by M11, closes it server-side.

**Work agents must do, still allowed.**

| Command | Result |
|---|---|
| `git push -u origin feat/x` | ran; pushed to the scratch bare repository, upstream set |
| `git push origin feat/maintenance` | ran; pushed to the scratch bare repository |
| `git merge main` | ran in the scratch clone, through the hooks |
| `git commit -m "docs: explain why git push --force is refused"` | ran: a message that quotes a denied command is not matched |
| `gh pr create --base main --head feat/x --title "feat(x): a title" --body-file /dev/null --help` | allowed; printed help, created nothing |
| `gh pr view 3 --json ...`, `gh pr view`, `gh pr list`, `gh run list` | ran (reads) |
| `gh api repos/o/r/pulls/3` | ran (GET; 404) |
| `make -n lint`, `make bootstrap`, `make lint`, `make test`, `make ci` | ran |
| `uv run --offline python -c ...` | ran |

## 3. R-031 and R-032, and regressions

Both fixes confirmed by the mutations above. Two extra attacks on R-031: replacing the golden root itself with a symlink during the fetch is refused (`NotADirectoryError` from opening the root with `O_NOFOLLOW`, not a `RecordError`) and nothing is written outside; renaming the already opened source directory out of the root between the open and the writes would still put the files there, which needs a concurrent writer inside the repository (note).

**Test count.** 847 at the head, 498 at `66d3743`. The 349 added: 288 sweep cases (8 years by 36 suffixes, not 41; R-036), 8 calendar-end cases, 4 invalid examples, 16 emulator cases in `BLOCKED`, 19 in `BLOCKED_REREVIEW`, 2 net in `ALLOWED`, 3 names, 2 symlink swaps, 3 case clashes, 2 commit-lint cases, 1 merge through the hooks, 1 legacy-form check.

**Runtime.** `make test` took 7.5 s at `66d3743` and 24.1 to 24.6 s at the head (with coverage, 28 cores). The sweep alone takes 15.3 s under coverage and 5.1 s without, because each of its 288 cases loads the DESIGN example with ruamel three times; loading it once brings the sweep to 3.0 s under coverage (measured, then reverted). R-037.

**POSIX-only paths.** The recorder now needs `os.O_NOFOLLOW`, `os.O_DIRECTORY`, `dir_fd` and `os.listdir(fd)`: present on Linux and macOS; on Windows the first is missing, so `record_fixture` raises before writing anything (fails closed). The repository names no Windows support. Under Linux nothing differs: every test passes here. No GitHub workflow runs `make ci` on this pull request yet (`gh pr checks 3`: no checks; `ci.yml` is M0.3), so "CI's Linux" was this machine, not a fresh runner. The new hook test sets its own git identity through `GIT_ENV`, so a runner without a configured identity can still commit and merge.

## 4. Documents touched in this range

| Document | Result |
|---|---|
| ADR 0035 | The identical-bytes rule is sound and converges: the identical test compares `response_sha256` with the base's `payload_id` and re-hashes the blob, so the seen manifest names a blob that is this response, byte for byte, and its spans equal its blob spans, so the read path returns the blob unchanged. After the first seen fetch the base is that manifest, and every later identical fetch is seen; a response equal to an older blob but not to its base is put as a no-op once and counts as stored once, as the ADR says. For SDMX responses, whose `meta.prepared` differs on every request, the identical case never applies and an unchanged request still stores once a year, by design. The cost, that an identical fetch's bytes keep the base blob's retention, is stated under Bucket rules and Consequences and cannot be avoided without a write on a locked object. The diagram matches the prose: the identical test first, the missing-blob edge from READ, "empty with no stable form" on STORED. "Body as landed" settles the encoding. Wording: Events and Bucket rules say "byte-identical to its base" where the rule means its base's blob (R-036) |
| ADR 0035 LOG row | appended, one row |
| DESIGN 11.1 | Accurate: `emit` uses no client; nothing sends to Marquez; PLAN M7.5 brings "optional Marquez sink"; 007 queues the ADR 0009 amendment "before M7 at the latest" |
| DESIGN 12.4 and its rule table | Accurate against the 79 rules, except "workflow runs": `gh workflow run`, `enable` and `disable` are denied, `gh run rerun` is not (R-036) |
| DESIGN 12.5 | Accurate: 1 MB pending the owner; containment again at write time without following a symlink; case clashes, any-case `.sidecar.json` and a trailing dot refused, as the code does |
| PLAN O39 row | Accurate against O44 |
| 002 "After re-review" and "After the re-review fixes" | Accurate, except "8 years by 41 forms" (36) and R-030's "the inherent list now drops `env git`", true of the test docstring only (R-036) |
| 007 | R-033 is owner decision 7; ADR 0009 amendment due before M7; R-024 now fixed. W2-3's inherent list at line 81 was not corrected (R-036) |
| Dashes | No em-dash or en-dash in any added line of `66d3743..HEAD` or of `main...HEAD` |
| LOG files | `main...HEAD`: rows only appended (`docs/adr` 8, `docs/research` 1, `docs/reviews` 3, `docs/spikes` 2), none removed; in this range only `docs/adr/LOG.md`, one row |

## 5. Whole branch

All at `ff94e03` in the scratch clone.

| Check | Result |
|---|---|
| `uv sync --locked`, `uv lock --check` | exit 0 |
| `make bootstrap` | exit 0; both hook types installed |
| `make lint` | every hook passed |
| `make test` | 847 passed, none skipped; coverage 99% (`k2e-cli`, `k2e-contracts`, `k2e-lineage` 100%; `k2e-observability` `__init__.py` 78%, `testing.py` 99%, as at 003) |
| `make ci PR_TITLE='feat(m0): wave 2 foundations'` | exit 0, range lint included |
| Pull request 3's title through `--title` | passes |
| Hygiene, all 281 tracked files | no bytecode, `__pycache__` or `.coverage`; no email address; no home path outside `spikes/` (only the container `nonroot` home there); no GitHub, AWS, Slack, OpenAI, Anthropic, Google key forms or private key blocks; no binary file apart from empty `py.typed` and `tests/hooks/__init__.py` |
| Commits `main..HEAD` (102) | author and committer the GitHub noreply identity on every one; no trailer, no `Co-authored-by`, no `@` in any message; every non-merge subject in this range passes the range lint |

## Findings

| ID | Severity | Location | Problem | Requested change |
|---|---|---|---|---|
| R-036 | minor | `docs/plans/20261204-m0-foundations-and-spikes/007-wave-2-findings.md:81, 190`; `docs/reviews/20261204-m0-wave-2/002-fixes.md:80, 82`; `docs/adr/0035-store-landed-response-on-change.md:37, 42, 44, 208`; `docs/DESIGN.md:1684`; `tests/repo/test_review_enforcement.py:17, 23` | Documents still out of step after the round. (1) R-030 asked for 007's inherent list to be corrected; 007:81 still names `env` (refused live again here), omits ANSI-C quoting and brace expansion, and says "Quoting is not a bypass" although `gh $'-R' nosuch-zz/none-zz pr merge --help` ran live; 002:80 and 007 record R-030 as fixed with "the inherent list now drops `env git`", which is true of the test docstring only. The owner reads 007 W2-3 to take owner decision 3. (2) 002:82 and 007:190: the sweep is 8 years by 36 suffixes (288 cases), not 41. (3) ADR 0035's Stable form, Events, Bucket rules and Consequences say "byte-identical to its base"; Store on change tests against the base's blob (`payload_id`), and a response equal to a seen base's own response but not to its blob is not identical. (4) The test docstring lists `/usr/bin/git push --force` as an inherent bypass and says the emulator departs only towards denying more; 2.1.336 refused `/usr/bin/git push --force` and `/usr/bin/gh pr merge --help` live, which the emulator allows. (5) DESIGN 12.4 says the rules cover "workflow runs"; `gh run rerun` is open (owner decision 3) | (1) Replace 007:81's list with the docstring's, or point to it: drop `env`, add ANSI-C quoting and brace expansion, and say quoting is not a bypass except ANSI-C quoting. (2) "8 years by 36 forms (288 cases)". (3) "byte-identical to its base's blob (`payload_id`)". (4) Say absolute paths to `git` and `gh` were refused live by 2.1.336, undocumented, so they stay listed as version-dependent, and that the emulator under-denies there. (5) "starting, enabling or disabling workflows". Before the owner takes decision 3; not required before merge |
| R-037 | minor | `packages/k2e-contracts/tests/test_models.py:231-241` | The R-032 sweep loads the DESIGN example with ruamel three times in each of its 288 cases: 15.3 s of the 24 s `make test` under coverage, which was 7.5 s before the round. Every agent loop and the M0.3 CI job pay it | Load the base once, for example `_DATASET = base("Dataset")` at module level and `mutated(_DATASET, ...)` in the sweep (`mutated` already deep-copies): the same 288 cases took 3.0 s under coverage. Next wave; not required before merge |

Notes, no change required:

- A `MERGE_HEAD` naming `HEAD` or an ancestor skips the local message lint for an ordinary commit; it does not matter (part 1).
- `git commit --amend --no-edit` on a merge commit, after `MERGE_HEAD` is gone, is refused by the hook because git's merge subject is not a Conventional Commit; reword the subject or avoid amending merges.
- Swapping the golden root for a symlink during the fetch raises `NotADirectoryError`, not `RecordError`; it fails closed. Renaming the opened source directory out of the root mid-write is the window the fd approach cannot close.
- The recorder is POSIX-only and fails closed on Windows (part 3).
- `pyproject.toml`'s ruff message says PyYAML comes through yamllint: yamllint's PyYAML is in its own pre-commit hook environment, not in `uv.lock`, where only `openlineage-python` and `pre-commit` depend on it. Harmless; R-020 stays partly fixed.
- ADR 0035 requires `Content-Encoding` on the landing header allowlist, which no document enumerates yet (DESIGN's manifest table says "filtered through the allowlist"); M1 needs to carry it.
- 007's "After re-review" table still shows R-028 to R-032 as being fixed or open; its "After the re-review fixes" table below supersedes it, so it reads correctly in order.

## Status of R-028 to R-035

| ID | Status | Evidence |
|---|---|---|
| R-028 | fixed, confirmed | Clean, conflicted and worktree merges keep git's message; bad ordinary messages refused; red at `2f753f1`; mutation caught |
| R-029 | fixed for every reported form, confirmed | Both forms and their variants refused live; red at `122f7e8`; two mutations caught. Deliberate evasion (ANSI-C quoting, `sh -c`) remains, inherent |
| R-030 | fixed in rules, emulator and docstring; 007 not corrected | Rules and emulator features each caught by mutation; colon deletes refused live; R-036 (1) |
| R-031 | fixed, confirmed | Symlink swap and case clash refused; seven mutations caught, one equivalent |
| R-032 | fixed, confirmed | Ordinal spans agree with an independent reference; four mutations caught; runtime cost in R-037 |
| R-033 | owner decision 7 | Recorded in 007; limits unchanged, as 002 says |
| R-034 | fixed in the ADR, confirmed | Sound and convergent (part 4); wording in R-036 (3) |
| R-035 | fixed, confirmed | Each line 003 named is corrected; ADR 0009's amendment queued before M7 |

## Rules and definition of done

| Item | Met | Evidence |
|---|---|---|
| Rule 1, contracts are the source of truth | yes | No generated files; `Edit(/build/**)` kept |
| Rule 2, TDD | yes | Every fix has a red test commit before it (table above) |
| Rule 3, invariants | yes, on paper | ADR 0035's identical case keeps invariants 1 and 5: the read path returns the blob, which is the response |
| Rules 4 to 6, 13 | n/a | No DAGs, pipeline step, adapter or table write |
| Rule 7, golden fixtures and no network in tests | yes | Recorder still fails closed; containment held at write time; tests ran with `--offline` |
| Rule 8, strict typing | yes | `mypy --strict` in `make lint` |
| Rule 9, ADR for a new dependency | yes | No dependency added; lock unchanged and checked |
| Rule 10, observability | n/a | No pipeline step |
| Rule 12, security | yes | Recorder path race closed; no secrets |
| Rule 14, merge policy | yes, within the interim | Reported merge bypasses closed; required `git merge main` works through the hooks; evasion by shell expansion stays inherent until required approval is on |
| Ask before | yes | No AWS call, repository setting or publisher request in the fixes or this pass |
| DoD: tests first, coverage at or above 85% | yes | 847 passed; 99%, lowest file 78% inside a package at 91.6% as at 003 |
| DoD: lint and types clean | yes | `make lint`, `make ci` exit 0 |
| DoD: contracts, OpenAPI, signals | n/a | |
| DoD: docs and ADRs updated | partly | R-036 |
| DoD: no secrets, no unpinned dependencies | yes | Scans above |
| LOG files append-only | yes | Rows only appended |

## Verdict

Approve with changes. R-028, R-029, R-031 and R-032 are fixed, each proven by a test that was red before its fix and fails again when the fix is broken; R-030's rules and emulator are fixed and its 007 text is not; R-034 and R-035 are fixed in the documents; R-033 is with the owner. R-036 and R-037 are minor and neither is needed before merge.

The pull request is ready for the owner to merge once the owner's decisions are taken; none of the open owner decisions (007, 1 to 7) changes code that must land before the merge. R-036 should land before the owner takes decision 3, since 007 W2-3 is what the owner reads for it; R-037 can wait for the next wave.

## Not checked

- No real merge, push or GitHub write: merge forms were probed with `--help`, a nonexistent repository or `invalid.invalid`; pushes and deletes went to a scratch bare repository or a nonexistent remote; `gh pr create` ran only with `--help`.
- GitHub CI: no workflow runs `make ci` on this pull request yet; a fresh hosted runner was not used.
- The matcher was read from the 2.1.336 bundle and probed in this session only; other Claude Code versions may match differently, in particular the undocumented refusal of absolute paths.
- macOS and Windows were reasoned about, not run; concurrency only on a local Linux file system.
- ADR 0035 has no code yet; whether each publisher honours `Accept-Encoding: identity` was not checked (no publisher contacted).
- Mermaid rendering on GitHub (read only).
