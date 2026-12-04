# M0.4a contract models: readings where DESIGN section 5 is silent

- Date: 2026-12-04
- Practice: work-plan
- Status: Final
- Author: contract models agent (Opus)
- Links: [001-plan.md](001-plan.md) task M0.4a; [DESIGN.md](../../DESIGN.md) sections 5, 6.2, 6.3, 6.6, 7.4, 7.6 and 8.1; ADRs [0006](../../adr/0006-contract-first.md), [0007](../../adr/0007-archetype-adapters.md), [0028](../../adr/0028-yaml-library.md); models in `packages/k2e-contracts/src/k2e_contracts/models.py`, tests in `packages/k2e-contracts/tests/test_models.py`

## Purpose

M0.4a built the `Source`, `Dataset` and `Calendar` models. Where DESIGN section 5 was silent or ambiguous, the models took a reading; each is listed below with where it is enforced, why, and whether DESIGN section 5 should state it. This record is the input for a DESIGN update in a later wave. The only DESIGN edit made in M0.4a is lead ruling 1: the section 5.3 example quotes its `max_abs` values, and one sentence says exact decimals are written as quoted strings (ADR 0028). Names in "Where enforced" are classes, validators and field types in `models.py`.

## Rules added beyond DESIGN

| # | Rule | Where enforced | Why | DESIGN 5 should state it |
|---|---|---|---|---|
| R1 | A licence with `confirmed: true` records `confirmed_on` and `evidence` | `Licence._confirmation_recorded` | A confirmation without its date and evidence cannot be audited, and the licence gate and the fixture precondition read `confirmed` | Yes, in 5.2 |
| R2 | The source id `product` is reserved | `SourceId` (`_not_reserved`) | A dataset id `product.{name}` would collide with product ids (6.2) | Yes, in 6.2 |
| R3 | `base_url` and `licence.url` use https | `HttpsUrl` | Every v1 publisher serves https; no plain-text fetches | Yes, in 5.2 |
| R4 | `access_terms.max_requests_per_hour` must be written, as null when the publisher states no limit | `AccessTerms` | The 5.2 comment says "null if none stated"; the author states the limit or its absence, never forgets it | Yes, in 5.2 |
| R5 | `third_party_content` and `serving.public` have no default | `Dataset`, `Serving` | The licence gate fails closed: a forgotten field is an error, not a silent value | Yes, in 5.3 |
| R6 | Each dimension has exactly one of `maps_to` or `codelist: source`, and `codelist` takes only `source` | `Dimension._one_code_source` | With neither, the codes have no meaning; with both, two meanings | Yes, in 5.3 |
| R7 | Component ids are unique across dimensions and attributes | `Structure._components_distinct` | `codes_in_codelist` and series metadata address components by id | Yes, in 5.3 |
| R8 | At most one dimension has role `frequency`, and each attribute role appears at most once | `Structure._components_distinct` | `freq`, `unit`, `unit_mult`, `obs_status` and `base_period` are single columns (6.3) | Yes, in 5.3 |
| R9 | `value` bounds fit the storage type: precision 1 to 38, scale 0 to 12, scale at most precision, at most 26 integer digits | `ValueBounds` | A bound wider than decimal(38,12) would pass validation and fail storage (6.3) | Yes, in 5.3 or 6.3 |
| R10 | `ingest.flow_ref` is required for archetype `sdmx` and allowed for no other | `Dataset._ingest_fits` | `flow_ref` is an SDMX agency, dataflow and version; other archetypes have no documented equivalent (N3) | Yes, with the fields of the other archetypes |
| R11 | The dataset id is `{source}.{name}`, and `{source}` equals the `source` field | `Dataset._source_owns_id` | The 6.2 id format, made a rule | Yes, in 5.3 |
| R12 | `ingest.schedule.calendar` is optional; when set, it equals the dataset's source | `Dataset._ingest_fits` | A dataset names its source's calendar, one calendar per source (5.5, 7.4) | Yes, in 5.3 |
| R13 | Every alias, and every new key in `key_mapping`, has one code per key dimension | `Dataset._aliases_fit_key`, `Dataset._keys_of_this_dataset` | An alias is key codes in dimension order (5.3); a `.` inside a code is percent-encoded (6.2), so every `.` separates | Yes, in 5.3 |
| R14 | `serving.featured_series` names declared aliases only | `Dataset._featured_series_declared` | A featured series must resolve | Yes, in 5.3 |
| R15 | `key_mapping` is an optional map from old series key to new series key, both keys of this dataset | `Dataset.key_mapping`, `Dataset._keys_of_this_dataset` | 5.7 names `key_mapping` but gives no shape | Yes, in 5.7 |
| R16 | `codes_in_codelist` names dimensions or attributes that have `maps_to` (accepted by the lead) | `Dataset._checked_components_mapped` | 8.1 says "dimension", but the 5.3 example lists the attribute `OBS_STATUS`; a component without `maps_to` has no conformed codelist to check against | Yes, and 8.1 should say "dimension or attribute" |
| R17 | Each quality check is listed at most once | `Quality._listed_once` | Two entries would give one check two sets of parameters | Yes, in 5.3 |
| R18 | Quality thresholds (`max_pct`, `max_abs` values) are zero or more | `Threshold` | A negative threshold has no meaning | Yes, in 5.3 |
| R19 | Calendar entries name datasets of the calendar's own source (`{id}.{name}`), and no entry is listed twice | `Calendar._entries_of_this_source` | One calendar per source (5.5); a repeated entry is a copy error | Yes, in 5.5 |
| R20 | Booleans and integers are strict: `"yes"` or `"true"` is not true, `"20"` is not 20 | `StrictBool`, `StrictInt` | Under YAML 1.2 these load as strings; lax validation would turn them into values silently | Yes, beside the exact-decimal sentence |
| R21 | A date is a date or a `YYYY-MM-DD` string, never a number | `Day` | pydantic reads a number as Unix time | No, a model detail |

