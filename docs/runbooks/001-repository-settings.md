# Runbook 001: Repository settings checklist

- Date: 2026-12-04 (written; updated the same day after peer review findings R-007 and R-012)
- Practice: runbook
- Status: Draft
- Last exercised: never
- Author: lead session; agents used: Sonnet, drafting; Opus, review fixes
- Links: ADR 0021, ADR 0022, ADR 0027; DESIGN.md sections 12.4 and 12.7; PLAN M0.3c and M0.3d; owner decisions O13, O19, O29, O30, O32; [wave 1 review](../reviews/20261204-m0-wave-1/001-review.md)

## Trigger

The owner completes the repository settings for the public repository (PLAN M0.3c, owner task OT2), or re-checks them after any settings change. Agents never change these settings; they verify them read-only with `make repo-check` (M0.3d).

## Preconditions

- You own the repository and are logged in to the GitHub CLI: `gh auth status`.
- `{owner}` and `{repo}` in the commands below are filled in by `gh` from the current directory's remote.
- A bot identity does not exist yet (O19), so the two approval rules stay off. This is the expected interim state.

```mermaid
flowchart TB
  DONE["Part A: already applied, verify only<br/>A1 merge settings, A2 ruleset, A3 public"] --> PVR["B1 private vulnerability reporting<br/>before the wave 1 pull request merges"]
  PVR --> MERGE["Wave 1 pull request merged"]
  PVR --> SEC["B2 to B6 settings"]
  SEC --> RS["B7 ruleset: linear history"]
  RS --> APP["B8 Renovate"]
  APP --> CHK["B9 required checks<br/>each after its first green run"]
  MERGE --> LIC["B10 licence detected"]
  CHK --> RC["make repo-check"]
  LIC --> RC
```

## Steps

Every Verify command is read-only.

### Part A: already applied, verify only

A1 and A2 were applied by the lead on the owner's instruction (O32); A3 holds since the repository was created (ADR 0027).

A1. Squash merge is the only merge method, and head branches are deleted on merge. Settings, General, Pull Requests.

```bash
gh api repos/{owner}/{repo} --method GET --jq '{squash: .allow_squash_merge, merge: .allow_merge_commit, rebase: .allow_rebase_merge, delete_branch: .delete_branch_on_merge}'
```

Expected: `{"delete_branch":true,"merge":false,"rebase":false,"squash":true}`

A2. Ruleset `main-minimal` on the default branch: require a pull request with 0 approvals, squash only, block force pushes, restrict deletions. Settings, Rules, Rulesets.

```bash
gh api repos/{owner}/{repo}/rulesets --method GET --jq '.[] | {name, enforcement, target}'
```

Expected: one entry, name `main-minimal`, enforcement `active`, target `branch`. Then read the rules and the allowed merge methods:

```bash
gh api repos/{owner}/{repo}/rulesets/$(gh api repos/{owner}/{repo}/rulesets --method GET --jq '.[] | select(.name=="main-minimal") | .id') --method GET --jq '{types: [.rules[].type], methods: (.rules[] | select(.type=="pull_request") | .parameters.allowed_merge_methods)}'
```

Expected: `types` contains `pull_request`, `non_fast_forward` and `deletion`, and `methods` is `["squash"]`, which is what "squash only" means.

A3. The repository is public.

```bash
gh api repos/{owner}/{repo} --method GET --jq .visibility
```

Expected: `public`

### Part B: for the owner

B1. Private vulnerability reporting. **Do this before merging the wave 1 pull request**: `SECURITY.md`, the Code of Conduct and the issue forms' security link all send reporters to it, and it is off until this step is done. Settings, Advanced Security (Code security), Private vulnerability reporting, Enable.

```bash
gh api repos/{owner}/{repo}/private-vulnerability-reporting --method GET --jq .enabled
```

Expected: `true`

B2. Squash commit message defaults to the pull request title (O30). Settings, General, Pull Requests, Allow squash merging, Default commit message: "Pull request title". The PR title is a Conventional Commit, so it becomes the commit on `main`.

```bash
gh api repos/{owner}/{repo} --method GET --jq '.squash_merge_commit_title'
```

Expected: `PR_TITLE`

B3. Secret scanning with push protection. Settings, Advanced Security, Secret Protection: enable Secret scanning and Push protection.

```bash
gh api repos/{owner}/{repo} --method GET --jq '.security_and_analysis | {scan: .secret_scanning.status, push: .secret_scanning_push_protection.status}'
```

Expected: `{"push":"enabled","scan":"enabled"}`

B4. CodeQL through the advanced setup, default setup off. Settings, Advanced Security, Code scanning: if "CodeQL analysis" shows default setup, choose Disable CodeQL. The `codeql.yml` workflow (M0.3.1) provides the scan.

```bash
gh api repos/{owner}/{repo}/code-scanning/default-setup --method GET --jq .state
```

Expected: `not-configured`

B5. Dependency graph and dependency review. Settings, Advanced Security, Dependency graph: Enable (on by default for a public repository). The `dependency-review.yml` workflow (M0.3.1) runs the review.

