# Research: publisher facts and tooling capability

- Date: 2026-12-04
- Question: Are the external facts and tool assumptions in DESIGN.md v0.1 true today?
- Method: official docs, release notes, live read-only API calls
- Researcher: Sonnet agent
- Confidence note: items marked unconfirmed need a spike

Research done 4 Dec 2026. Read-only. I checked official docs and pages, plus live curl calls to the ABS API, the RBA CSV and the GitHub/PyPI APIs. Some PyIceberg findings come from reading `main`, not the 0.12.0 release.

## A. Publisher facts

1. ABS Data API: **partly**.
   - Base URL `https://data.api.abs.gov.au/rest/` and `/data/{flowRef}/{dataKey}` are confirmed (the host moved on 29 Nov 2024).
   - SDMX 2.1 is not verified. The live JSON response used SDMX-JSON 2.0 (`version=2.0`) and sender "Stable_-_DotStat_v8".
   - Formats confirmed: XML (default), structure-specific XML, JSON, CSV, CSV with labels.
   - `lastNObservations` is documented. `updatedAfter` is documented in the ABS Data API changelog and was accepted live (HTTP 200).
   - Still labelled "ABS Data API (Beta)". The guide says it "may not necessarily be the most up to date" and the service "may be subject to change". The claim "may not contain everything in the website spreadsheets" is **unconfirmed**; I found no such wording.
   - API key: **not needed**. Keys were removed 29 Nov 2024.
   - Timestamp: the SDMX-JSON `meta.prepared` is the **request time** (live test: 2026-12-03T23:19:36Z, one second before the response). It changes on every request, so byte-identical payloads are impossible; hash a normalised payload instead. The HTTP `last-modified` header is date-only (`2025-11-25` for CPI).
   - Vintage history: **no vintage history exposed**. Only structure versions (e.g. 2.0.0) exist; the guide says nothing about data vintages. You must snapshot yourself.
   - Sources: https://www.abs.gov.au/about/data-services/application-programming-interfaces-apis/data-api-user-guide/using-api and https://www.abs.gov.au/about/data-services/application-programming-interfaces-apis/data-api-user-guide

2. ABS CPI: **partly** (the claim is out of date).
   - The new complete monthly CPI took effect 26 Nov 2025 (October 2025 reference month). The base is September 2025 = 100.
   - `CPI` moved from 1.1.0 to 2.0.0 and is now monthly. `CPI_H` is now monthly. `CPI_M_H` was discontinued. `CPI_M` 1.2.0 (the old monthly indicator) was discontinued, but the live dataflow list still shows `CPI_M 1.2.0`. Treat it as a frozen legacy flow.
   - Quarterly CPI was reinstated in April 2026 as `CPI_Q` 1.0.0 (Data API) and `CPI_Q_H` (Indicator API).
   - Live dataflow list today: `CPI` 2.0.0, `CPI_M` 1.2.0, `CPI_Q` 1.0.0, `CPI_WEIGHTS` 1.0.0.
   - The region code "Weighted average of eight capital cities" became "Australia".
   - Monthly data goes back to April 2024.
   - Sources: https://www.abs.gov.au/statistics/application-programming-interfaces-apis/data-api-user-guide/updates and https://www.abs.gov.au/media-centre/media-statements/abs-announces-monthly-cpi-start-november-2025

3. RBA tables: **mostly confirmed**.
   - A live CSV (G1) has metadata rows in this order: Title, Description, Frequency, Type, Units, (two blank rows), Source, Publication date, Series ID, then the data. The header title is in the first line.
   - The publication date is **date only** (e.g. `29-Oct-2026`).
   - The "Changes to Statistical Tables" page exists and is actively updated (latest entry 3 Dec 2026). The frequency page exists at `/statistics/tables/frequency-statistical-releases.html`.
   - Historical vintages: **none**. The RBA only moves old data to the "Historical Data" and "Discontinued Data" pages, and revisions overwrite the current file. You need to capture your own vintages.
   - Sources: https://www.rba.gov.au/statistics/tables/changes-to-tables.html and https://www.rba.gov.au/statistics/tables/csv/g1-data.csv