## Required and optional fields

| # | Rule | Where enforced | Why | DESIGN 5 should state it |
|---|---|---|---|---|
| O1 | Fields the examples write are required, except where DESIGN says "may", "where needed" or gives a default | All models | The examples are the only statement of shape | Yes, as a field table per kind |
| O2 | Optional: `licence_override`, `tags`, `series_aliases`, `quality`, `key_mapping`, `ingest.incremental`, `ingest.schedule.calendar`, `structure.attributes`, `structure.fiscal_year_start`, the calendar entry `note`, and `evidence` and `confirmed_on` in both `licence` and `access_terms` | All models | `evidence` and `confirmed_on` stay optional so lint (M0.5) can report missing access terms under its own error code; R1 covers the licence | Yes, as above |
| O3 | `incremental.overlap` defaults to `PT24H` and `incremental.full_fetch_every` to `P7D` | `Incremental` | DESIGN 7.6 states both defaults | Yes, in 5.3 |

## Closed lists

| # | Rule | Where enforced | Why | DESIGN 5 should state it |
|---|---|---|---|---|
| C1 | Archetypes: `sdmx`, `rba_table`, `apra_xlsx` | `Archetype` | ADR 0007: v1 plus `apra_xlsx`, which M1.6 capture contracts use; `ckan` and `rest_json` join when built | Yes, in 5.2 |
| C2 | Dimension roles: `measure_type`, `concept`, `adjustment`, `geography`, `frequency` | `Dimension.role` | The five in the 5.3 example. OECD, BIS and RBA may need more; adding one is a model change | Yes, as a role table in 5.3 |
| C3 | Attribute roles: `unit`, `unit_multiplier`, `status`, `base_period` | `Attribute.role` | The four in the 5.3 example | Yes, as above |
| C4 | Blocking quality entries take only `codes_in_codelist`; warning entries take `row_count_change`, `revision_magnitude` or `series_discontinued`, one check per entry | `BlockingCheck`, `WarningCheck` | The severities of 8.1; the other standard checks take no parameters, so a contract never lists them | Yes, in 5.3 |
| C5 | `Dataset.archetype` is required; it is not checked against the Source's archetype | `Dataset.archetype` | The 5.3 example writes it, while 5.1 calls the Source's archetype a default; whether a dataset may differ is not stated | Yes: say whether a dataset may differ from its source |

