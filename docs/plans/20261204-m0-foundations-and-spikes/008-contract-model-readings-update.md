# M0.4a contract models: readings changed by the wave 2 review fixes

- Date: 2026-12-04
- Practice: work-plan
- Status: Final
- Author: lead session, documentation fix agent (Opus)
- Links: follow-up to [006-contract-model-readings.md](006-contract-model-readings.md); [wave 2 review](../../reviews/20261204-m0-wave-2/001-review.md) R-004 and R-015; [review fixes](../../reviews/20261204-m0-wave-2/002-fixes.md); commits `aa36d03` (R-004) and `807c596` (R-015); models in `packages/k2e-contracts/src/k2e_contracts/models.py`

## Purpose

006 stays as written. This record lists which of its readings the R-004 and R-015 fixes superseded or tightened, and the rules they added that 006 has no row for. The four readings put to the owner (C2, C3, C5 and R16, in 007 W2-4) are unchanged. Like 006, every row is input for the DESIGN section 5 update; only blank text is stated in DESIGN so far (5.2), because it follows from the licence gate.

## Superseded

| 006 | Was | Now | Where enforced |
|---|---|---|---|
| P4 | `ingest.scope.key` is one token; the SDMX key grammar and its dimension count are not checked | Still one token for every archetype. For archetype `sdmx`, the key is `all` or an SDMX key: positions joined by `.`, each empty or SDMX ids joined by `+`, with one position per dimension. `ALL` is not `all`. `structure` is now declared before `ingest`, so the check can read it | `Dataset._ingest_fits`, `_SDMX_KEY` |
| N5, in part | "The scope key has one part per dimension" is checked nowhere | Checked for archetype `sdmx` (P4 above); the other N5 items are still open | As P4 |

## Tightened

| 006 | Was | Now | Where enforced |
|---|---|---|---|
| R1, and every text field | `evidence`, `title`, `attribution`, `description` and the calendar `note` need one character | They need a non-space character; the value is kept as written. Blank `evidence` no longer confirms a licence or access terms (R-004) | `Text` (`_not_blank`) |
| R3 | `base_url` and `licence.url` use https | Also no userinfo, and a host name, not an IP address literal | `HttpsUrl` (`_named_host`) |
| R14 | Featured series name declared aliases | Also each listed at most once | `Serving.featured_series` (`_unique`) |
| R15 | `key_mapping` maps keys of this dataset | Also no key maps to itself | `Dataset._keys_of_this_dataset` |
| R16 | `codes_in_codelist` names components with `maps_to` | The reading is unchanged; each component is now listed at most once | `BlockingCheck` (`_unique`) |
| R18, and exact decimals (ADR 0028) | Thresholds are zero or more; any string, int or `Decimal` is taken | An exact decimal fits decimal(38,12): at most 26 integer digits and 12 places, no exponent, spaces or underscores. A `Decimal` is checked in fixed point, and JSON output is fixed point (`0.000000000001`, not `1E-12`), so a dump validates again | `ExactDecimal` (`_exact_decimal`) |
| R19 | Calendar entries name the calendar's own datasets, none twice | Also at least one entry | `Calendar.entries` |
| P2 | Durations stay ISO 8601 strings as written | Also positive: `PT0S`, `P0D` and `P0M` are refused | `Duration` (`_iso_duration`) |
| P3 | `YYYY`, `YYYY-MM`, a real `YYYY-MM-DD`, or a reporting period such as `2025-Q3` | The period must exist: year 0001 or later; `A1`, `S1` to `S2`, `T1` to `T3`, `Q1` to `Q4`, `M01` to `M12` (two digits), an ISO week the year has, a day of the year the year has. `from` must not start after `to` ends | `Period` (`_period`, `_period_span`), `Periods._from_not_after_to` |
| P5 | A five-field cron expression, no presets | Each field within its bounds (minute 0 to 59, hour 0 to 23, day 1 to 31, month 1 to 12 or `JAN` to `DEC`, weekday 0 to 7 or `SUN` to `SAT`); items are `*`, `?`, values or ranges, with an optional step of 1 to 99; a reversed range is refused | `Cron` (`_cron`) |

## Added, with no row in 006

| Rule | Where enforced |
|---|---|
| Positive integers fit a 32-bit integer (at most 2,147,483,647): `max_requests_per_minute`, `max_requests_per_hour` | `PositiveInt` |
| `politeness.max_retries` is at most 10 | `Politeness.max_retries` |
| `tags` lists each tag at most once | `Dataset.tags` (`_unique`) |

## Still open

The review's R-015 also listed two inputs that the models still accept. Neither is assigned yet, to the models or to M0.5 lint:

- `-0` as an exact decimal.
- A far-future `confirmed_on`, such as 9999-12-31. A check against today's date needs a clock, so it fits lint better than the pure models.
