# Audit: design docs, data model correctness

| | |
|---|---|
| Date | 2026-12-04 |
| Scope | DESIGN.md v0.1 sections 5 to 9, ADRs 0005 to 0008 |
| Reviewer | Opus agent, independent, read-only |
| Status | Findings resolved in 003-resolutions.md |

Hostile data-correctness review of DESIGN.md sections 5 to 9 and ADRs 0005 to 0008. Findings are ranked most severe first.

## Findings

### D1 (blocker)

- Location: DESIGN 6.1 (silver "Append with interval closing"), 6.3 (`vintage_to`, `system_to`), 6.4 "As served at system time S", 6.5 #2.
- Problem: closing a vintage interval writes `vintage_to` into an existing row with no system-time change. The system axis therefore cannot rebuild what was current at time S. 6.4 applies a vintage predicate to `vintage_to` values that were written after S.
- Failure scenario: V1 (Jan) writes Mar CPI = 3.0 with `vintage_to` NULL. V2 (Feb) revises it to 3.1 and sets the V1 row's `vintage_to` = Feb in place. "Latest as served at mid-Jan" keeps the V1 row on system time, but `vintage_to IS NULL` is now false, so the result is empty. In that same slice, invariant 2 fails: [Jan, Feb) has no successor.
- Proposed fix: make silver strictly append-only and derive both interval ends:
  - `vintage_to = LEAD(vintage_from)` over (series_key, period_start) within the system slice.
  - `system_to = LEAD(system_from)` over (series_key, period_start, vintage_from).
  - Corrections append superseding rows or retract rows.
  - Stored copies, if kept, are a rebuildable cache, not truth.
  - This also removes the Iceberg row-level updates and most of D5.

### D2 (blocker)

- Location: 5.2 `incremental: updated_after`; 6.3 storage rule; 7.1 "may be withdrawn"; 8.1 `series_discontinued`.
- Problem: nothing says whether a payload is a complete or partial statement, and there is no way to represent a withdrawn observation. "Unchanged values extend implicitly" only holds for complete payloads.
- Failure scenario: an `updatedAfter` payload holds 40 changed observations. Treating absence as deletion closes every other open row; ignoring absence makes publisher deletions invisible. An RBA withdrawal of 2024-06 rows stays "latest" forever. RBA tables that carry only recent years, and `lastNObservations` payloads, behave arbitrarily.
- Proposed fix:
  - Add `ingest.completeness: full | partial` plus a declared scope (key filter and period window), recorded in the contract and the landing manifest.
  - Inside a full payload's scope, each open key that is missing gets an appended `withdrawn` row (value null). Partial payloads never imply withdrawal. SDMX `action=Delete` maps to `withdrawn`.
  - Latest and as-of results drop `withdrawn` rows; revision history keeps them.
  - Run a periodic full fetch for incremental datasets.

### D3 (blocker)

- Location: 6.5 #1; 7.2 "payload hash already seen"; 7.3 "payload hashing makes polling safe".
- Problem: matching raw bytes is neither necessary nor sufficient to show the data is the same.
  - SDMX-ML and SDMX-JSON responses carry a per-response `Prepared` timestamp and message ID.
  - Regenerated XLSX zips carry file modified times.
  - RBA CSVs carry a publication-date header row.
  - "Already seen" checks membership in every hash ever seen, not equality with the current state.
- Failure scenario: every 6-hourly ABS poll produces new bytes, so the release sensor fires on pre-release data and records a spurious vintage. Separately, RBA publishes A, corrects to B, then reverts to A's exact bytes; A is "already seen", so the platform stays on B.
- Proposed fix:
  - Keep sha256 only as the landing storage key.
  - Detect "new vintage" with a canonical content hash: the parsed, sorted, normalised table for the payload's scope, excluding volatile header fields.
  - Compare it with the latest published state of that scope.
  - Restate invariant 1 on canonical content.