## Placement and formats

| # | Rule | Where enforced | Why | DESIGN 5 should state it |
|---|---|---|---|---|
| P1 | `fiscal_year_start` sits in `structure`, next to `period_anchor`, written `MM-DD` for a day that exists in every year (so not `02-29`) | `Structure.fiscal_year_start`, `MonthDay` | 6.6 names the field, but no example places it | Yes, in 5.3 |
| P2 | Durations stay ISO 8601 strings as written (`PT30S`, `PT24H`, `P1M`); a number is rejected | `Duration` | `P1M` is a calendar month, not a fixed span; a bare number has no unit | Yes, in 5.3 |
| P3 | Scope period bounds are SDMX periods: `YYYY`, `YYYY-MM`, `YYYY-MM-DD` (a real day) or a reporting period such as `2025-Q3`; an unquoted ISO date is kept as its string; `from` is `from_` in Python | `Period`, `Periods` | 5.3 shows only nulls | Yes, in 5.3 |
| P4 | `ingest.scope.key` is one token without spaces; the SDMX key grammar and its dimension count are not checked | `ScopeKey` | The scope is archetype-generic; its grammar per archetype is not documented | Yes, per archetype |
| P5 | `ingest.schedule.fallback_poll` is a five-field cron expression; presets such as `@daily` are refused | `Cron` | 5.3 shows one cron expression | Yes, in 5.3 |
| P6 | `version` is plain `MAJOR.MINOR.PATCH`, with no pre-release or build part | `SemVer` | 5.7 says semver; contracts never need pre-releases | Yes, in 5.7 |

## Character sets

DESIGN 6.2 gives identifier shapes, not character sets. All rows are field types in `models.py`; each should go into the 6.2 identifier table.

| # | Rule | Where enforced | Why |
|---|---|---|---|
| I1 | Source id `[a-z][a-z0-9_]*`; dataset id `{source}.{name}`, both parts of that shape | `SourceId`, `DatasetId` | Matches `abs`, `rba`, `abs.cpi`, `rba.f1`, `abs.cpi_q` |
| I2 | Series alias `[a-z][a-z0-9_]*` | `Alias` | Matches `headline_yoy` |
| I3 | Component id `[A-Za-z][A-Za-z0-9_-]*` | `ComponentId` | SDMX identifiers (NCName-like) |
| I4 | Codelist reference `k2e:` then `[A-Z][A-Z0-9_]*` | `CodelistRef` | Matches `k2e:MEASURE_TYPE` |
| I5 | Key codes use `A-Za-z0-9_~-` or a `%XX` escape, separated by `.`; a series key is `{dataset_id}:{codes}` | `KeyCodes`, `SeriesKey` | 6.2 percent-encodes each code; these are the unreserved characters of a URI |
| I6 | `flow_ref` is SDMX agency (dotted identifiers), dataflow id `[A-Za-z0-9_@$-]+` and a version of digits and dots | `FlowRef` | SDMX REST flow references, as `ABS,CPI,2.0.0`; OECD agencies are dotted |
| I7 | Unit codes (the keys of `max_abs`) `[A-Za-z0-9][A-Za-z0-9_-]*` | `UnitCode` | No `k2e:UNIT` codes are documented yet; membership is checked once codelists exist (M0.4b, M0.5) |
| I8 | Tags `[a-z0-9][a-z0-9_-]*`; `owner` a handle `[A-Za-z0-9][A-Za-z0-9_.-]*`; licence id `[A-Za-z0-9][A-Za-z0-9.+-]*` | `Tag`, `Owner`, `LicenceId` | Licence ids are SPDX-like: `CC-BY-4.0`, `RBA-Financial-Data` |
| I9 | Time zone name shape `[A-Za-z][A-Za-z0-9_+-]*` with further `/`-separated parts | `TimeZoneName` | Matches `UTC`, `Australia/Sydney`, `Etc/GMT+10`; existence is lint's (T2) |