4. RBA copyright: **partly**.
   - Most material is CC BY 4.0 and the attribution format "Source: Reserve Bank of Australia [year]" or "Source: RBA [year]" is confirmed. Attribution must not imply endorsement.
   - There is a third-party caveat. ABS data on RBA pages stays Commonwealth copyright with ABS conditions.
   - The CC BY 4.0 licence **excludes** the Cash Rate, "Financial Data" (statistical data published by the RBA), the RBA logo, banknote images and other items.
   - Financial Data has its own terms (section 5). Personal and commercial use is permitted if you do not imply RBA endorsement, but the RBA gives no guarantee and users take the risk. So the RBA statistical tables are not plain CC BY.
   - Source: https://www.rba.gov.au/copyright/

5. Licences: **confirmed for ABS and APRA, with caveats**.
   - ABS: "All material presented on this website" is CC BY 4.0, except the Coat of Arms, logo and similar items. Third-party material is excluded. I found no API-specific licence page (**unconfirmed** for the API itself). Source: https://www.abs.gov.au/ccby
   - APRA: all website material is CC BY 4.0, with the same exclusions. It asks for the form "© Australian Prudential Regulation Authority 2024". The MADIS page itself states no licence, so the site-wide terms apply. I found no separate carve-out for MADIS or quarterly ADI statistics (**unconfirmed** beyond the site-wide statement). Source: https://www.apra.gov.au/copyright

6. Committing recorded payloads to a public repo: **ABS and APRA permitted; RBA conditional**.
   - CC BY 4.0 permits copying and redistribution with attribution, so ABS and APRA payloads can be committed. Keep an attribution and licence notice with the fixtures.
   - RBA data falls under the Financial Data terms, which allow reproduction only with attribution and no implied endorsement. Redistribution looks permitted, but it is not plain CC BY. Add disclaimers, or write to the RBA through the contact address given on its site to be safe.
   - RBA pages that carry ABS data are subject to ABS conditions.
   - This is a reading of the terms, not legal advice.
   - Sources: https://www.rba.gov.au/copyright/, https://www.abs.gov.au/ccby, https://www.apra.gov.au/copyright

## B. Tooling

7. PyIceberg: **partly**.
   - Latest release is 0.12.0 (1 Sep 2026; Python >=3.10). Source: https://pypi.org/project/pyiceberg/
   - Confirmed: `create_table` takes `partition_spec` and `sort_order`; `update_sort_order` and `update_spec` exist; `delete(filter)`; `overwrite(df, overwrite_filter)`; `dynamic_partition_overwrite`; `upsert(df, join_cols)` (since 0.9.0).
   - Branches: `create_branch`, `append`/`overwrite`/`delete`/`upsert` all accept `branch=` (checked in source on `main`), and `fast_forward_branch` exists. A write-audit-publish (WAP) flow is possible from PyIceberg alone.
   - **Cherry-pick is not supported.** I found no occurrence in the source.
   - **Equality deletes are not supported on read.** The source raises `NotImplementedError("PyIceberg does not yet support equality deletes")`. This matters if another engine writes to the same tables.
   - Streaming writes (RecordBatchReader) are only for unpartitioned tables.
   - Concurrency: optimistic retry with exponential backoff. Properties: `commit.retry.num-retries` 4, `min-wait-ms` 100, `max-wait-ms` 60000, `total-timeout-ms` 1800000. A real data conflict raises `ValidationException`.
   - Sources: https://py.iceberg.apache.org/api/, https://py.iceberg.apache.org/configuration/, https://github.com/apache/iceberg-python/releases