### D4 (blocker)

- Location: 6.3 `value decimal(18,6)` and "Values stored in base units"; 5.2 `value: {precision: 18, scale: 6}`.
- Problem: decimal(18,6) allows 12 integer digits, so the maximum is about 1e12. Base units overflow on the v1 products' own inputs. A per-dataset precision contradicts the single shared `silver.observations.value` column.
- Failure scenario: APRA MADIS housing loans (about A$2.2 trillion, published in $ millions) and RBA household credit (over A$2 trillion) need about 2.2e12 base units, so they overflow or are rounded silently. Japan's GDP in yen (about 6e14) overflows. Series with 8 decimals lose digits, and revisions in the 7th decimal become invisible to `row_hash`.
- Proposed fix: store the value as published in decimal(38,12), with `unit_mult` and the publisher's displayed decimals as attributes. Apply the multiplier at serving time. Drop `value.precision/scale` from the Dataset contract, or make it a validation bound only.

### D5 (blocker)

- Location: 8.2; 6.1 (one shared silver table); 7.2 "fast-forward main"; 7.3 (sensor plus fallback poll); 7.4; 9.3.
- Problem: there is no writer concurrency model. A fast-forward fails once any other dataset has published since the audit branch was cut. A "set ref" implementation silently drops the other commit. Interval closing is read-modify-write.
- Failure scenario:
  - CPI and RBA F2 both release at 11:30 and branch from snapshot S0. F2 publishes S1.
  - CPI's fast-forward then either fails forever, or resets main and erases F2's vintage after F2's `VintagePublished` event has already fired.
  - Separately, the sensor and the fallback poll for one dataset each close V1 and append V2, leaving two open intervals.
- Proposed fix:
  - One writer per dataset and per product, enforced by a lease. Apply vintages strictly in vintage order.
  - Publish is an optimistic commit that requires main to equal the branch base; otherwise rebase, re-diff and retry. Never reset refs.
  - Emit events only after the commit succeeds.
  - With D1, cross-dataset commits are pure appends and do not conflict.

### D6 (blocker)

- Location: 6.5 #8 "never rewrites vintage time"; 6.3 storage rule; 7.4 archive backfill; 17 open question 1; 8.1.
- Problem: under change-only storage, correcting one vintage reshapes the chain after it. "Close old rows on system time" is not enough, and invariant 8 forbids corrections some fixes need.
- Failure scenario:
  - (a) A parser bug made V2 show 3.1 when the true value equals V1's 3.0. The fix either leaves a redundant V2 row or must reopen V1.
  - (b) Archived 2023 to 2025 CPI is found after live onboarding. It must be inserted before the onboarding vintage, and the onboarding row must vanish.
  - (c) A `release_info` bug wrote the wrong release date, so `vintage_from` itself must change.
  - (d) V5 is blocked, V6 publishes, then V5 is fixed: an out-of-order insert.
- Proposed fix:
  - Single correction path: for each affected key, recompute the full chain from landing, diff it against the current slice, and append supersede or retract rows at a new system time.
  - Restate invariant 8: "all corrections, including to vintage time, are system-time supersessions; prior slices are unchanged".
  - Default blocked-vintage policy: halt later vintages of that dataset until the blocked one is resolved.
  - Corrections cascade to products (D15).

### D7 (blocker)

- Location: 6.5 #5; 8.3 nightly rebuild check; 1.3; 3.3 #4.
- Problem: "identical results (row hashes match)" is undefined once system time exists. A rebuild runs later, with current code and contracts. It cannot reproduce `system_from`, superseded slices from old parsers, or results under old codelist mappings. And `row_hash` excludes interval columns.
- Failure scenario: after the first parser fix, production holds closed buggy rows plus corrected rows, while a rebuild holds only corrected rows, so the check fails forever. Or a hash-multiset compare passes while a `release_info` regression shifts every `vintage_from` by a day.
- Proposed fix:
  - Define equivalence as a full row diff of the current system slice, projected to (series_key, period_start, vintage_from, vintage_seq, derived vintage_to, value, conformed attributes, row kind), for silver and gold.
  - State that system timestamps and superseded slices are not reproducible by rebuild.
  - Take replay order and inputs from the fetch log (D10).

