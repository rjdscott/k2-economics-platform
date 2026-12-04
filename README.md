# K2 Economics Platform

[![CI](https://github.com/rjdscott/k2-economics-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/rjdscott/k2-economics-platform/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://api.securityscorecards.io/projects/github.com/rjdscott/k2-economics-platform/badge)](https://scorecard.dev/viewer/?uri=github.com/rjdscott/k2-economics-platform)
[![Licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-blue.svg)](LICENSE)

A contract-driven, tri-temporal data platform for public economic data from the ABS, RBA, APRA, OECD and BIS. It keeps every published value together with when it was true, when it was known and when it was published, so a figure can be reproduced as it stood on any past date. It serves data products through a REST API, an MCP server for AI agents and a catalog UI.

## Status

Milestone M0, foundations and spikes. The design ([docs/DESIGN.md](docs/DESIGN.md)) and the v1 plan ([docs/PLAN.md](docs/PLAN.md)) are complete. No pipeline code exists yet, and the CI badge shows no status until the first workflow lands in M0. Decisions are recorded in [docs/adr/](docs/adr/).

## Architecture

```mermaid
flowchart LR
  PUB["Publishers<br/>ABS, RBA, APRA, OECD, BIS"] --> K2E["K2 Economics Platform"]
  K2E --> USERS["Analysts and developers<br/>REST API and catalog UI"]
  K2E --> AGENTS["AI agents<br/>MCP server"]
  BUILDERS["Data product builders"] -->|"contracts and dbt models by PR"| K2E
```

The full container view is in [docs/DESIGN.md](docs/DESIGN.md), section 3.

## Quickstart

Not available yet. There is nothing to install or run until the CLI and the core stack land in M0 and M1. The quickstart will appear here, and be tested on every change, in M11. What works today is reading the design, the plan and the ADRs.

## Licence

Code is released under the [Apache-2.0 licence](LICENSE). Data stays under each publisher's own terms and is not relicensed by this repository. Fixtures keep the attribution in their per-source `ATTRIBUTION.md`.

## Contributing and security

Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request, and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for how we work together. Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md). To cite the project, see [CITATION.cff](CITATION.cff).
