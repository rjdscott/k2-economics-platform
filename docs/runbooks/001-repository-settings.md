# Runbook 001: Repository settings checklist

- Date: 2026-12-04 (written)
- Practice: runbook
- Status: Draft
- Last exercised: never
- Author: lead session; agents used: Sonnet, drafting
- Links: ADR 0021, ADR 0022, ADR 0027; DESIGN.md sections 12.4 and 12.7; PLAN M0.3c and M0.3d; owner decisions O13, O19, O29, O30, O32

## Trigger

The owner completes the repository settings for the public repository (PLAN M0.3c, owner task OT2), or re-checks them after any settings change. Agents never change these settings; they verify them read-only with `make repo-check` (M0.3d).

## Preconditions

- You own the repository and are logged in to the GitHub CLI: `gh auth status`.
- `{owner}` and `{repo}` in the commands below are filled in by `gh` from the current directory's remote.
- A bot identity does not exist yet (O19), so the two approval rules stay off. This is the expected interim state.

```mermaid
flowchart TB
  DONE["Part A: applied by the lead (O32)<br/>verify only"] --> PUB["B1 visibility public"]
  PUB --> SEC["B2 to B7 settings"]
  SEC --> RS["B8 ruleset: linear history"]
  RS --> APP["B9 Renovate"]
  APP --> CHK["B10 required checks<br/>each after its first green run"]
  CHK --> RC["make repo-check"]
```

## Steps

Every Verify command is read-only.

### Part A: already applied (owner instruction O32), verify only

A1. Squash merge is the only merge method, and head branches are deleted on merge. Settings, General, Pull Requests.

```bash
gh api repos/{owner}/{repo} --method GET --jq '{squash: .allow_squash_merge, merge: .allow_merge_commit, rebase: .allow_rebase_merge, delete_branch: .delete_branch_on_merge}'
```

Expected: `{"delete_branch":true,"merge":false,"rebase":false,"squash":true}`

A2. Ruleset `main-minimal` on the default branch: require a pull request with 0 approvals, squash only, block force pushes, restrict deletions. Settings, Rules, Rulesets.

```bash
gh api repos/{owner}/{repo}/rulesets --method GET --jq '.[] | {name, enforcement, target}'
```

Expected: one entry, name `main-minimal`, enforcement `active`, target `branch`. Then read the rules:

```bash
gh api repos/{owner}/{repo}/rulesets/$(gh api repos/{owner}/{repo}/rulesets --method GET --jq '.[] | select(.name=="main-minimal") | .id') --method GET --jq '[.rules[].type]'
```

Expected: the list contains `pull_request`, `non_fast_forward` and `deletion`.

### Part B: for the owner

B1. Make the repository public. Settings, General, Danger Zone, Change visibility, Make public. Do this only after the community files (LICENSE, README, SECURITY.md) are merged.

```bash
gh api repos/{owner}/{repo} --method GET --jq .visibility
```

Expected: `public`

B2. Squash commit message defaults to the pull request title (O30). Settings, General, Pull Requests, Allow squash merging, Default commit message: "Pull request title". The PR title is a Conventional Commit, so it becomes the commit on `main`.

```bash
gh api repos/{owner}/{repo} --method GET --jq '.squash_merge_commit_title'
```

Expected: `PR_TITLE`

B3. Private vulnerability reporting. Settings, Advanced Security (Code security), Private vulnerability reporting, Enable.

```bash
gh api repos/{owner}/{repo}/private-vulnerability-reporting --method GET --jq .enabled
```

Expected: `true`

B4. Secret scanning with push protection. Settings, Advanced Security, Secret Protection: enable Secret scanning and Push protection.

```bash
gh api repos/{owner}/{repo} --method GET --jq '.security_and_analysis | {scan: .secret_scanning.status, push: .secret_scanning_push_protection.status}'
```

Expected: `{"push":"enabled","scan":"enabled"}`

B5. CodeQL through the advanced setup, default setup off. Settings, Advanced Security, Code scanning: if "CodeQL analysis" shows default setup, choose Disable CodeQL. The `codeql.yml` workflow (M0.3.1) provides the scan.