### D8 (major)

- Location: 6.2 vintage ID; 6.3 `vintage_from` "Publisher release time"; 7.1 `release_info`; 13 `--as-of 2024-03-01`; 10.1 `as_of`.
- Problem: RBA and APRA publish dates, not instants; unannounced revisions have no time at all; and `as_of` accepts dates. There is no conversion rule.
- Failure scenario: an RBA "Publication date 06-Feb-2024" parsed as 00:00Z is 11:00 AEDT, before the 14:30 decision, so as-of 01:00Z shows the new cash rate early (look-ahead). Parsed as local midnight, it is a full day early. `--as-of 2024-03-01` as 00:00Z excludes ABS data released at 11:30 that day.
- Proposed fix:
  - `vintage_from` is the earliest instant known public, never earlier. Use, in order: the exact publisher timestamp; else the calendar scheduled time if first observed after it; else the first-observed `received_at`.
  - Add `vintage_from_precision` (exact | calendar | observed).
  - A date-only `as_of` means end of day in Australia/Sydney. Echo the resolved instant in provenance.

### D9 (major)

- Location: 6.2; 7.1 `fetch -> Iterator[RawPayload]`; 7.2 per-payload pipeline.
- Problem: the mapping from payload to vintage is undefined. One release can span several payloads (key chunks, sheets, ABS API staggering). Two vintages can share a `release_ts` (same-day correction, date-only precision).
- Failure scenario: three chunks each publish separately, so consumers see a third of a release, breaching 8.2. With D2, chunk 2 diffed as complete closes chunk 1's series. A same-day RBA correction collides on `rba.f1_1@2024-02-06T00:00:00Z`. Two product inputs released at the same instant collide on the product vintage.
- Proposed fix: one vintage per fetch run, published in one WAP commit. Use `vintage_id = {dataset_id}@{release_ts}#{seq}` with a per-dataset monotonic seq, and order every predicate by (vintage_from, vintage_seq). A payload that arrives after publish for the same release is either a new seq or a D6 correction, chosen by declared rule.

### D10 (major)

- Location: 6.1 landing "plus manifest"; 7.1 `release_info` "pure"; 5.2 `flow_ref ... resolved and pinned at ingest`; 7.3 (calendars are revisable datasets).
- Problem: `parse` and `release_info` depend on inputs that are not in the payload: DSD version, calendar entry, `received_at`, and request params. A refetch of identical bytes leaves no record.
- Failure scenario: a rebuild uses today's calendar after ABS moved a date, so `vintage_id` values differ from production. A DSD reorder makes old payloads parse with the wrong codes. The D3 A-B-A revert cannot be replayed.
- Proposed fix: landing gets an append-only fetch log next to the blobs: fetch_id, dataset_id, request params, received_at, headers, payload_id, resolved calendar entry, DSD id and version, and structure payload_id. Structure messages are landed like data. `parse` and `release_info` take (payload, fetch record, contract version) only.

### D11 (major)

- Location: 7.4; 6.4 "First release"; 10.1 `vintage=first`; 10.2 `compare_vintages`; section 2 use case 5.
- Problem: `vintage_from` for `vintage_origin=backfill` rows is undefined, and "first release" does not exclude backfill rows.
- Failure scenario: Labour Force is onboarded in Dec 2026 with no archive. "First release for March 2023" returns the 2026 revised value with a confident citation. Setting backfill `vintage_from` to approximate historical release dates would put look-ahead into every pre-onboarding as-of query.
- Proposed fix: backfill `vintage_from` = onboarding `received_at`. Expose `history_starts_at` per series. First-release and compare answers return explicit "unknown" when the earliest vintage is backfill. An `as_of` before `history_starts_at` returns a problem response.

