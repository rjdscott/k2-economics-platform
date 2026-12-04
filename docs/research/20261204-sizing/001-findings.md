# Research: platform sizing for v1 and v1.1 datasets

- Date: 2026-12-04
- Practice: research
- Status: Complete (estimates; real payloads needed to tighten them, see "To measure after the owner confirms terms")
- Author: Sonnet agent for the lead session (PLAN M0.11); model script size.py
- Links: PLAN.md M0.11 and M2.12; DESIGN.md sections 6.1, 6.3, 7.3, 7.4, 9.2, 10.1, 10.3, 11.5; [publisher and tooling facts](../20261204-publisher-and-tooling-facts/001-findings.md); consumers: spike S1 (M0.13) partitioning, `make bench` (M2.12), `k2e maintain`, ADR 0017 (capture runner)
- Verified against sources on 2026-12-04: see docs/plans/20261204-m0-foundations-and-spikes/005-wave-1-verification.md

## Question

How many series, rows, files and bytes does each v1 and v1.1 input produce today and after five years in the append-only tri-temporal model, so that the S1 partitioning, the M2.12 benchmark, the hourly capture job and Iceberg maintenance are sized on numbers and not guesses?

## Method and limits

- Built from publisher documentation, release calendars and catalogue pages only. No request went to any publisher's data, API or structure endpoint, and no file was downloaded (lead ruling 3). Outbound requests were page reads with a generic client and no project details.
- The pages state release frequency and dimensions. They do not state series counts, history depth or revision size. **Every series count, history depth, revision rate and byte-per-row figure below is therefore an assumption**, labelled A-nnn, with low, expected and high values. Only the claims table (C-nnn) is sourced.
- The model is deterministic and short ([size.py](size.py)), so any assumption can be changed and the totals recomputed.

## Claims