## Calendar times

| # | Rule | Where enforced | Why | DESIGN 5 should state it |
|---|---|---|---|---|
| T1 | `scheduled_at` is a local date and time with no offset: a quoted `YYYY-MM-DDTHH:MM`, seconds optional, or an unquoted naive timestamp; any offset is rejected | `LocalTime` | 5.5 says local time in the entry's IANA zone; an offset would contradict the zone | Yes, in 5.5 |
| T2 | `timezone` is checked for shape only | `TimeZoneName` | Whether a zone exists needs the zone database, which is IO, and the models are pure; lint already has a non-IANA timezone rule (M0.5) | Yes: name lint as the check |

## Not done in M0.4a

| # | Rule | Where it belongs | Why not in the models | DESIGN 5 should state it |
|---|---|---|---|---|
| N1 | Rules that read one contract but carry their own lint error code: an `rba` source uses licence id `RBA-Financial-Data`; `automated_access` is `permitted` with `evidence` and `confirmed_on`; `politeness` stays within `max_requests_per_hour` (per minute against per hour: lint must define the comparison, for example 60 times `max_requests_per_minute` at most `max_requests_per_hour`) | `k2e contracts lint`, M0.5 | The M0.5 plan gives each its own file in `tests/contracts/invalid/` and error code; a model error would report them as schema violations | Yes, the comparison in 5.2 |
| N2 | Cross-contract rules: the licence gate, `licence_override` only narrows, the calendar id is a source id, entries name declared datasets, references resolve, `incremental` requires `completeness: partial` (M4.4) | `k2e contracts lint`, M0.5 and M4.4 | They need other contracts, or PLAN defers them | Already in 5.6 |
| N3 | Ingest fields for `rba_table` and `apra_xlsx` (table id or URL, sheet and range mapping) are not documented, so contracts on those archetypes cannot say what to fetch | DESIGN 5.3 and the models, before M1.6 | Nothing to model yet; M1.6 capture contracts need them | Yes, before M1.6 |
| N4 | A calendar entry's local time must exist and be unambiguous in its zone: no time skipped or repeated by a daylight-saving change, so it converts to one UTC instant (the fetch log records UTC, 7.3) | `k2e contracts lint`, M0.5 | Needs the zone database (IO) | Yes, in 5.5 |
| N5 | Not checked anywhere yet: a dataset's archetype equals its source's (C5); the `frequency` dimension has `maps_to`; `unit` and `status` attributes have `maps_to` (6.3 stores conformed codes); the scope key has one part per dimension | Candidates for the models or lint | DESIGN does not state them | Yes, if adopted |

## After independent review

The [wave 2 review](../../reviews/20261204-m0-wave-2/001-review.md) (R-010) found four readings above that go beyond or against DESIGN and are enforced before anyone decided them:

- C2 and C3 close the role lists, so a dimension or attribute whose role is not listed cannot be declared; OECD, BIS and RBA may need more roles.
- C5 requires `archetype` on every dataset, while DESIGN 5.1 calls the Source's archetype a default.
- R16 extends DESIGN 8.1's "dimension" to attributes.

These four are put to the owner in [007-wave-2-findings.md](007-wave-2-findings.md) (W2-4), with the alternative of relaxing the models to DESIGN's wording until decided (C5: optional, defaulting to the Source's archetype). O1, a field table per kind in DESIGN 5, is queued for the DESIGN update this record feeds. The review's R-015 lists formats and bounds the models accept that are looser than DESIGN or the storage types; whichever are left to M0.5 lint rather than the models are to be named here when R-015 is fixed.