8. DuckDB iceberg extension (DuckDB 2.0.1 on PyPI): **partly**.
   - `ATTACH ... (TYPE iceberg, ...)` to a REST catalog is supported. Writes are supported: INSERT, UPDATE, DELETE, MERGE INTO, ALTER TABLE.
   - Time travel uses `AT (VERSION|TIMESTAMP => ...)`, i.e. snapshot or version only.
   - **Named branch or tag reads: unconfirmed.** The overview docs do not mention them.
   - Deletes written are positional only (Parquet in v2, deletion vectors in v3), merge-on-read only (no copy-on-write).
   - Positional deletes are read. **Equality delete reads are unconfirmed**; the docs never mention them.
   - The README labels the extension experimental. I found no documentation on multi-threaded or concurrent use (**unconfirmed**). Safest design is one connection or cursor per thread, and keep the Iceberg scan out of the hot request path.
   - Sources: https://duckdb.org/docs/2.0/core_extensions/iceberg/overview.html, https://duckdb.org/docs/2.0/core_extensions/iceberg/writing_to_iceberg.html, https://duckdb.org/2026/05/29/new-iceberg-features

9. dbt-duckdb: **partly**.
   - The latest legacy adapter is dbt-duckdb 1.11.1 (26 Oct 2026). Its PyPI roadmap still lists Iceberg as a future goal.
   - dbt's docs now show Iceberg REST catalogs (Lakekeeper is named) and `table`/`incremental` materialisation to Iceberg through `catalogs.yml`. That page says it needs **dbt v2 with `use_catalogs_v2`** and "isn't available in the legacy Python dbt-duckdb adapter for dbt v1".
   - Sources: https://docs.getdbt.com/docs/build/iceberg/adapters/duckdb-iceberg-support.md and https://pypi.org/project/dbt-duckdb/

10. Lakekeeper: **partly**.
    - Apache-2.0. Latest release line v0.15.x (v0.15.1 on 15 Nov 2026), so it is still pre-1.0. The repo is very active (last push 3 Dec 2026). The docs say "production-ready" and the project is run by Vakamo, which sells a paid Plus tier.
    - Single Rust binary, no JVM. No memory figures published; footprint is unconfirmed.
    - The README lists Postgres 15+ as the catalog backend. I found no non-Postgres mode.
    - Branch and tag operations through its REST API: **unconfirmed**; the docs do not mention them. Branch commits go through the standard Iceberg REST table-update call (`set-snapshot-ref`), so verify with a spike.
    - Sources: https://github.com/lakekeeper/lakekeeper and https://docs.lakekeeper.io/

11. Airflow: **confirmed**.
    - Latest 3.4.0 (6 Nov 2026), Python >=3.11 (3.11 to 3.14, excluding 3.15). `airflow standalone` exists (scheduler, Dag processor, triggerer and API server on SQLite, local use only).
    - Docs recommend at least 4 GB of memory. I found no lower official figure.
    - openlineage provider 2.21.1 (23 Nov 2026), requires Airflow >=2.11.0, so it works on 3.x.
    - I did not directly verify asset-based scheduling or deferrable triggers in the 3.4 docs. I treated them as known-supported (3.x had both), but that is **unverified**.
    - Sources: https://airflow.apache.org/docs/apache-airflow/stable/start.html, https://airflow.apache.org/docs/apache-airflow/stable/installation/prerequisites.html, https://airflow.apache.org/docs/apache-airflow-providers-openlineage/stable/index.html

12. pandera 0.36.0 (10 Nov 2026): **confirmed**. It validates PyArrow tables natively (`pandera[pyarrow]`, via the narwhals backend). Parameterised types including decimal are supported. Limitations: `coerce=True` is not applied (dtype mismatches become `WRONG_DATATYPE` errors) and data synthesis is unsupported. I did not test precision and scale enforcement; that is **unverified**, so test it. Sources: https://pandera.readthedocs.io/en/stable/pyarrow.html and https://pandera.readthedocs.io/en/stable/supported_libraries.html