| ID | Claim | Status | Evidence | Source URL | Accessed |
|---|---|---|---|---|---|
| C-001 | ABS Labour Force is monthly | confirmed | "released on the third Thursday of each month"; next 17 Dec 2026 (November 2026 reference), then 21 Jan 2027 | https://www.abs.gov.au/statistics/labour/employment-and-unemployment/labour-force-australia/latest-release | 2026-12-04 |
| C-002 | Labour Force publishes many tables | confirmed | About 52 monthly data files, 10 quarterly files, 1 concordance, plus zip archives (agent count from the download list) | same as C-001 | 2026-12-04 |
| C-003 | Labour Force seasonally adjusted and trend history is revised every month | confirmed | "Seasonal factors are re-estimated each month ... revisions each month to estimates for earlier periods"; trend "does result in revisions in addition" | https://www.abs.gov.au/methodologies/labour-force-australia-methodology/oct-2026 | 2026-12-04 |
| C-004 | Labour Force population benchmarks are revised quarterly and the ERP series every five years | confirmed | "population benchmarks are revised on a quarterly basis"; rebenchmark in February, May, August, November; "Every five years, the ERP series are revised" | same as C-003 | 2026-12-04 |
| C-005 | Labour Force had a published correction | confirmed | UDJ1 and UDJ2 "corrected in the October 2026 publication" (April to September 2026 periods) | same as C-001 | 2026-12-04 |
| C-006 | ABS CPI is monthly, quarterly tables are updated with the quarter-end months | confirmed | Latest reference October 2026, released 25 Nov 2026; "fourth Wednesday of each month" from February 2027; Tables 17 and 18 "updated with the March, June, September and December releases" | https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia/latest-release | 2026-12-04 |
| C-007 | CPI release has 21 files and these dimensions | confirmed | 18 numbered tables, 2 appendices, 1 conversion file; index numbers and percentage changes (monthly, annual); groups, sub-groups, expenditure classes; seasonally adjusted and analytical (trimmed mean, weighted median) series; weighted average of 8 capital cities plus each capital; 11 groups plus all groups | same as C-006 | 2026-12-04 |
| C-008 | CPI revision policy | unconfirmed | The release page states none. It says only that quarterly CPI "has been re-referenced and aligned to the new monthly CPI series" | same as C-006 | 2026-12-04 |
| C-009 | CPI monthly history starts April 2024 | confirmed | Prior research finding C-002 of the facts record: "Monthly data goes back to April 2024" | [001-findings.md](../20261204-publisher-and-tooling-facts/001-findings.md) item 2 | 2026-12-04 |
| C-010 | ABS Wage Price Index is quarterly | confirmed | "updated and released every quarter"; September 2026 quarter released 18 Nov 2026; next December 2026, March 2027, June 2027 | https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/wage-price-index-australia/latest-release | 2026-12-04 |
| C-011 | WPI tables and dimensions | confirmed | 15 time series tables (Tables 1 to 9b), 8 quarterly, 7 with financial-year versions; sectors (private, public, levels of government); 8 states and territories; 18 industries plus all; original, seasonally adjusted, trend; method of setting pay; with or without bonuses | same as C-010 | 2026-12-04 |
| C-012 | WPI revision policy and series start | unconfirmed | Not stated on the release page; earliest data shown September 2011 | same as C-010 | 2026-12-04 |
| C-013 | ABS Job Vacancies is quarterly with February, May, August, November reference months | partly | From a search-result summary, not the page itself (peer review R-015). Latest is August 2026, published 1 Oct 2026; next November 2026 on 13 Jan 2027; tables give trend, seasonally adjusted and original for private, public, total, by state and sector | https://www.abs.gov.au/statistics/labour/jobs/job-vacancies-australia/latest-release (via search result summary) | 2026-12-04 |
| C-014 | RBA F1 is daily, F2 table is updated weekly, F1.1 and F2.1 are monthly | confirmed | F1 "Daily (D) ... 9.15 am"; F2 "Weekly (W) ... Fridays, for daily yields up to 2 business days earlier"; F1.1 and F2.1 monthly | https://www.rba.gov.au/statistics/tables/frequency-statistical-releases.html | 2026-12-04 |
| C-015 | RBA D1, D2, D5 are monthly (last business day); F5, F6 monthly (5 business days after month end) | confirmed | Frequency page rows for D1, D2, D5, F5, F6 | same as C-014 | 2026-12-04 |
| C-016 | RBA publishes no series counts on its table index | confirmed | The tables index page gives titles only, no counts | https://www.rba.gov.au/statistics/tables/ | 2026-12-04 |
| C-017 | APRA monthly ADI statistics is monthly with a data file and a back series | confirmed | "Monthly authorised deposit-taking institution statistics October 2026", XLSX, 329.89 KB, 30 Nov 2026; back-series "March 2019 - October 2026", XLSX, 2.62 MB, 30 Nov 2026; next 4 Jan 2027 | https://www.apra.gov.au/monthly-authorised-deposit-taking-institution-statistics | 2026-12-04 |
| C-018 | APRA page gives no institution count, sheet count or resubmission wording | confirmed (absence) | "Not stated on the page" | same as C-017 | 2026-12-04 |
| C-019 | Parquet defaults in Iceberg: zstd codec, 128 MB row groups | confirmed | "write.parquet.compression-codec zstd"; "write.parquet.row-group-size-bytes 134217728 (128 MB)" | https://iceberg.apache.org/docs/latest/configuration/ | 2026-12-04 |
| C-020 | Iceberg default target data file size and snapshot retention defaults | unconfirmed | Not found in the part of the page read; 512 MB target is an assumption (A-014) | same as C-019 | 2026-12-04 |
| C-021 | ABS response bytes differ between fetches, so landing keys (sha256 of bytes) are unique per fetch | partly | ABS documentation states `meta.id` changes with every request: "id - a unique identifier for this response, the ID will change with every request even if you are calling the same data." It describes `meta.prepared` only as "timestamp for when the message was prepared. Time zone is the sender's location, for the ABS Data API this is Australian Eastern Standard Time." The documentation does not say `prepared` equals the request time; that rests on one live test in the facts record (item 1). Landing key is `{sha256}` of exact bytes (DESIGN 6.1). Either field makes every response unique. | https://www.abs.gov.au/about/data-services/application-programming-interfaces-apis/data-api-user-guide/understanding-sdmx-data ; DESIGN.md section 6.1; facts record item 1 | 2026-12-04 |

## Assumptions

Series counts are the largest unknown. Each is a count of distinct `series_key` after the contract's scope is applied. The expected case assumes the contract captures a useful subset of the documented cross product, the high case the whole documented dataflow.

