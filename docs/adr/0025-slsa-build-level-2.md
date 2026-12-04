# 0025: SLSA Build Level 2 with artifact attestations

- Status: Accepted
- Date: 2026-12-04

## Context and problem statement

Images get an SBOM (syft) and a vulnerability scan (grype) in CI (DESIGN.md section 12.4), but nothing proves where an image or package came from, and the deploy does not check. Users install `k2e-mcp` on their own machines (DESIGN.md section 10.2), so it is the artefact outsiders run. GitHub artifact attestations give SLSA v1.0 Build Level 2, consumers verify them with `gh attestation verify`, SBOMs can be attested, and Scorecard rewards provenance. They are free on public repositories (0027) (`research/20261204-platform-engineering-best-practices#G-26`). What provenance do released artefacts carry, and who verifies it?

## Decision drivers

- Anyone can check that an artefact was built by this repository's workflow from a given commit.
- The deploy runs only what CI built.
- No long-lived signing keys or other secrets (0027).
- No cost.
- Effort in proportion to one operator and no outside consumers building on our artefacts yet.

## Considered options

1. No provenance: SBOM and scan only.
2. GitHub artifact attestations (SLSA Build Level 2) for images, their SBOMs and the `k2e-mcp` wheel, verified at deploy.
3. Option 2 plus separate cosign signatures.
4. SLSA Build Level 3 through an isolated reusable build workflow.

## Decision outcome

Chosen: option 2, because it gives verifiable, keyless provenance at no cost with little workflow change.

- From M10.3, the image workflow attests build provenance for every pushed image and attests its SBOM.
- At the first release of `k2e-mcp` (M9), the release workflow attests the wheel before publishing it to PyPI through Trusted Publishing (0027, `research/20261204-platform-engineering-best-practices#G-23`).
- Only the jobs that attest get the `id-token: write` and `attestations: write` permissions; every other job keeps read-only defaults.
- Before running an image, the deploy runs `gh attestation verify` against the image digest and this repository, and refuses an image that fails.
- The MCP guide shows users how to verify the wheel the same way.
- Build Level 3 is revisited if outside parties start depending on our images or wheel.

```mermaid
flowchart LR
  BUILD["Image or wheel build<br/>GitHub-hosted runner"]
  ATTEST["Attest build provenance and SBOM<br/>id-token and attestations write, this job only"]
  REG["Registry or PyPI<br/>Trusted Publishing for the wheel"]
  VERIFY{"gh attestation verify<br/>digest and this repository"}
  RUN["Deploy runs the image"]
  REFUSE["Deploy refuses the image"]
  BUILD --> ATTEST --> REG --> VERIFY
  VERIFY -->|"pass"| RUN
  VERIFY -->|"fail"| REFUSE
```

Option 1 leaves no evidence linking an artefact to a commit, and the deploy would run any image it is given. Option 3 adds a tool and a second signature with no new guarantee, because attestations already sign through Sigstore. Option 4 needs an isolated reusable build workflow so the build cannot influence its own provenance; that protects outside consumers, and there are none yet.

## Consequences

Good:
- Every released image and the MCP wheel can be traced to a workflow run and commit by anyone.
- The deploy refuses images CI did not build.
- No signing keys to store or rotate.
- Releases carry the provenance Scorecard rewards.

Bad:
- Level 2 protects artefacts after the build, not against a compromised build workflow in this repository.
- The deploy depends on GitHub being reachable; while it is not, new deploys stop and the running version stays.
- Two more workflow permissions to keep scoped to the attesting jobs.
