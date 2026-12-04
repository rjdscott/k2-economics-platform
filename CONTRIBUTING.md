# Contributing

Thank you for your interest. The project is at milestone M0, so the most useful contributions today are reviews of the design and plan.

## Before you start

- Read [CLAUDE.md](CLAUDE.md) for the working rules and the definition of done.
- Read [docs/PLAN.md](docs/PLAN.md) for the current milestone and its tasks, and [docs/DESIGN.md](docs/DESIGN.md) for the design.
- Open an issue to discuss a change before large work.

## Pull requests

- Branch from `main` and open a pull request. Nothing is pushed to `main` directly.
- Write the failing test first, then the smallest change that passes it.
- Pull requests are squash-merged, so the pull request title becomes the commit on `main`. It must be a Conventional Commit, for example `feat(adapters): add the rba_table archetype` or `fix(core): handle an empty vintage`.
- Keep one logical change per pull request.
- Contracts are the source of truth. Change the contract first, then regenerate. Never hand-edit generated files.
- Do not add a significant dependency without an ADR.
- Never commit secrets, personal details or publisher content that is not licensed for redistribution.

## Licence of contributions

By contributing you agree that your contribution is licensed under the [Apache-2.0 licence](LICENSE), as set out in section 5 of that licence.

## Conduct and security

Follow the [Code of Conduct](CODE_OF_CONDUCT.md). Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).