| ID | Assumption | Low / expected / high | Basis |
|---|---|---|---|
| A-001 | Series count S per dataset | table below | Dimension lists in C-007, C-011, C-013; counts themselves unknown |
| A-002 | History depth H, periods per series today | table below | CPI from April 2024 (C-009); WPI from 2011 (C-012, 60 expected); LF monthly since 1978 is 586 periods for headline series, fewer for detailed ones; daily RBA start dates unknown |
| A-003 | Revised share rho and revised depth K | table below | LF SA and trend revised monthly (C-003); CPI mostly unrevised (C-008); national accounts revised heavily (not checked); RBA daily market data almost never revised |
| A-004 | First capture is one backfill vintage of S times H rows | n/a | DESIGN 6.3 rule 5; archive vintages (M0.10) would add rows and are excluded |
| A-005 | Bytes per observation in a response | 25 / 40 / 80 B (SDMX-JSON); 8 / 12 / 20 B per cell (RBA CSV); APRA observed (C-017) | Typical JSON array element with value and attribute indexes; unmeasured |
| A-006 | Payload overhead | 20% | Headers, structure, metadata rows |
| A-007 | Silver parquet bytes per row | 50 / 70 / 110 B | decimal(38,12) is 16 B fixed; `row_hash` (67 hex characters) compresses to about 35 B; the rest dictionary-encoded strings and dates, zstd (C-019) |
| A-008 | Bronze parquet bytes per row | 40 / 60 / 90 B | Source codes, no hash column |
| A-009 | Bronze writes per release, as a multiple of one full payload | 0.05 / 1 / 2 | Low: incremental fetch (`updatedAfter`). Expected: full parse per release. High: plus one parser-version reprocess |
| A-010 | Landed objects per year (ABS) | N + 52 / 2N + 1460 / 3N + 8760 | Low: probe by `updatedAfter` with `serieskeysonly`, then fetch on change, plus a weekly fallback. Expected: DESIGN 7.4 example `fallback_poll: "0 */6 * * *"` (1,460 per year) plus 2 fetches per release. High: every hourly capture run. Because `meta.id` changes on every request (documented) and `meta.prepared` differed in one live test (C-021), every ABS fetch lands a new object |
| A-011 | Landed objects per year (RBA) | N / 1.5N / 2N + 365 | Unchanged bytes dedupe by sha256 (assumed: the RBA file is byte-identical when unchanged, not verified); manifests are still written per fetch |
| A-012 | Export bytes per row | 40 / 60 / 100 B (Parquet plus CSV) | DESIGN 10.3: every vintage writes the whole dataset as of that vintage; XLSX excluded |
| A-013 | Payload growth over five years | 1 + 2.5 n / H | Mean payload is the average of start and end size |
| A-014 | Iceberg target file size 512 MB | n/a | Iceberg convention; C-020 unconfirmed; to set explicitly in S1 |

### Per-dataset inputs (S, H, rho, K; N releases per year; n new periods per series per year)

Columns S, H, rho, K list low / expected / high.