### D12 (major)

- Location: 6.3 `system_from`; 8.2; 6.4 "As served".
- Problem: `system_from` is not defined as publish time, but rows are written to the audit branch before checks run.
- Failure scenario: rows are written at 11:31, blocked, then published unchanged at 15:00. "As served at 12:00" returns them, although consumers saw the old values until 15:00.
- Proposed fix: system time is the publish commit time. Rows carry `publish_id`, and `silver.publishes(publish_id, published_at, snapshot_id)` is the ledger that `system_from` is joined from. Same for gold.

### D13 (major)

- Location: 11.4 runbook "Iceberg snapshot rollback"; 6.5 #8.
- Problem: a snapshot rollback erases rows that were served, which destroys the system-time audit trail and contradicts correction by supersession.
- Failure scenario: a bad CPI vintage is live from 11:40 to 12:10. "As served at 11:50" denies the bad values were ever served. Products computed from the bad vintage either survive in gold or vanish as well.
- Proposed fix: correct forward with supersede or retract rows through WAP, cascading to products. Reserve snapshot rollback for never-published branches.

### D14 (major)

- Location: 6.5 #4; 5.3 `vintage_policy`; 9.3 steps 2 and 4; 8.1 gold `no_lookahead`.
- Problem: invariant 4 only forbids future inputs; a product built from stale inputs passes. "T" is ambiguous: publisher release time or platform publish time.
- Failure scenario: a product run at F2's release T2 reads CPI from a cache that predates the CPI release at T1 < T2. `no_lookahead` passes and the values are wrong. If T is the platform publish time, as-of between release and publish shows silver and gold disagreeing.
- Proposed fix: state the invariant as an equality: product(T) = f(as_of(inputs, T)). Product `vintage_from` = the triggering input's `vintage_from`. Property-test against full recompute at every T.

### D15 (major)

- Location: 9.3; 7.3 "run when any input dataset publishes a new vintage"; 9.1; 11.3; 6.5 #7.
- Problem: products recompute only on new input vintages. System-time corrections to inputs never reach gold, and series-level lineage cannot show which input rows a value used.
- Failure scenario: a parser fix corrects 2024 F2 yields. `gold.real_rates` keeps the old real yields, the API serves inconsistent data, and the rebuild check fails with no remedy.
- Proposed fix: every silver publish (vintage or correction) emits the affected (keys, period range, vintage range), and products recompute on both kinds. Record the exact input (series_key, vintage_id, publish_id) set per product vintage.

### D16 (major)

- Location: 9.3 step 3.
- Problem: hand-declared dependency windows can leave product rows silently stale, and the stated example is wrong. A March 2024 revision affects YoY for March 2024 and March 2025, not "March onward".
- Failure scenario: an under-declared window never recomputes March 2025 YoY, and nothing detects it.
- Proposed fix: delete windows. Recompute all periods of affected outputs (a few thousand rows) and let change-only storage keep only the diffs. Reintroduce windows only with a property test that windowed recompute equals full recompute.

### D17 (major)

- Location: 5.3 `cpi: {method: as_published}` with `target_frequency: M`; 6.6; 9.2 "since 2000"; 7.1 CPI change.
- Problem: `as_published` is not a conversion. CPI was quarterly before the monthly collection, and the contract does not say which FREQ key it means or how to splice the two.
- Failure scenario: for 2000 to 2025, either all three months get the quarter's value (an undeclared step interpolation, forbidden by 6.6), or two thirds of the months are null, or history is dropped. Use case 2 cannot be answered.
- Proposed fix: the compiler rejects `as_published` unless input frequency equals target frequency. Allow per-input period ranges with an explicit splice (Q key until 2025-09, M key from 2025-10) and an explicitly declared `step` method. Record splice points as series breaks.

