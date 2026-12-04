# Owner decisions after the M0 wave 1 review

- Date: 2026-12-04
- Practice: work-plan
- Status: Approved by owner
- Author: lead session
- Links: [004-owner-decisions-wave-1.md](004-owner-decisions-wave-1.md) (O31 to O34), [wave 1 findings](../20261204-m0-foundations-and-spikes/004-wave-1-findings.md), [wave 1 review](../../reviews/20261204-m0-wave-1/001-review.md), [re-review](../../reviews/20261204-m0-wave-1/003-rereview.md)

## Owner decisions

- O35. ABS capture: the owner's position is that ABS needs at most one fetch a day. The fallback poll for ABS datasets becomes daily. See lead ruling 1 for what this leaves open.
- O36. ABS archives of past releases: a small spike, after the owner confirms ABS terms, checks that old release files are complete and parseable for CPI and Labour Force. The owner decides where archive ingest goes with that evidence. No plan change until then.
- O37. Local S3 stand-in: decided by research and a tournament of candidates, not by documentation alone. The option of no local stand-in (real S3 only) is weighed seriously alongside them. The owner decides from the tournament record.
- O38. The removed bytecode file stays reachable in pull request 2's history. Accepted; pull request 2 is squash-merged as it is.
- O39. The owner enables private vulnerability reporting before merging pull request 2.
- O40. Waves 2 to 6 keep full rigor: independent review that re-runs everything, fixes, re-review, then the owner merges.
- O41. After the owner merges a wave, the lead starts the next wave without asking, stopping only for decisions that belong to the owner (AWS, cost, invariants, licences, repository settings, ADR acceptance).
- O42. Commits carry no co-author trailer. No email address appears in commit messages written from now on, and the email test's allowlist is empty. Commits already pushed keep their trailers, because history is never rewritten.

## Lead rulings

1. Landing cost (O35, finding W1-1). A daily poll alone still stores a new full copy every day, because every ABS response has a unique `meta.id`: about 230 MB a day for Labour Force is roughly 420 GB over five years (estimate). So the proposal to the owner, as an ADR amending 0017 and 0018 (Proposed, written in wave 2, accepted by the owner), is: daily fallback poll for ABS, and `k2e land` stores a payload only when its canonical hash differs from the latest stored payload of that dataset, otherwise it records the fetch in the fetch log as seen and unchanged. Scoping the Labour Force contract to fewer series is not decided; it waits for real payload measurements.
2. Local S3 tournament (O37, review finding R-020). The tournament is its own spike (S6) with its own throwaway stack: each candidate runs the same script (Lakekeeper catalog, PyIceberg append and branch operations, DuckDB read, conditional writes, versioning and Object Lock as the plan needs them), and the real-S3-only option is assessed on cost, offline development, continuous integration on fork pull requests and credentials. Its record feeds ADR 0034. This breaks the cycle in the M0 plan: S6, then ADR 0034 accepted by the owner (OT8), then M0.12 builds the compose stack, then spike S1 runs on that stack. No AWS resources are created by the spike.
3. Spike S5 margin (review finding R-017). A second hosted run on a slower runner type projected 56.3 seconds for the full suite at 100 examples per property, against the 60 second budget. ADR 0029 is revised before acceptance: 50 examples per property on pull requests, 1,000 nightly, mutants nightly. Both hosted runs are recorded.
4. Research fetches (review finding R-022). Research reads public documentation pages with the fetch tool's own client identity or a plain generic client name. It never imitates a browser and carries no project or personal details. Publisher data, API and structure endpoints are a different matter: they are only called by `k2e land` with the identified User-Agent, after terms are confirmed.
5. Hygiene tests (review findings R-018, R-019). The email test has an empty allowlist. A test fails on a home-directory path in any tracked file. Binary files are scanned as bytes rather than skipped.
