# 0006: Contract-first platform

- Status: Amended by 0026
- Date: 2026-12-04

## Context and problem statement

Validation, quality checks, silver models, product alignment, API metadata, catalog pages, release calendars, licences and lineage all need the same facts about each dataset. Stated more than once, they drift. Where do those facts live?

## Decision drivers

- One place to change a fact; everything else is generated.
- Machine-checked rules: licence gate, series key stability, units.
- Change classification that CI can enforce.
- Covers our temporal model, archetypes, calendars and products, not only table schemas.

## Considered options

1. Open Data Contract Standard (ODCS, Bitol project) as the contract format.
2. dbt YAML (sources, models, tests) as the source of truth.
3. Per-tool configuration written by hand.
4. Own YAML contract kinds, validated by Pydantic models and compiled into each tool's format.

## Decision outcome

Chosen: option 4.

- Contract kinds in `contracts/`: `Source`, `Dataset`, `Codelist`, `Product`, `Calendar`. Pydantic models in `k2e-contracts` validate them and export JSON Schema.
- Licence lives on `Source`: `licence = {id, url, confirmed, confirmed_on, evidence}`. A `Dataset` may only narrow it (`licence_override`, `third_party_content: bool`). `k2e contracts lint` fails when `serving.public: true` lacks a confirmed source licence or has `third_party_content: true`. RBA statistical data uses licence id `RBA-Financial-Data`, not CC BY.
- `Dataset` declares key dimensions in order, `series_aliases`, ingest completeness and scope, and `period_anchor` and `fiscal_year_start` where needed. `value.precision/scale` is a validation bound only.
- `Product` declares inputs as `{as}.{alias}`, each input's expected conformed unit, alignment rules, and `outputs` with id, unit, scale and description. The dbt model is the only implementation, so contracts carry no formula strings (0016).
- `Calendar` holds hand-maintained release dates in `contracts/calendars/`, validated by lint.
- `k2e contracts build` generates the JSON Schema, the OpenAPI document (exported from the API, which embeds contract enums), pandera schemas, the per-dataset dbt silver models, dbt sources and tests, view definitions (0014), DAG specs, OpenLineage facets, catalog JSON and contract docs (DESIGN.md section 5.6). Generated files are never hand-edited.
- Contracts use semver. `k2e contracts diff` classifies changes and CI enforces the bump. Any change to key dimensions, their order or their codes is major and needs an old-to-new key mapping. v1 serves one contract version at a time: a breaking change ships with a deprecation notice and the key mapping, not side-by-side versions.

```mermaid
flowchart LR
  C["contracts/<br/>Source, Dataset, Codelist, Product, Calendar"]
  LINT["k2e contracts lint"]
  DIFF["k2e contracts diff<br/>semver bump enforced in CI"]
  BUILD["k2e contracts build"]
  O1["JSON Schema and OpenAPI<br/>committed, generated marker"]
  O2["pandera schemas<br/>dbt silver models, sources and tests"]
  O3["DuckDB view definitions"]
  O4["DAG specs"]
  O5["OpenLineage facets<br/>catalog JSON, contract docs"]
  O6["ODCS export, 0026"]
  C --> LINT
  C --> DIFF
  C --> BUILD
  BUILD --> O1
  BUILD --> O2
  BUILD --> O3
  BUILD --> O4
  BUILD --> O5
  BUILD --> O6
```

ODCS describes table schemas, quality and SLAs well, but has no notion of archetype ingest, vintages, completeness scope, calendars or product alignment; we would live in custom extensions. `k2e contracts build` instead generates an ODCS export of each dataset and product contract (0026). dbt YAML covers transforms only. Hand-written per-tool config is the drift we want to remove.

## Consequences

Good:
- One change reaches every consumer through one compiler.
- The licence gate and key rules are enforced by lint, not by review.

Bad:
- The compiler is critical code and needs thorough tests.
- Our own format is less familiar than a standard; the JSON Schema and generated docs offset this.
- Without side-by-side versions, a breaking change makes consumers move at once.