| Dataset | Release | N | n | S | H | rho | K | Note |
|---|---|---|---|---|---|---|---|---|
| abs.cpi | v1 | 12 | 12 | 2,000 / 6,000 / 15,000 | 31 | .02 / .05 / .10 | 1 / 2 / 4 | C-006, C-007, C-009 |
| abs.cpi_q | v1 | 4 | 4 | 1,500 / 4,000 / 10,000 | 60 / 120 / 300 | .02 / .05 / .10 | 1 / 2 / 4 | Quarterly, reinstated April 2026; start of Data API history unknown |
| rba.f1 | v1 | 252 | 252 | 10 / 20 / 30 | 3,000 / 3,800 / 9,000 | 0 / .001 / .005 | 1 / 1 / 2 | Daily; one row per business day; start date unknown (A-002) |
| rba.f2 | v1 | 52 | 252 | 8 / 15 / 30 | 3,000 / 3,800 / 9,000 | 0 / .001 / .005 | 1 / 1 / 2 | Table updated weekly, rows are daily (C-014) |
| abs.lf | v1 | 12 | 12 | 3,000 / 12,000 / 40,000 | 300 / 400 / 586 | .30 / .50 / .60 | 4 / 12 / 36 | C-001 to C-005 |
| abs.jv | v1 | 4 | 4 | 200 / 600 / 1,500 | 40 / 60 / 100 | .05 / .15 / .30 | 1 / 3 / 6 | C-013 |
| abs.wpi | v1 | 4 | 4 | 500 / 1,500 / 4,000 | 60 / 60 / 120 | .01 / .05 / .10 | 1 / 2 / 4 | C-010 to C-012 |
| abs.dwelling_values | v1.1 | 4 | 4 | 100 / 300 / 800 | 30 / 30 / 40 | .05 / .10 / .20 | 2 / 4 / 6 | Dataset not yet fixed in DESIGN 9.2; page not read |
| abs.lending_indicators | v1.1 | 12 | 12 | 500 / 2,000 / 6,000 | 150 / 250 / 300 | .10 / .30 / .50 | 3 / 6 / 12 | Page not read |
| abs.household_income | v1.1 | 4 | 4 | 200 / 500 / 1,500 | 150 / 250 / 260 | .30 / .50 / .70 | 8 / 12 / 20 | National accounts; heavy revision assumed; page not read |
| rba.d1, rba.d2 | v1.1 | 12 | 12 | 20 to 50; 50 to 120 | 400 to 600 | 0 to .10 | 1 to 6 | C-015 |
| rba.f5, rba.f6 | v1.1 | 12 | 12 | 15 to 40; 25 to 80 | 100 to 300 | 0 to .02 | 1 to 2 | C-015 |
| apra.madis | v1.1 (parsed), captured from M1 | 12 | 12 | 3,000 / 8,000 / 20,000 | 92 | .01 / .02 / .05 | 2 / 3 / 6 | C-017; 92 months March 2019 to October 2026; institution count unknown (C-018) |

The v1.1 ABS and RBA input lists are not fixed in DESIGN 9.2 ("to confirm"). The choice above (dwelling values, lending indicators, household disposable income from the national accounts, RBA D1, D2, F5, F6) follows the product input text and is a placeholder. `abs.building_approvals` is excluded (fixture only, never captured or served). WPI is shared with housing affordability and counted once.

## Formulas

For one dataset, with S, H, n, N, rho, K as above:

- Rows today (first vintage): `R0 = S x H`
- Rows added per year: `Y = S x (n + N x rho x K)` (new periods, plus revised rows)
- Rows after five years: `R5 = R0 + 5 x Y`. Change-only storage (DESIGN 6.3 rule 1) means unchanged values add nothing.
- Rows per series after five years (all vintages): `H + 5 x (n + N x rho x K)`
- `silver.series` rows: about `1.1 x S`
- Silver bytes: `(R5 + 1.1 S) x bytes_per_silver_row`
- Full payload bytes (ABS, RBA): `S x H x bytes_per_obs x 1.2`; APRA is observed, 0.33 MB plus 2.62 MB
- Landing bytes over five years: `5 x landed_objects_per_year x payload x (1 + 2.5 n / H)`
- Bronze rows over five years: `S x H x (1 + 2.5 n / H) x N x 5 x bronze_multiple`
- Export bytes over five years: `5 x N x S x H x (1 + 2.5 n / H) x export_bytes_per_row`. This ignores the revised-row term, so exports are slightly understated.

```mermaid
flowchart LR
  S["Series S"] --> R0["Rows today R0"]
  H["History H"] --> R0
  S --> Y["Rows per year Y"]
  N["Releases N, new periods n"] --> Y
  RK["Revision rho and K"] --> Y
  R0 --> R5["Rows at five years R5"]
  Y --> R5
  R5 --> SB["Silver bytes"]
  S --> P["Payload bytes"]
  H --> P
  F["Landed fetches per year"] --> LB["Landing bytes"]
  P --> LB
  P --> BR["Bronze and export bytes"]
```

## Results by dataset

Each cell is low / expected / high. Rows are silver rows. `R5` includes the first vintage.