Manual check: no read-only REST endpoint reports whether the dependency graph is on. GitHub's REST documentation (read 2026-12-04) says the synchronous SBOM export, `GET repos/{owner}/{repo}/dependency-graph/sbom`, stops working after 13 November 2026, and it returns HTTP 404 here; the SBOM report endpoint returned HTTP 404 and the dependency review comparison HTTP 403 on 2026-12-04, causes not established. So check by eye: Settings, Advanced Security, Dependency graph.

Expected: the setting shows the dependency graph as enabled. After M0.3.1, the dependency review check reporting on a pull request also proves it. So `make repo-check` (M0.3d) cannot check this item and must list it as manual.

B6. Actions limited to GitHub's own and listed actions, pinned by SHA. Settings, Actions, General, Actions permissions: choose "Allow OWNER, and select non-OWNER, actions and reusable workflows"; tick "Allow actions created by GitHub"; leave "Allow actions by Marketplace verified creators" off; in the box for specified actions and reusable workflows enter `astral-sh/setup-uv@*` (used by `spikes.yml`) and `ossf/scorecard-action@*` (the Scorecard workflow, M0.3.1). Then tick "Require actions to be pinned to a full-length commit SHA". A task that adds another non-GitHub action adds its pattern to this step in the same pull request, and the owner adds it here before merging.

```bash
gh api repos/{owner}/{repo}/actions/permissions --method GET --jq '{allowed_actions, sha_pinning_required}'
```

Expected: `{"allowed_actions":"selected","sha_pinning_required":true}`

```bash
gh api repos/{owner}/{repo}/actions/permissions/selected-actions --method GET --jq '{github_owned_allowed, verified_allowed, patterns_allowed}'
```

Expected: `github_owned_allowed` true, `verified_allowed` false, and `patterns_allowed` holds exactly `astral-sh/setup-uv@*` and `ossf/scorecard-action@*`. Before the policy is set to selected, this call returns HTTP 409, "All actions and workflows are allowed on this repository".

B7. Complete the ruleset `main-minimal`. Settings, Rules, Rulesets, main-minimal, Edit:

- Turn on "Require linear history".
- Keep "Block force pushes" and "Restrict deletions" on.
- Under "Require a pull request before merging", keep required approvals at 0, leave "Require review from Code Owners" off and "Require approval of the most recent reviewable push" off. These two stay off until the bot identity exists (O19, PLAN M11.6).
- Allowed merge methods: squash only.

```bash
gh api repos/{owner}/{repo}/rulesets/$(gh api repos/{owner}/{repo}/rulesets --method GET --jq '.[] | select(.name=="main-minimal") | .id') --method GET --jq '{types: [.rules[].type], pr: (.rules[] | select(.type=="pull_request") | .parameters | {approvals: .required_approving_review_count, code_owner: .require_code_owner_review, last_push: .require_last_push_approval, methods: .allowed_merge_methods})}'
```

Expected: `types` includes `required_linear_history`, `non_fast_forward`, `deletion` and `pull_request`; `pr` is `{"approvals":0,"code_owner":false,"last_push":false,"methods":["squash"]}`.

B8. Install the Renovate GitHub App. Open `https://github.com/apps/renovate`, Install, choose this repository only. Merge the onboarding pull request it opens.

```bash
gh api user/installations --method GET --jq '.installations[] | select(.app_slug=="renovate") | .repository_selection'
```

Expected: `selected`. If the call is refused for lack of a token scope, check instead that an onboarding pull request exists: `gh pr list --state all --search "Configure Renovate"`.

B9. Required status checks, added one at a time. Add a check to the ruleset only after its job has finished green once on a pull request, so no pull request waits on a check that never reports. The checks are `clean-checkout`, `dependency-scan`, `contracts`, CodeQL and dependency review. To add one: Settings, Rules, Rulesets, main-minimal, Edit, "Require status checks to pass", Add checks, pick the check by its name.

List the names that have reported on `main`:

```bash
gh api repos/{owner}/{repo}/commits/main/check-runs --method GET --jq '[.check_runs[].name] | unique'
```

Verify the ruleset requires the ones you added:

```bash
gh api repos/{owner}/{repo}/rulesets/$(gh api repos/{owner}/{repo}/rulesets --method GET --jq '.[] | select(.name=="main-minimal") | .id') --method GET --jq '.rules[] | select(.type=="required_status_checks") | [.parameters.required_status_checks[].context]'
```

Expected: exactly the checks whose jobs have gone green at least once.

B10. Licence detection. After the LICENSE merge, GitHub should detect Apache-2.0.

```bash
gh api repos/{owner}/{repo}/license --method GET --jq .license.spdx_id
```

Expected: `Apache-2.0`

## Verification

When M0.3d has landed, run the whole check in one command:

```bash
make repo-check
```

Expected: exit code 0, with the two approval rules reported as the O19 interim state rather than a failure. Until M0.3d lands, every Verify command above matching its expected value is the verification.

## Rollback or forward-fix

Every setting can be reverted in the same Settings page. If a required check blocks every pull request because its job never reports, remove it from the ruleset (B9), fix the job, and add it again after a green run. Do not delete the ruleset: that would leave `main` unprotected. History on `main` is never rewritten (O27).

## Escalation

If a setting cannot be applied (for example the plan does not offer it for this repository, or GitHub changed a name), stop, record what you saw in a comment on the open M0 pull request, and tell the lead session. The lead updates this runbook in the same change.