```bash
gh api repos/{owner}/{repo}/code-scanning/default-setup --method GET --jq .state
```

Expected: `not-configured`

B6. Dependency graph and dependency review. Settings, Advanced Security, Dependency graph: Enable (on by default for a public repository). The `dependency-review.yml` workflow (M0.3.1) runs the review.

```bash
gh api repos/{owner}/{repo}/dependency-graph/sbom --method GET --jq .sbom.name
```

Expected: a name for the repository, which proves the graph is on.

B7. Actions limited to pinned actions. Settings, Actions, General, Actions permissions: "Allow OWNER, and select non-OWNER, actions and reusable workflows", and tick "Require actions to be pinned to a full-length commit SHA".

```bash
gh api repos/{owner}/{repo}/actions/permissions --method GET --jq '{allowed_actions, sha_pinning_required}'
```

Expected: `{"allowed_actions":"selected","sha_pinning_required":true}`

B8. Complete the ruleset `main-minimal`. Settings, Rules, Rulesets, main-minimal, Edit:

- Turn on "Require linear history".
- Keep "Block force pushes" and "Restrict deletions" on.
- Under "Require a pull request before merging", keep required approvals at 0, leave "Require review from Code Owners" off and "Require approval of the most recent reviewable push" off. These two stay off until the bot identity exists (O19, PLAN M11.6).
- Allowed merge methods: squash only.

```bash
gh api repos/{owner}/{repo}/rulesets/$(gh api repos/{owner}/{repo}/rulesets --method GET --jq '.[] | select(.name=="main-minimal") | .id') --method GET --jq '{types: [.rules[].type], pr: (.rules[] | select(.type=="pull_request") | .parameters | {approvals: .required_approving_review_count, code_owner: .require_code_owner_review, last_push: .require_last_push_approval, methods: .allowed_merge_methods})}'
```

Expected: `types` includes `required_linear_history`, `non_fast_forward`, `deletion` and `pull_request`; `pr` is `{"approvals":0,"code_owner":false,"last_push":false,"methods":["squash"]}`.

B9. Install the Renovate GitHub App. Open `https://github.com/apps/renovate`, Install, choose this repository only. Merge the onboarding pull request it opens.

```bash
gh api user/installations --method GET --jq '.installations[] | select(.app_slug=="renovate") | .repository_selection'
```

Expected: `selected`. If the call is refused for lack of a token scope, check instead that an onboarding pull request exists: `gh pr list --state all --search "Configure Renovate"`.

B10. Required status checks, added one at a time. Add a check to the ruleset only after its job has finished green once on a pull request, so no pull request waits on a check that never reports. The checks are `clean-checkout`, `dependency-scan`, `contracts`, CodeQL and dependency review. To add one: Settings, Rules, Rulesets, main-minimal, Edit, "Require status checks to pass", Add checks, pick the check by its name.

List the names that have reported on `main`:

```bash
gh api repos/{owner}/{repo}/commits/main/check-runs --method GET --jq '[.check_runs[].name] | unique'
```

Verify the ruleset requires the ones you added:

```bash
gh api repos/{owner}/{repo}/rulesets/$(gh api repos/{owner}/{repo}/rulesets --method GET --jq '.[] | select(.name=="main-minimal") | .id') --method GET --jq '.rules[] | select(.type=="required_status_checks") | [.parameters.required_status_checks[].context]'
```

Expected: exactly the checks whose jobs have gone green at least once.

B11. Licence detection. After the LICENSE merge, GitHub should detect Apache-2.0.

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

Every setting can be reverted in the same Settings page. If a required check blocks every pull request because its job never reports, remove it from the ruleset (B10), fix the job, and add it again after a green run. Do not delete the ruleset: that would leave `main` unprotected. History on `main` is never rewritten (O27).

## Escalation

If a setting cannot be applied (for example the plan does not offer it for this repository, or GitHub changed a name), stop, record what you saw in a comment on the open M0 pull request, and tell the lead session. The lead updates this runbook in the same change.
