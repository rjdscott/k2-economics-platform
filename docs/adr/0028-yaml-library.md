# 0028: ruamel.yaml for contracts and repository tooling

- Status: Proposed
- Accepted when: the owner accepts it by review comment on its pull request (owner task OT4)
- Date: 2026-12-04

## Context and problem statement

Contracts are YAML (0006). From M0.2, repository tooling reads YAML too: `workflow-check` reads GitHub workflow files, `image-check` reads the compose file, and policy tests read `pnpm-workspace.yaml`. No YAML library is a declared dependency yet, and rule 9 needs an ADR for one. The library decides what a file means before any model sees it. Under YAML 1.1 an unquoted region code `NO` loads as `false`, a workflow's `on:` key as `true` and `11:30` as the integer 690. YAML 1.1 and 1.2 both require unique keys, but PyYAML, the usual YAML 1.1 loader, silently keeps the last value of a repeated key. Which library reads and writes YAML in our Python code, and how is it used?

Evidence for every fact below, with sources and observed output: [research record](../research/20261204-yaml-library/001-findings.md) (claim ids C-01 to C-23).

## Decision drivers

- Safe loading by default: no entry point we call constructs arbitrary Python objects.
- Line and column for every `k2e contracts lint` error, model validation errors included, not only syntax errors. This is a new requirement of this ADR: DESIGN.md section 5.6 lists what lint checks, not how it reports positions, and gains this when the ADR is accepted.
- YAML 1.2 scalars: `NO`, `yes`, `on` and `off` stay strings; no sexagesimal or `0`-prefixed octal integers.
- Exact decimals: a value that must be exact reaches the model as a string, never through a binary float (DESIGN.md section 6.6).
- A duplicate key is an error.
- Types that pass mypy `--strict` (rule 8).
- Maintained, with recent releases.
- Licence compatible with Apache-2.0 (0021).
- Small footprint: few dependencies, no compiler at install.
- The laziest option that is correct: library defaults over project code.

## Considered options

1. PyYAML `safe_load`.
2. PyYAML with a project loader: a `SafeLoader` subclass with YAML 1.2 resolvers and a duplicate-key check, and positions from a second pass over `yaml.compose` nodes.
3. ruamel.yaml with its default round-trip loader, `YAML()`.
4. strictyaml.
5. pydantic-yaml, a Pydantic wrapper over ruamel.yaml.

Judged against the drivers (observed on CPython 3.12; claim ids in brackets):

| Driver | 1 PyYAML | 2 PyYAML, own loader | 3 ruamel.yaml `YAML()` | 4 strictyaml | 5 pydantic-yaml |
|---|---|---|---|---|---|
| Safe by default | Yes: `safe_load`; `load` demands a `Loader` (C-03) | Yes | Yes: no constructors for Python objects; unknown tags load as inert data (C-10) | Yes, by design (C-17) | Through ruamel.yaml; its loader type not checked |
| Line and column | Syntax errors only; node positions need `compose` (C-05) | Our code | `lc` on every mapping and sequence (C-12) | In its own schema errors only | None on validation errors (C-18) |
| YAML 1.2 scalars | No: `NO` is `False`, `11:30` is 690 (C-02) | Our code | Yes; ISO dates still load as dates (C-08, C-09) | Every scalar is a string, `null` too (C-17) | Yes |
| Exact decimals | Float | Our code | Float (C-21) | String | Float |
| Duplicate keys | Last wins silently; `{NO: Norway, no: other}` becomes `{False: 'other'}` (C-04) | Our code | `DuplicateKeyError` naming both lines (C-11) | Error | Error |
| mypy `--strict` | With `types-PyYAML` from typeshed (C-06) | Same | Inline `py.typed` (C-13) | Fails, untyped (C-16) | Inline `py.typed` |
| Maintained | 6.0.4, 2026-11-20 (C-01) | Same | 0.19.1, 2026-01-02; PyPI naming risk (C-07, C-15) | 1.7.3, 2023-03-10 (C-16) | 1.7.0, 2026-06-21 (C-18) |
| Licence | MIT | MIT | MIT | MIT | MIT (C-23) |
| Footprint | No dependencies; compiled wheels; a stub package for dev | Same, plus our loader and its tests | No required dependencies; one pure-Python wheel (C-07) | `python-dateutil`; vendors an old ruamel.yaml | ruamel.yaml, Pydantic, `typing-extensions` |