| Dataset | Series S | Rows today R0 | Rows per year Y | Rows at 5 years R5 | Rows per series at 5 years | Full payload |
|---|---|---|---|---|---|---|
| abs.cpi | 2.0k / 6.0k / 15.0k | 62.0k / 186.0k / 465.0k | 24.5k / 79.2k / 252.0k | 184k / 582k / 1.73M | 92 / 97 / 115 | 1.9 MB / 8.9 MB / 44.6 MB |
| abs.cpi_q | 1.5k / 4.0k / 10.0k | 90.0k / 480.0k / 3.00M | 6.1k / 17.6k / 56.0k | 121k / 568k / 3.28M | 80 / 142 / 328 | 2.7 MB / 23.0 MB / 288 MB |
| rba.f1 | 10 / 20 / 30 | 30.0k / 76.0k / 270k | 2.5k / 5.0k / 7.6k | 42.6k / 101k / 308k | 4.3k / 5.1k / 10.3k | 288 KB / 1.1 MB / 6.5 MB |
| rba.f2 | 8 / 15 / 30 | 24.0k / 57.0k / 270k | 2.0k / 3.8k / 7.6k | 34.1k / 75.9k / 308k | 4.3k / 5.1k / 10.3k | 230 KB / 821 KB / 6.5 MB |
| abs.lf | 3.0k / 12.0k / 40.0k | 900k / 4.80M / 23.44M | 79.2k / 1.01M / 10.85M | 1.30M / 9.84M / 77.68M | 432 / 820 / 1.9k | 27 MB / 230 MB / 2.3 GB |
| abs.jv | 200 / 600 / 1.5k | 8.0k / 36.0k / 150k | 840 / 3.5k / 16.8k | 12.2k / 53.4k / 234k | 61 / 89 / 156 | 240 KB / 1.7 MB / 14.4 MB |
| abs.wpi | 500 / 1.5k / 4.0k | 30.0k / 90.0k / 480k | 2.0k / 6.6k / 22.4k | 40.1k / 123k / 592k | 80 / 82 / 148 | 900 KB / 4.3 MB / 46.1 MB |
| abs.dwelling_values | 100 / 300 / 800 | 3.0k / 9.0k / 32.0k | 440 / 1.7k / 7.0k | 5.2k / 17.4k / 67.2k | 52 / 58 / 84 | 90 KB / 432 KB / 3.1 MB |
| abs.lending_indicators | 500 / 2.0k / 6.0k | 75.0k / 500k / 1.80M | 7.8k / 67.2k / 504k | 114k / 836k / 4.32M | 228 / 418 / 720 | 2.2 MB / 24.0 MB / 173 MB |
| abs.household_income | 200 / 500 / 1.5k | 30.0k / 125k / 390k | 2.7k / 14.0k / 90.0k | 43.6k / 195k / 840k | 218 / 390 / 560 | 900 KB / 6.0 MB / 37.4 MB |
| rba.d1 | 20 / 30 / 50 | 8.0k / 18.0k / 30.0k | 240 / 374 / 690 | 9.2k / 19.9k / 33.5k | 460 / 662 / 669 | 77 KB / 259 KB / 720 KB |
| rba.d2 | 50 / 80 / 120 | 20.0k / 48.0k / 72.0k | 624 / 1.1k / 2.3k | 23.1k / 53.5k / 83.5k | 462 / 669 / 696 | 192 KB / 691 KB / 1.7 MB |
| rba.f5 | 15 / 25 / 40 | 1.5k / 5.0k / 12.0k | 180 / 303 / 499 | 2.4k / 6.5k / 14.5k | 160 / 261 / 362 | 14 KB / 72 KB / 288 KB |
| rba.f6 | 25 / 40 / 80 | 2.5k / 6.0k / 24.0k | 300 / 485 / 998 | 4.0k / 8.4k / 29.0k | 160 / 211 / 362 | 24 KB / 86 KB / 576 KB |
| apra.madis | 3.0k / 8.0k / 20.0k | 276k / 736k / 1.84M | 36.7k / 102k / 312k | 460k / 1.24M / 3.40M | 153 / 156 / 170 | 3.0 MB (observed) |

## Totals

