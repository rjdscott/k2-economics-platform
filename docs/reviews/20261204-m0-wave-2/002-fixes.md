# Fixes: M0 wave 2 review findings R-001 to R-027

- Date: 2026-12-04
- Practice: peer-review
- Status: Final
- Author: lead session; fix agents briefed by the lead with the review, on branches `m0-w2/fix-hooks-guardrails`, `m0-w2/fix-packages`, `m0-w2/fix-docs` and `m0-w2/fix-docs-2` (this record)
- Links: [001-review.md](001-review.md); [pull request 3](https://github.com/rjdscott/k2-economics-platform/pull/3); [007-wave-2-findings.md](../../plans/20261204-m0-foundations-and-spikes/007-wave-2-findings.md); [008-contract-model-readings-update.md](../../plans/20261204-m0-foundations-and-spikes/008-contract-model-readings-update.md)

Base of the fixes: `de95ce4` (the review record on top of the reviewed head `ddf1b13`). The three fix branches were merged into `feat/m0-wave-2` at `ccec7f2`; every commit named below is in `de95ce4..ccec7f2`, apart from this pass's documentation commits on `m0-w2/fix-docs-2`.

How each row was checked for this record: the fix commit and its test were read on `ccec7f2`, and the named tests were run there (`uv run pytest -m "not integration"` over `tests/hooks`, `tests/repo` and the four packages: 497 passed, none skipped). Where a test commit carries a strict `xfail` marker and the fix commit removes only that marker, the history shows the test failing first; the red runs themselves were not repeated. Status is one of fixed, partly fixed, not fixed or owner decision.

## Findings and what was done

| ID | Status | What was done | Commits | Test that proves it |
|---|---|---|---|---|
| R-001 | Fixed, with a regression | `default_install_hook_types: [pre-commit, commit-msg]` in `.pre-commit-config.yaml`, so `make bootstrap` installs both hook types. Regression: with no `default_stages`, prettier also runs at the `commit-msg` stage and fails every commit (see "Left for the owner or the lead") | `aba6fb9` (test, strict `xfail`), `c617ed8` (fix) | `tests/hooks/test_seeded_violations.py::test_bootstrap_installs_both_hook_types` |
| R-002 | Fixed | The Makefile keeps make from expanding `PR_TITLE` (`override PR_TITLE := $(value PR_TITLE)`), exports it, and the recipe reads `"$$PR_TITLE"`, so the title is never pasted into the shell line. The CI half of the request (title through `env:`) waits for `ci.yml` in M0.3.2; DESIGN 12.5 already requires it | `aba6fb9` (test), `4e2082f` (fix) | `tests/hooks/test_commit_msg_lint.py::test_make_ci_pr_title_executes_nothing` (4 hostile titles, on the command line and in the environment; a canary file must not appear) |
| R-003 | Fixed, with the inherent bypasses listed | Deny rules for options before the subcommand, short-flag clusters, abbreviated long options, `git push -d`, `heads/main`, aliases, `git -c` and `--config-env`, remote changes and `gh repo sync`. Every reported form is now denied. The test docstring lists the bypasses inherent to prefix matching. 84 rules became 81: one `aws *` rule replaced 15 AWS rules, and the other changes added 11 (see owner decisions) | `9f93c45`, `11ed92e` (tests), `e3dc28e` (fix) | `tests/repo/test_review_enforcement.py::test_claude_settings_deny_review_r003` (64 cases) |
| R-004 | Fixed | `Text` refuses a value with no non-space character and keeps the value as written | `6b94bf6` (test), `aa36d03` (fix) | `packages/k2e-contracts/tests/test_models.py::test_invalid_example`, the "blank" cases (title, attribution, licence evidence and access-terms evidence as `" "` and `"\t"`, description, note) |
| R-005 | Fixed | `emit` serialises with the library's `Serde.to_json(event)` and appends the line itself; `OpenLineageClient` is gone, so no `openlineage.yml` or `OPENLINEAGE_*` variable applies. No off switch | `6b3ccc4` (test), `3c7e2e6` (fix) | `packages/k2e-lineage/tests`: `test_emit_ignores_ambient_openlineage_configuration` (7 cases: file in the working directory, home and `OPENLINEAGE_CONFIG`; filter, facets, `OPENLINEAGE_DISABLED`, `OPENLINEAGE_URL`), `test_emit_appends_one_json_line_per_event`, `test_emit_defaults_to_the_build_directory` |
| R-006 | Fixed | Name checked before the fetch (shape, at most 128 characters, no `.sidecar.json` ending). Both paths are resolved and must equal their resolution under the resolved root, so no symlink is followed. Both files are created with mode `xb`, all or none | `c7f8c78` (test), `a884a1e` (fix), `59eb3cb` (test added after the fix, so not red first) | `packages/k2e-cli/tests/test_fixtures_record.py`: `test_name_cannot_escape`, `test_source_cannot_escape`, `test_symlink_at_either_output_path_is_refused`, `test_symlinked_source_dir_cannot_escape`, `test_file_created_during_the_fetch_is_kept_and_nothing_partial_is_left`, `test_no_payload_is_left_when_writing_the_sidecar_fails`, `test_longest_name_is_recorded` |
| R-007 | Fixed | `checked_url` refuses URLs that are not `https`, carry userinfo, or have a query parameter whose name contains `key`, `token`, `secret`, `sig`, `pass`, `auth`, `credential`, `session` or `cookie`. Refused, not redacted; the error names the parameter, never its value | `71d97dd` (test), `4e7d718` (fix) | `test_url_with_credentials_is_refused_before_fetch` (9 cases), `test_redirect_to_a_url_with_credentials_is_not_recorded` |
| R-008 | Fixed | `trim_csv` parses only to choose records and copies the original bytes of each kept record: line endings, quoting, a BOM and line breaks inside quoted fields | `df0c857` (test), `7ba35cd` (fix) | `test_row_filter_keeps_the_publisher_bytes` (5 cases) |
| R-009 | Fixed (document) | ADR 0035: each `volatile` entry records path, value, offset and length in the response and `blob_offset`, `blob_length` in the base blob; the read path is a splice that runs no finder, parser or adapter | `b557921` | None possible for an ADR; its "Tests first" section names the M1 tests |
| R-010 | Owner decision | C2, C3, C5 and R16 put to the owner as W2-4 in 007; the models are unchanged until the owner decides. O1, the DESIGN 5 field table, is queued | `3743af1` | Not applicable |
| R-011 | Fixed | The yamllint seed is a warning-level `truthy` and the mypy seed an unannotated function, both reported only under `--strict`; a failure counts only when the output names the seeded rule. The hook tests skip, never fetch, when the hook cache is cold. The `docs/research/` exclusion and its reason are in the config comment; DESIGN 12.3 and the M0 plan note record both in this pass | `188e194` (tests), `d5b3b6f` (config comment) | `tests/hooks/test_seeded_violations.py::test_hook_fails_on_seeded_violation[mypy]` and `[yamllint]` (expect `no-untyped-def` and `(truthy)`); `needs_hook_cache` in `tests/hooks/conftest.py`. Dropping `--strict` was not tried for this record |
| R-012 | Fixed | A message file or commit range accepts git's `Revert "..."` and `fixup!`, `squash!` or `amend!` subjects when the wrapped subject passes; a `--title` does not, because a squash merge drops them and the title reaches `main`. Documented in the script docstring | `a107cc5` (test), `50c809a` (fix) | `tests/hooks/test_commit_msg_lint.py::test_git_generated_subjects_pass_locally_not_as_titles` |
| R-013 | Partly fixed | No rule was narrowed. Each false positive is recorded with its way round in `FALSE_POSITIVES` and the test docstring. The fix added new ones (`aws *` denies reads; `git -C . push -u`, `git -c core.pager=cat log`, `terraform plan -destroy` and others), listed in 007 W2-3 for the owner | `9f93c45`, `e3dc28e` | `test_claude_settings_false_positives_are_known` (8 cases) |
| R-014 | Partly fixed | The emulator treats a heredoc body as data and applies the bare-command relaxation only to a single trailing ` *`; the expected owner is pinned as `@rjdscott`; CODEOWNERS names `/.claude/`, `/Makefile`, `/.pre-commit-config.yaml` and `/ops/scripts/`. Not done: `Edit` rules for generated paths outside `build/`, due as M0.4b creates them; Bash writes to generated files stay uncovered | `9f93c45` (test), `c149ea6` (fix) | `test_emulator_follows_the_documented_examples`; the heredoc case in `ALLOWED`; `test_codeowners_names_the_enforcement_files` (strict `xfail` removed by the fix) |
| R-015 | Partly fixed | Exact decimals fit decimal(38,12) (no exponent, spaces or underscores; at most 26 integer digits and 12 places) and dump in fixed point; periods exist in their year and `from` is not after `to`; an `sdmx` scope key is `all` or an SDMX key with one position per dimension; cron fields are within bounds; durations are positive; integers are bounded; URLs refuse userinfo and IP literals; sets refuse repeats; a calendar has at least one entry; no key maps to itself. Still accepted: `-0` as an exact decimal and `confirmed_on` 9999-12-31 (both re-run for this record); 008 names them as open | `cc2265e` (test), `807c596` (fix) | `test_invalid_example`, the 43 `WITHIN` cases |
| R-016 | Fixed, one part due in M0.8b | Redirects only to `https` on the same host, with `final_url` recorded; status 200 only; 1 MB read as 1,000,000 bytes (owner to confirm); a blank `size_reason` is no reason; case variants of a header merge when equal, and folded or repeated allowlisted headers are refused; `content-length` dropped after a row-filter trim; the golden root resolved from the repository. The row-range trim for `rba_table` is for M0.8b, as the review asked | `03b6589` (test), `fc2d297` (fix) | `test_real_opener_refuses_redirect`, `test_same_host_redirect_is_followed_and_the_final_url_recorded`, `test_only_200_is_recorded`, `test_1_mb_is_1000000_bytes`, `test_blank_size_reason_is_no_reason`, `test_scrub_refuses_an_ambiguous_allowlisted_header`, `test_real_opener_refuses_a_repeated_allowlisted_header`, `test_content_length_is_kept_only_for_untrimmed_bytes`, `test_golden_root_is_the_repository_directory` |
| R-017 | Fixed (document) | ADR 0035: a stored copy serves as a base only while it is under 365 days old, so Object Lock covers at least nine of a seen fetch's ten years | `b557921` | None possible for an ADR |
| R-018 | Fixed (document) | ADR 0035: the forms live in `k2e-core`, and the read path needs no form at all, only the recorded offsets | `b557921` | None possible for an ADR |
| R-019 | Fixed (document) | ADR 0035 states why 0013 and 0009 are not amended: a row's exact source bytes are read through its `fetch_id` and the read path. 007 says 14 DESIGN edits | `b557921`, `3743af1` | None possible for documents |
| R-020 | Not fixed | No commit in `de95ce4..ccec7f2` touches `uv.lock` or `pyproject.toml`; the ruff message still says PyYAML comes only through pre-commit and yamllint. Re-locking with `exclude-newer` changes the dependency set and extends the 14-day policy of DESIGN 12.5 to Python, which is for the owner or the lead to decide. ADR 0028 is Accepted, so its sentence needs an amending ADR, queued in 007 | None | None |
| R-021 | No change requested | Recorded as a process note in 007. In this pass's fix branches, every fix commit that touches a test file removes only the strict `xfail` marker its test commit added, and no commit changes the lock | Not applicable | Not applicable |
| R-022 | Fixed (document) | Each overstatement corrected; process notes for R-001, R-002, R-005, R-011 and R-021 added | `3743af1` | Not applicable |
| R-023 | Fixed (document) | PLAN.md: task M0.18, M0.12 needing ADR 0034 Accepted, the spikes paragraph and diagram, decision log O31 to O44. ADR LOG: rows giving the 0028 and 0029 links. The rest of the "MinIO" wording waits for ADR 0034's acceptance, as the M0 plan says | `46fd6e0` | Not applicable |
| R-024 | Partly fixed | The `nonroot` exception now holds only in `spikes/` and in 007. This pass rewords 007 to "the nonroot home path", so the exception can be narrowed to `spikes/` alone, as the review asked; that test change is the lead's | `93818e1` | `tests/repo/test_tracked_files.py::test_no_home_directory_path_in_tracked_files` |
| R-025 | Fixed (document) | S6 results, "Speed": the re-run's wall time would cost RustFS one point (99 to 98) and the ranking does not change | `1f0512c` | Not applicable |
| R-026 | Fixed (document) | S6 results and ADR 0034: cold start "about 1 s", with the spread over two runs | `1f0512c` | Not applicable |
| R-027 | Fixed (test helper) | `assert_emits_signals` exempts metrics by meter scope (`opentelemetry.instrumentation.`), not by name, and fails on any other step metric not named `k2e_*`. The suggested runtime View in `configure` was not added | `2af998c` (test), `06fc283` (fix) | `packages/k2e-observability/tests`: `test_step_metric_without_k2e_prefix_raises` (4 cases), `test_instrumentation_metric_is_exempt` |

## Documentation brought in step in this pass

DESIGN 11.1 (lineage file and its variable, no client, the metric rule), 12.3 (hook tests and the two hook types), 12.4 (the nine CODEOWNERS paths), 12.5 (the recorder), and section 5.2 (blank text refused). PLAN M0.7 and M0.8. A dated note in the M0 plan. 007 is final, pending re-review. 008 lists which contract-model readings the R-004 and R-015 fixes changed.

## Checks run on the final commit

On `ccec7f2` with this pass's documentation changes: `uv sync --locked`, `uv run pre-commit install-hooks`, `make lint` (every hook passed) and `make test` (497 passed, none skipped, 99% coverage of `packages/`).

## Left for the owner or the lead

- Owner: every decision in 007, "Owner decisions on this pull request".
- Lead: a regression from the R-001 fix, found after this record's first commit. With the `commit-msg` hook type installed, every hook without a `stages` key also runs at that stage, because the config sets no `default_stages`; prettier fails on the message file, so every commit fails. Add `default_stages: [pre-commit]` and a test that a commit succeeds with both hook types installed (007, process notes).
- Resolved by the lead after this record: `default_stages: [pre-commit]` added (commits a4c677e test, cf63a80 fix); `test_commit_msg_stage_runs_only_the_message_lint` failed before and passes after, and the fix commit itself went through both hooks with nothing skipped. The nonroot path exception in `tests/repo/test_tracked_files.py` is narrowed to `spikes/` (R-024).
- Lead: narrow the `nonroot` exception in `tests/repo/test_tracked_files.py` to `spikes/` (R-024).
- Lead or owner: R-020, the Python lock's release age and the ruff message; the amending ADRs queued in 007.
- M0.4b: `Edit` rules for each generated path it creates (R-014). M0.8b: the `rba_table` row-range trim (R-016).
- Not changed: the runtime View suggested under R-027, and narrowing the R-013 false positives.

## After re-review (2026-12-04)

The [re-review](003-rereview.md) checked every row above and re-ran each test red and green: approve with changes. The rows stay as first recorded, apart from the AWS rule count in R-003, a plain error corrected in place. What changed since:

- The fix range is `de95ce4..0d4176e`: it adds `a4c677e` (test) and `cf63a80` (fix), after this record's first commit.
- R-001 regression (the `commit-msg` stage ran prettier and failed every commit): closed by `a4c677e` and `cf63a80`, which keep file hooks at the `pre-commit` stage (`default_stages: [pre-commit]`); `test_commit_msg_stage_runs_only_the_message_lint` failed before the fix and passes after. The "Left for the owner or the lead" item on it is done.
- R-024: fixed at `cf63a80`, which narrows `CONTAINER_HOME_PATHS` to `spikes/` alone; no other tracked file holds the path. The row above says partly fixed, and its "Left for the owner or the lead" item is done.
- New findings R-028 to R-035, and what is done about them: [007](../../plans/20261204-m0-foundations-and-spikes/007-wave-2-findings.md), "After re-review".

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