## Decision outcome

Chosen: option 3, ruamel.yaml with `YAML()`, because it is the only option that meets every driver with library defaults: YAML 1.2 scalars, duplicate keys as errors, a loader that cannot build Python objects, positions on every mapping and sequence, and inline types, with no required dependency. Exact decimals need one model rule, which every option except strictyaml needs too.

- ruamel.yaml is the only YAML library our Python code imports: the contract loader in `k2e-contracts` (runtime dependency, M0.5) and repository tooling (root dev group, M0.2a). Constraint `ruamel.yaml>=0.19.1,<0.20`, locked in `uv.lock`; its docs ask dependants to pin (C-15). The `libyaml` and `oldlibyaml` extras are not installed.
- Code loads and writes with `YAML()`, the default round-trip type, and sets neither `typ` nor `version`. It never sets `allow_duplicate_keys` and never registers a constructor.
- `k2e contracts lint` keeps the loaded `CommentedMap` beside the model and maps each Pydantic error location to a line and column with `lc.key`, `lc.value` and `lc.item`. Syntax and duplicate-key errors carry their own position.
- Every contract field typed `Decimal` is written as a quoted string. Its model rejects a float, so lint reports the line instead of storing a rounded value: unquoted `123456789012.123456` otherwise becomes `Decimal('123456789012.12346')` with no error (C-21). M0.4 writes that validator; Pydantic's `Strict()` cannot do it, because it rejects strings too.
- Unquoted ISO dates load as `datetime.date` (C-09). Date fields such as `confirmed_on` are typed `date`; a date-like value meant as a string is quoted, and an unquoted one fails validation with its position.
- No code imports PyYAML. pre-commit, in the root dev group, and yamllint depend on it (C-19), so it can be importable in the workspace environment, but it is not ours. M0.2a enforces this with ruff rule `TID251`, `banned-api` on `yaml` (C-20). Tools such as yamllint keep their own parser; this ADR covers our Python code only.

Option 1 fails the YAML 1.2, duplicate-key and position drivers, and loses data silently: two distinct codes collapse into one `False` key. Option 2 can pass every driver, but only through a loader of our own that re-derives YAML 1.2 from YAML 1.1 resolvers, plus a duplicate-key check and a node-position walk, all needing tests and upkeep; ruamel.yaml ships that as its default. Option 4 keeps decimals exact but refuses the flow style that DESIGN.md section 5 uses throughout unless `dirty_load` is called, returns `null` as the string `'null'`, fails mypy `--strict`, and has not released since March 2023. Option 5 adds a dependency to save the two lines `YAML().load` and `model_validate` take, and its errors carry no position, so lint would still need ruamel.yaml's `lc`.

## Consequences

Good:
- Contracts mean what they say: values such as `NO`, `on` and `yes` stay strings, and a duplicate key fails with both line numbers.
- Every lint error can point at a line and column.
- One library reads and writes YAML, for the scaffolder (M4.7) and the ODCS export (M8.1) too, and round-trip mode keeps comments if a tool ever edits a contract.
- No compiled dependency.

Bad:
- Apparently one maintainer (inferred from the README, not stated), on SourceForge, whose README warns that PyPI's PEP 625 naming rule may block future uploads (C-15). If uploads stop we stay on the locked 0.19 release, and the fallback is option 2.
- A pre-1.0 API that has removed entry points before (0.18). Updates within 0.19 need the contract and hook tests green; moving to 0.20 is a reviewed change.
- Authors quote exact decimals. DESIGN.md section 5.3 writes `max_abs: {percent: 0.5, index: 1.0}` unquoted; the example changes if M0.4 types that field `Decimal`.
- ISO dates still load as dates, which is not strict YAML 1.2; the models' types absorb it.
- A `%YAML 1.1` directive switches a document back to YAML 1.1 (C-08). No contract needs one; lint can reject it if one ever appears.
- Values arrive as ruamel.yaml subclasses (`CommentedMap`, `ScalarFloat`); Pydantic accepts them (C-22), and M0.5's tests load through the real loader to keep it so.
