# Owner decisions at the start of M0 wave 1

- Date: 2026-12-04
- Practice: work-plan
- Status: Approved by owner
- Author: lead session
- Links: [003-owner-decisions-m0-plan.md](003-owner-decisions-m0-plan.md) (O27 to O30), [M0 plan](../20261204-m0-foundations-and-spikes/001-plan.md)

## Owner decisions

- O31. One-time permission: the lead session squash-merged pull request 1 (the M0 work plan) on the owner's instruction. The standing rule is unchanged: the owner merges every other pull request.
- O32. One-time permission: the lead session applied two repository settings on the owner's instruction: squash merging only (merge commits and rebase merging off, head branches deleted on merge), and ruleset `main-minimal` on the default branch (require a pull request with 0 approvals, squash only; block force pushes; restrict deletions). The standing rule is unchanged: agents never change repository settings; the owner applies the rest of the M0.3c checklist.
- O33. The owner approves writing `.claude/settings.json` with Claude Code deny rules for force push, pushes to `main`, `gh pr merge`, GitHub API writes and `git config` changes (task M0.3b). This closes owner task OT5.
- O34. One pull request per wave, not per task. This replaces the "one branch and pull request per task" working rule of the M0 plan.

## How O34 is carried out (lead ruling)

- Each task is built by its own agent on its own local branch in an isolated worktree and is not pushed.
- The lead merges the task branches into one wave branch (`feat/m0-wave-N`), runs the checks, pushes it and opens one pull request.
- An independent Opus agent reviews the wave pull request with `/peer-review` before the owner sees it. The owner gets one summary per wave with the verdict and what to look at.
- Within the pull request each task stays one commit or a short series of Conventional Commits, so the wave branch can be reviewed task by task, and a task can be reverted on the branch before merge. The owner squash-merges the wave, so `main` gets one commit per wave; after merge, one task is undone with a new commit that reverses that task's changes, not with `git revert` of the wave commit (correction after the wave 1 peer review, R-016).