### D18 (major)

- Location: 5.3 alignment and outputs; 9.2.
- Problem: there is no rule for incomplete current periods, and none for inputs whose values for a period are released at different times.
- Failure scenario: a mid-December vintage publishes `bond_10y` mean over 9 days as December's value and revises it daily. November real cash rate is null until late-December CPI arrives, or silently uses October CPI, depending on who implements it.
- Proposed fix: add `alignment.partial_periods: exclude | provisional` (default exclude) and `alignment.join: complete_only | carry_forward{max_lag}` per output (default complete_only).

### D19 (major)

- Location: 6.3 `period_start` and `period_end`; 7.1 `rba_table`; 6.6.
- Problem: there is no canonical period representation. RBA dates observations at period end (31-Jan-2024); ABS uses 2024-01 and 2024-Q1; fiscal-year data is labelled by year but runs July to June.
- Failure scenario: RBA January has `period_start` 2024-01-31 and ABS January has 2024-01-01. The product join matches nothing, or is shifted a month by ad-hoc arithmetic. FY 2023-24 parsed as calendar 2024 misaligns housing affordability by six months.
- Proposed fix: conform to (freq, first day of period, last day of period) using contract `period_anchor: start | end` and `fiscal_year_start`. Keep the source label in `period_source`. Add a bronze check that `period_start` is canonical for its frequency.

### D20 (major)

- Location: 6.3 `row_hash`; 6.6 `unit_mult`; 5.2 `BASE_PERIOD`; 5.5 "new optional attribute" is minor; 7.1 CPI base change.
- Problem: change detection hashes presentation attributes, and a rebase is treated as an ordinary revision with no completeness requirement.
- Failure scenario:
  - (a) APRA moves from $m to $bn (UNIT_MULT 6 to 9). The base-unit value is the same, but every row looks revised and all products recompute.
  - (b) Adding an optional attribute rewrites the whole dataset as a new vintage.
  - (c) A rebase payload covering only recent periods leaves older periods on the old base, so latest mixes two bases.
- Proposed fix:
  - `row_hash` covers only a versioned field list: base-unit value, conformed `obs_status`, and conformed unit including base period.
  - Attribute additions are a system-time reconform, not a vintage.
  - Classify a base-period change as `rebase`: it must cover all open periods or it blocks, it is excluded from `revision_magnitude`, and it is shown distinctly in the revision viewer.

### D21 (major)

- Location: 5.2 `not_null: [..., value]` vs 6.3 "value nullable, Null with status for suppressed values".
- Problem: the two statements contradict each other directly.
- Failure scenario: any suppressed ("np") cell or `withdrawn` row blocks the whole CPI vintage, breaching the freshness SLO.
- Proposed fix: replace with `value_or_status`: value is non-null unless `obs_status` is in the conformed suppressed or withdrawn set.

### D22 (major)

- Location: 5.2 `unique: [series_key, period_start, vintage_id]`; 8.1.
- Problem: the key ignores system time and does not detect two open intervals.
- Failure scenario: every legitimate parser-fix correction fails as a duplicate. Two concurrent writers (D5) produce two open rows with different `vintage_id` values, and the check passes.
- Proposed fix: unique on (series_key, period_start, vintage_from, vintage_seq, publish_id), plus "at most one current row per (series_key, period_start, T, S)". Keep payload-level uniqueness on (series_key, period_start).

### D23 (major)

- Location: 10.1 "immutable vintage responses"; 10.3 and 6.1 exports "Immutable per vintage".
- Problem: a vintage's content changes under the D6, D13 and D15 corrections.
- Failure scenario: a CDN caches `vintage={id}` for a year, so clients keep wrong values after a correction, and the export disagrees with the API.
- Proposed fix: ETag and export paths are keyed by (vintage_id, publish_id), with exports at `{vintage_id}/{publish_id}/`. Responses without an explicit `as_of_system` get a short TTL.