| Scope | Case | Series | Rows today | Rows at 5 years | Silver bytes at 5 years |
|---|---|---|---|---|---|
| v1 (7 datasets) | low | 7.2k | 1.14M | 1.73M | 87 MB |
| v1 | expected | 24.1k | 5.72M | 11.34M | 796 MB |
| v1 | high | 70.6k | 28.07M | 84.13M | 9.3 GB |
| v1.1 additions (8 datasets) | low | 3.9k | 416k | 661k | 33 MB |
| v1.1 additions | expected | 11.0k | 1.45M | 2.38M | 168 MB |
| v1.1 additions | high | 28.6k | 4.20M | 8.79M | 970 MB |
| v1 plus v1.1 | low | 11.1k | 1.56M | 2.39M | 120 MB |
| v1 plus v1.1 | expected | 35.1k | 7.17M | 13.73M | 964 MB |
| v1 plus v1.1 | high | 99.2k | 32.27M | 92.91M | 10.2 GB |

Gold and ledger are small next to silver (assumption A-015: real rates 4 output series, labour market pulse about 54, housing about 24, credit stress about 10; one new row per output series per input vintage that touches it, plus revised months). Expected gold is about 13k rows a year (65k over five years), low about 20k and high about 650k over five years; `gold.product_series_lineage` is about three times the gold rows. `ops.publishes` gains about 820 rows a year (340 v1 dataset releases, 68 v1.1, about 400 product publishes, the daily RBA inputs driving most of them), so about 4,100 rows in five years.

### Storage, five years, all v1 and v1.1 datasets

| Layer | Low | Expected | High | Note |
|---|---|---|---|---|
| Landing payloads | 13.8 GB | 2.5 TB | 134 TB | Policy driven, see finding F-1 |
| Bronze | 0.31 GB | 34 GB | 420 GB | 7.7M / 574M / 4.7G rows, A-009 |
| Silver plus series | 0.12 GB | 0.96 GB | 10.2 GB | Above |
| Gold, lineage, ledger | under 0.05 GB | under 0.1 GB | under 1 GB | A-015 |
| Exports (Parquet and CSV, all vintages, no XLSX) | 5.2 GB | 31 GB | 219 GB | DESIGN 10.3, A-012 |
| Fetch-log manifests | about 1.5k objects a year | about 20k a year | about 130k a year | One per fetch, a few KB each |
| **Total (ex staging, which is deleted after 7 days)** | **about 19 GB** | **about 2.6 TB** | **about 135 TB** | Excluding landing: 5 GB / 66 GB / 650 GB |

The v1-only storage totals are within a few percent of these (v1 holds about 90% of the rows and bytes in every case).

## Iceberg maintenance counts

| Item | v1 | v1 plus v1.1 | Formula |
|---|---|---|---|
| Tables | 19 (7 bronze, 7 silver, `silver.series`, 2 gold, `gold.product_series_lineage`, `ops.publishes`) | 37 (adds 8 bronze, 8 silver, 2 gold) | DESIGN 6.1; other `ops` tables not counted |
| Dataset releases (appends per layer) per year | 340 | 408 | sum of N: 12, 4, 252, 52, 12, 4, 4 for v1 |
| Publishes (ledger rows) per year | about 750 | about 820 | releases plus product publishes (A-015) |
| Snapshots per table over 5 years | rba.f1 1,260; rba.f2 260; monthly datasets 60; quarterly 20; ledger and lineage about 3,700 to 4,100 | same, v1.1 adds 12 monthly and 4 quarterly tables of 60 or 20 | one commit per append |
| Data files before compaction after 5 years | about 12k | about 14k | one file per append per touched year partition (partition `year(vintage_from)`), plus 1 for the first vintage |
| Data files after compaction | about 120 | about 220 | tables times about 6 (one per year partition, 512 MB target never reached except `abs.lf` bronze and exports) |
| Median pre-compaction silver file | rba.f1: about 20 rows, 1.4 KB | same | `S x n/N x 70 B` for a daily append |

Notes on maintenance:

- Small files are a real problem only for the daily RBA tables (about 1,260 silver and 1,260 bronze files each for F1 over five years, about 1.4 KB each), the ledger, the lineage table and `silver.series` (appended on every publish by every dataset). Compaction in `k2e maintain` is needed for these on a schedule, not occasionally. Every other dataset adds fewer than 100 files in five years.
- No row is ever updated or deleted, so no delete files exist and compaction does not need to rewrite delete files.
- The daily RBA input to real rates gives about 320 product vintages a year. Each one is a snapshot of `gold.real_rates`, `gold.product_series_lineage` and `ops.publishes`.