13. Marquez: **partly**. The last release is 0.50.0 on 24 Oct 2024, over two years ago. The repo itself is not archived and was last pushed 23 Nov 2026, so it is alive but releases have stalled. Sources: https://github.com/MarquezProject/marquez/releases and https://api.github.com/repos/MarquezProject/marquez

14. Iceberg v3: **partly**.
    - DuckDB supports v3 for read and write (VARIANT, TIMESTAMP_NS, deletion vectors, row lineage; no GEOGRAPHY).
    - PyIceberg has v3 read support (0.9.0), deletion vector reading (0.10.0), row lineage fields (0.11.0) and nanosecond timestamps. Its default is `DEFAULT_FORMAT_VERSION = 2`. I could not confirm v3 write maturity.
    - v2 is still the safe default for mixed PyIceberg and DuckDB use.
    - Sources: https://py.iceberg.apache.org/api/ and https://duckdb.org/docs/2.0/core_extensions/iceberg/writing_to_iceberg.html

15. MCP Python SDK: **confirmed**. The package is `mcp` on PyPI, now v2.x (2.3.0, 2 Oct 2026), classified "Production/Stable". Maintainer lines show Anthropic and Model Context Protocol (LF Projects). Pin to v2 and read the migration guide if the design assumed v1. Source: https://pypi.org/project/mcp/

## Design-impacting surprises

- **ABS API:** `prepared` changes on every request, so raw-byte hashing cannot give a no-op re-ingest. Hash a normalised payload with `meta.prepared` stripped. The API has no vintage history, and the RBA has none either. Vintages exist only from your own snapshots, so tri-temporal "as-of" history starts the day you start capturing.
- **CPI IDs:** `CPI` is now monthly at version 2.0.0, `CPI_Q` is new (April 2026), and `CPI_M` 1.2.0 is a frozen legacy flow. The claim "CPI_M discontinued" is true but incomplete. Pin dataflow versions and handle the codelist change ("Australia" replaced "Weighted average of eight capital cities") and the rebase to September 2025 = 100.
- **RBA licensing:** The RBA's Financial Data is excluded from CC BY and has its own terms. The licence gate for RBA datasets (CLAUDE.md rule 11) should record that, and fixtures with RBA data should carry the disclaimer. Check before setting `serving.public: true`. Attribution to ABS applies for ABS-sourced RBA tables.
- **PyIceberg limits:** There is no cherry-pick and no equality-delete read. A write-audit-publish flow can only use the branch-write, then fast-forward `main` path, which requires `main` to be an ancestor of the branch. If DuckDB or another engine writes equality deletes, PyIceberg reads will fail.
- **DuckDB limits:** Named branch and tag reads and equality-delete reads are unconfirmed. Only snapshot or version time travel is documented. So reading the audit branch from DuckDB needs a spike, or read audited data by snapshot ID. The extension is experimental and its concurrency story is undocumented, which weakens the "multi-threaded web server reading Iceberg directly" assumption.
- **dbt:** The legacy dbt-duckdb (v1.x) does not do the Iceberg REST catalog materialisation. That needs dbt v2 (`use_catalogs_v2`). That may need an ADR for a new significant dependency.
- **Lakekeeper:** It is pre-1.0 (0.15.x) and needs Postgres 15+. That means an extra service in the compose stack, which CLAUDE.md says to ask before adding.
- **Marquez:** No release since Oct 2024. Check that it still works with current OpenLineage clients before committing to it. Airflow's openlineage provider (2.21.1) is current.
- **Iceberg v3:** Stay on v2 unless you need v3 features. PyIceberg defaults to v2, and v3 write maturity there is unconfirmed.
- **MCP SDK:** The package is `mcp`, now v2 (2.3.0). Any v1 API assumptions need checking.
- **Not verified:** the Airflow asset-scheduling and deferrable-trigger claims, pandera's decimal precision enforcement, the ABS licence for the API itself, and the DuckDB concurrency and branch-read behaviour. Check these with small spikes.