### D24 (major)

- Location: 6.5 #5; 8.3 "within tolerance"; 4 (DuckDB); 7.1 `apra_xlsx`.
- Problem: numeric determinism is unspecified. JSON numbers may be parsed via float, XLSX cells are doubles, and DuckDB `avg(DECIMAL)` returns DOUBLE with nondeterministic parallel summation order. "Within tolerance" and "hashes match" are two different standards.
- Failure scenario: a monthly mean of daily yields rounds differently at a half-way boundary between production and rebuild. That gives a 1e-6 difference, a hash mismatch, an intermittent rebuild failure, and a spurious product revision.
- Proposed fix: parse text straight to Decimal; convert XLSX doubles through their shortest round-trip repr. Do decimal arithmetic with explicit half-even rounding to the output scale before storing and hashing. Use sum/count in decimal instead of `avg`. Hash canonical decimal strings.

### D25 (major)

- Location: 6.2 series key; 5.5.
- Problem: codes are joined with "." with no escaping, it is not stated whether keys use source or conformed codes, and 5.5 does not classify added or reordered key dimensions.
- Failure scenario: an APRA label "Bendigo and Adelaide Bank Ltd." or a code containing "." makes keys ambiguous. A cosmetic-looking dimension reorder in a contract orphans all history. A DSD that adds a dimension changes every key and is classified as nothing. Keying APRA entities by name breaks on renames and mergers.
- Proposed fix: build keys from source codes, each percent-encoded, joined by "."; any change to key dimensions, their order or their codes is major and needs an old-to-new key mapping. Key APRA entities by ABN or APRA id.

### D26 (major)

- Location: 7.2 `fetch(since=last_success)`; 5.2 `updated_after`.
- Problem: the watermark is the platform's own success time, there is no overlap window, and there is no reconciliation.
- Failure scenario: ABS stamps an update at 11:29:58 that only becomes visible at 11:31. A run at 11:30:30 advances the watermark past it, so the update is never fetched.
- Proposed fix: use the publisher-side max update timestamp (or request start minus a declared overlap, for example 24h), advanced only on publish. The D3 canonical dedupe makes the overlap safe. Add a weekly full fetch diffed as a full payload.

### D27 (minor)

- Location: 6.1 bronze "Append-only per payload"; 6.5 #1.
- Problem: re-parsing after a fix appends a second parse of the same payload, and nothing marks which one is current.
- Failure scenario: conform reads both parses and duplicates rows or picks the buggy one.
- Proposed fix: add `parser_version` and `contract_version` to bronze; overwrite or select by payload_id. Invariant 1 should say "same parser and contract version".

### D28 (minor)

- Location: 5.3 inputs and formulas; 6.2 aliases.
- Problem: `cash_rate_target` and `headline_yoy` are neither keys nor declared aliases (abs.cpi declares none), the formula syntax is inconsistent (`cash_rate` vs `cpi.headline_yoy`), and aliases have no validity period.
- Failure scenario: an alias repointed to the monthly CPI key returns nothing for as-of 2024.
- Proposed fix: the compiler fails on unresolved refs. Use `{as}.{series}` everywhere. Version aliases with valid ranges, or use D17 splices.

### D29 (minor)

- Location: 5.3 `units: percent`; 6.6.
- Problem: one unit is declared for all outputs and input units are never checked.
- Failure scenario: CPI mapped as a ratio (0.035) gives a real rate of 4.315 instead of 0.85. It looks plausible and no check fails.
- Proposed fix: each input declares its expected conformed UNIT and each output declares its unit; the compiler enforces both.

### D30 (minor)

- Location: 6.4 "First release", "Revision history", "Latest".
- Problem: first release and revision history have no system filter, nothing excludes `withdrawn` or retract rows, and ties are undefined.
- Failure scenario: after a parser fix, history shows the buggy and corrected V2 as two revisions.
- Proposed fix: every predicate applies the system slice first, then vintage logic, then the row-kind filter; order by (vintage_from, vintage_seq).