## Design-impacting findings

| ID | Finding | Affects | Follow-up |
|---|---|---|---|
| F-1 | **Landing is the dominant cost and it is a policy choice, not a data property.** ABS responses carry a per-request `meta.id` (documented) and a `meta.prepared` that differed in one live test (C-021), so every ABS fetch has a new sha256 and lands a new object. With the DESIGN 7.4 example fallback poll every 6 hours, `k2e land` (which always fetches in full without Postgres, DESIGN 7.4) lands a full payload 1,460 times a year per dataset. For Labour Force at an expected 230 MB per payload that is about 1.8 TB over five years; the same at hourly capture is about 100 TB. Probing first (`updatedAfter` with `serieskeysonly`, DESIGN 7.1) and fetching only on change brings it to the low case, about 14 GB in total. The ABS full payload is not byte-identical across fetches, so "write-once, key by sha256" does not dedupe it. | DESIGN 6.1 (landing key), 7.3, 7.4 capture job; ADR 0017 (capture runner and cost) | M1.3 and ADR 0017: require a probe before any full ABS fetch in `k2e land --due`; or hash a canonicalised body (prepared stripped) for the landing key and dedupe on it; set `fallback_poll` per source (weekly, not 6-hourly, for monthly and quarterly data); cap payload size per fetch; owner to confirm S3 cost tolerance (storage price per GB-month to be checked, not assumed here). |
| F-2 | **Capture budget per hourly run.** The largest single fetch is Labour Force: 27 MB / 230 MB / 2.3 GB per full payload (low, expected, high), a runner-time and egress cost on every due run, and an S3 PUT of that size. The other ABS dataflows are under 50 MB (expected) and RBA and APRA files are under 3 MB. | DESIGN 7.4 capture job; M1.3 | Scope the Labour Force contract to the series the labour market pulse needs (a few hundred, not 12,000); for a scope of 1,000 series the expected LF landing falls to about 150 GB. Fetch with `lastNObservations` or `updatedAfter` and keep full fetches for a monthly rebase check. Re-check against the real LF payload size once terms are confirmed. |
| F-3 | **Row counts are modest, so the 300 ms target is not threatened by volume.** Largest silver table is `silver.obs_abs_lf` at 9.8M rows expected (77.7M high) and about 0.7 GB (8.5 GB high). Most series hold under 1,000 rows across all vintages (LF 820 expected, 1.9k high). The sort order (`series_key`, `period_start`, `vintage_from`, `vintage_seq`) puts a series in a small contiguous range, so pruning by min and max statistics should read a few files. | DESIGN 10.1 latency SLI; M2.12 | Benchmark parameters below. The risk is the file count and DuckDB's Iceberg scan overhead, not row count; spike S1 should include a many-small-files case (F1: 1,260 files). |
| F-4 | **Daily RBA series exceed the 5,000-row SLI scope.** One F1 or F2 series has about 5,100 rows at five years (expected) and 10,300 (high), because the daily table has about 252 rows per year with about 3,800 to 9,000 rows of history (start date unknown, A-002). A request for one whole daily series is outside the "5,000 rows or fewer" definition of the SLI. | DESIGN 10.1 and 11.2 SLI definition; M2.12; API pagination | Decide whether the SLI covers a page of 5,000 rows or a whole series; the benchmark should include a daily series at 5,100 and 10,300 rows and report them separately. Check the real start date of F1 and F2 daily series. |
| F-5 | **Bronze and exports multiply storage.** Bronze at one full parse per release is 34 GB expected, 35 times silver; exports (a whole-dataset Parquet and CSV for every vintage, DESIGN 10.3) are 31 GB expected and 219 GB high, written 408 times a year. Both exceed silver by more than an order of magnitude. | DESIGN 6.1 and 10.3 | Consider change-only bronze (A-009 low case) or bronze per full payload only when the canonical hash is new (already implied); consider exporting only on request for datasets above a row threshold, or exporting latest-vintage only for Labour Force. Owner and ADR decision, not done here. |
| F-6 | **Revisions are dominated by Labour Force.** At rho 0.5 and K 12, revised rows are about 4.3M of the 9.8M expected LF rows over five years (6 times the new-period rows). If trend and seasonal revisions touch a smaller window than assumed, LF rows fall several fold; if K is 36 as in the high case, LF is 78M rows. | DESIGN 6.3 rule 1; M2.12 | Measure real revision depth from two or more consecutive Labour Force payloads once terms are confirmed. |
| F-7 | **No decimal precision threat found.** Nothing in the pages read suggests a dataset needs more than decimal(38,12), which holds 26 integer digits. Published figures are indices, rates, counts in thousands and dollar amounts in millions (unit_mult applies). This is an expectation from page descriptions, not a measured maximum. | DESIGN 6.3, 6.6 | Measure maximum scale and magnitude per series from real payloads (below). |
| F-8 | **Small-file maintenance is needed for daily RBA tables, the ledger, lineage and `silver.series`.** About 1,260 files of about 1.4 KB for F1 silver in five years; the ledger and lineage tables gain a file for nearly every publish (about 4,100 in five years). | DESIGN 11.5 `k2e maintain`; spike S1 | Set a compaction trigger by file count (for example every 100 appends for these tables) and test it in S1. |
| F-9 | **Past vintages are not in these numbers.** Archive vintages (M0.10) would add rows only for datasets with a usable archive; none is counted. The first capture is one backfill vintage, so history in the table starts at capture start (facts record, items 1 and 3). | PLAN M0.10; DESIGN 7.5 | Add archive rows to this model when M0.10 reports. |

