# 0021: Apache-2.0 for code

- Status: Accepted
- Date: 2026-12-04

## Context and problem statement

The repository is public from the start (0027), and no code licence has been chosen. Code published without a licence is all rights reserved: nobody may reuse it, and the OpenSSF Baseline Level 1 and Scorecard checks behind DESIGN.md goal 10 (section 1.1) expect an OSI-approved licence (`research/20261204-platform-engineering-best-practices#G-24`). The repository also holds material that is not ours to license: publisher data and recorded publisher payloads in golden fixtures. Which licence covers the code, and what does it not cover?

## Decision drivers

- An OSI-approved licence that GitHub detects, as OpenSSF Baseline Level 1 and Scorecard expect.
- An explicit patent grant from contributors, not only a copyright licence.
- Easy reuse, including inside organisations: the purpose is a public showcase and a public data service.
- Publisher terms stay in force: the code licence must not appear to relicense data or fixtures (DESIGN.md section 15).
- Decided before the first public push, because history pushed without a licence stays all rights reserved.

## Considered options

1. Apache-2.0.
2. MIT.
3. AGPL-3.0 (or another copyleft licence such as GPL-3.0 or MPL-2.0).

## Decision outcome

Chosen: option 1, Apache-2.0, accepted by the owner (owner decision O15, `docs/plans/20261204-v1-implementation-plan/002-owner-decisions-kickoff.md`), because it is OSI-approved, carries an explicit patent grant and places no conditions on reuse beyond notices.

- The root `LICENSE` holds the Apache-2.0 text. It covers what the project writes: code, configuration, contracts, documentation and generated files.
- Data is not relicensed. Captured, served and exported data stays under each publisher's terms, recorded on its `Source` contract and carried in provenance, exports and the catalog (DESIGN.md section 15, 0006).
- Golden fixtures stay under their publisher's terms, stated in `tests/fixtures/golden/{source}/ATTRIBUTION.md`, and are committed only under the fixture rule in 0027.
- The README states the split in one short paragraph: code under Apache-2.0, data and fixtures under each publisher's terms.
- Contributions are accepted under the same licence (Apache-2.0 section 5); `CONTRIBUTING.md` says so, and there is no separate contributor agreement.

MIT is OSI-approved and shorter but has no explicit patent grant. AGPL-3.0 and other copyleft licences are OSI-approved, but they add obligations for anyone who runs a modified API or redistributes the code, which deters the reuse this project wants; keeping derivatives open is not a goal here.

## Consequences

Good:
- The OSI licence requirement of OpenSSF Baseline Level 1 and Scorecard is met from the first public commit.
- Users and contributors get a patent grant as well as a copyright licence.
- Code and data licences are separate and stated, so the code licence cannot be read as permission to redistribute publisher data.

Bad:
- Two licence regimes in one repository: readers must check `ATTRIBUTION.md` before reusing fixtures.
- Redistributors of modified files must keep notices and state their changes (Apache-2.0 section 4), which is more than MIT asks.
- Apache-2.0 is incompatible with GPL-2.0-only code, so the dependency licence check in CI (DESIGN.md section 12.4) must flag such dependencies.
- Nothing stops proprietary forks.