### D31 (minor)

- Location: 6.5 #2 and #3.
- Problem: #3 cannot fail as written, and #2 allows two open rows. Neither checks completeness.
- Failure scenario: an implementation that returns no rows, or an older vintage, passes both.
- Proposed fix: replace them with (i) at most one current row per (series_key, period_start, T, S), and (ii) `as_of(T, S)` equals a naive full-snapshot replay oracle.

### D32 (minor)

- Location: 5.2 `row_count_change`, `series_discontinued`, `revision_magnitude {max_abs_pct: 5}`.
- Problem: with change-only storage and incremental payloads, these checks are ill-defined, and percentage revision size breaks near zero.
- Failure scenario: a rebase writes 30,000 rows against a usual ~1 per series, so the check fires. Incremental payloads make `series_discontinued` fire. A YoY revision from 0.1 to 0.2 counts as "100%".
- Proposed fix: count current rows in the reconstructed vintage scope. Allow `discontinued` only from full payloads. Measure magnitude in absolute unit terms (percentage points for percent units).

### D33 (minor)

- Location: 5.3 `inputs_fresh` blocking; 9.3 backfill.
- Problem: the freshness reference clock is unstated, and blocked product vintages leave gaps.
- Failure scenario: a backfill checks freshness against now, so every historical vintage is blocked.
- Proposed fix: evaluate freshness at T against each input's cadence. In backfill, flag stale rather than leave a gap.

### D34 (minor)

- Location: 6.3 `timestamp` columns.
- Problem: Iceberg `timestamp` has no time zone; DuckDB casts against TIMESTAMPTZ using the session time zone.
- Failure scenario: a Sydney-time session shifts as-of comparisons by 10 to 11 hours.
- Proposed fix: make all instants `timestamptz` (microseconds, UTC).

### D35 (minor)

- Location: 5.2 vs 15 and CLAUDE.md rule 11; 5.1.
- Problem: the example contracts are inconsistent with the prose.
  - The licence sits on the Dataset, but the rule says the Source; there is no precedence rule.
  - `MEASURE` uses `codelist: source` although `MEASURE_TYPE` is listed as a conformed codelist.
  - The description says "monthly", but the use cases need quarterly history.
  - `freq` is both a key dimension and a column, with no consistency check.
  - No aliases exist for the product to reference.
- Failure scenario: a Dataset licence could bypass the Source `third_party_content` gate.
- Proposed fix: licence and third-party flags live on Source, and a Dataset may only narrow them. Map MEASURE to the conformed codelist. Check that `freq` equals the FREQ code.

## Questions only the owner can answer

1. When a user gives a date-only `as_of`, which instant does it mean (end of day Sydney?). And when a publisher gives only a date, do we stamp the vintage at the scheduled time or at the time we first saw it (conservative)?
2. Is "exactly what we served at time S" a hard audit requirement? If yes, it rules out snapshot rollback and forces publish-time system stamps and publish-keyed caches.
3. When a vintage is blocked, does the dataset halt until it is fixed, or do later vintages publish and get repaired out of order?
4. When a release contains a new source code (for example a new region), do we block the whole release or quarantine only the affected series?
5. For products: do current partial periods get excluded or published as provisional? When inputs lag, is the value null or carried forward, and with what maximum lag?
6. For products running across the CPI quarterly-to-monthly change, which series counts as "headline CPI YoY" in each period, and is a splice acceptable?
7. Should a base-period change appear as a revision in the revision viewer and analytics, or as a unit change?
8. For history before onboarding with no archive, should first-release and as-of answers return explicit "unknown", or onboarding values with a warning?
9. Must publisher deletions be visible as events in revision history?
10. Will APRA entity-level series be served publicly, or only aggregates? This decides the keys and the licence exposure.