### Benchmark parameters for M2.12 (from this record)

- v1 silver, expected: 11.3M rows across 7 tables; stress case 84M rows (high). Largest table 9.8M rows (expected) and 77.7M (high).
- Series of 5,000 rows or fewer: use shape `H + 5 x (n + N x rho x K)`; LF-like series 800 rows (expected) and 1,900 (high); daily RBA series 5,100 and 10,300 rows reported separately (F-4).
- Files: partition `year(vintage_from)`, about 6 partitions in five years; seed F1 with one small file per business day (1,260) and a compacted variant.
- Gold is under 1M rows and is not the bottleneck.

## To measure after the owner confirms terms

Figures that only real payloads settle (each with the sizing input it fixes):

1. Series count per dataflow after the contract scope is applied (A-001), for every ABS flow, the RBA tables (series per table) and APRA (institutions and items per workbook).
2. History depth H per series, in particular the start of Data API CPI_Q, Labour Force detailed series, and the start dates of RBA F1 and F2 daily series (A-002, F-4).
3. Revision size and depth: rho and K for Labour Force, Job Vacancies, WPI, CPI, lending indicators and national accounts, from at least two consecutive vintages (A-003, F-6).
4. Bytes per observation and the real full-payload size, per format (SDMX-JSON, CSV, RBA CSV) and with and without server compression; whether landing stores compressed or decoded bytes (A-005, F-2).
5. Whether RBA and APRA files are byte-identical when unchanged (A-011), and whether the ABS response has any other varying field besides `meta.prepared` (F-1).
6. Silver and bronze parquet bytes per row on a real or realistically synthetic table (A-007, A-008).
7. Maximum scale and magnitude of values per series (F-7).
8. ABS Data API series limits and server-side time for a full Labour Force request (F-2).
9. v1.1 input list: the exact ABS and RBA datasets (the placeholder list above).
10. The default Iceberg target file size and snapshot retention (C-020), settled when S1 sets them.

## Not checked

- ABS pages for dwelling values, lending indicators and household disposable income (placeholder inputs; not read).
- Series counts, history start dates, revision rates: no documentation states them (see "To measure").
- APRA institution count and resubmission policy (C-018).
- Whether the ABS Data API caps series or bytes per request (not documented in the pages read; the facts record checked only the user guide).
- S3 pricing: not looked up; no cost figure is given. The owner should price the F-1 totals before ADR 0017 is accepted.
- OECD, IMF and BIS: not v1 or v1.1 inputs in DESIGN 9.2 (BIS and OECD have only synthetic fixtures).

## Model script

[size.py](size.py) holds every input and formula above and prints the totals and the per-dataset table. Run `python3 -I size.py`. Change any assumption there to recompute.
