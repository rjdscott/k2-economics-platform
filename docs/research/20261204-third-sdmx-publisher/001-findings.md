# Research: Which third SDMX publisher (ECB or Eurostat) joins OECD and BIS in M9?

- Date: 2026-12-04
- Practice: research
- Status: Complete (OECD and ECB API terms unconfirmed, see Not checked; the Eurostat choice is conditional on a person reading its API terms)
- Author: Sonnet 5.5 agent, M0.10b. Terms and documentation pages only; no publisher data, API or structure endpoint was called. Pages were read with a generic fetch client.
- Links: PLAN M0.10b, M0.9, M9.4; plan O23, O24; DESIGN sections 1.2, 7.1, 12.5, 15; ADR 0007; `research/20261204-platform-engineering-best-practices#G-01`
- Verified against sources on 2026-12-04: see docs/plans/20261204-m0-foundations-and-spikes/005-wave-1-verification.md

## Question

Which of ECB or Eurostat is the third SDMX publisher for the M9 scale-out proof, judged on licence (reuse, redistribution, attribution), terms for automated access (rate limits, headers, registration, prohibited uses), SDMX version and API style, and stability? Also record the current OECD and BIS licence and automated-access terms. A person must still confirm each publisher's terms before its `Source` contract is written (O24).

## Claims

All accessed 2026-12-04. Quotes are verbatim; where the fetch tool returned a summary instead of full text, the quote is the short passage it returned.

| ID | Claim | Status | Evidence | Source URL |
|---|---|---|---|---|
| C-001 | ECB website content may be reused free, with the ECB cited | confirmed | "users of this website may make free use of the information obtained directly from it"; "the ECB must be cited as the source." Modifications "must be stated explicitly." | https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html |
| C-002 | ECB statistics have free reuse including commercial, if the source is quoted and data are not modified | confirmed | "free access and free reuse"; reuse is "on the condition that the source is quoted"; free "irrespective of any subsequent commercial or non-commercial use." | https://www.ecb.europa.eu/stats/ecb_statistics/governance_and_quality_framework/html/usage_policy.en.html |
| C-003 | The ECB statistics policy says statistics, including metadata, must not be modified | confirmed | "All publicly available ESCB statistics may be reused free of charge on the condition that the source is quoted (e.g. “Source: ECB statistics.”) and that the statistics (including metadata) are not modified." Our pipeline normalises, so whether derived data counts as modified needs a person to judge. | https://www.ecb.europa.eu/stats/ecb_statistics/governance_and_quality_framework/html/usage_policy.en.html |
| C-004 | ECB pages state no automated-access terms and no rate limit | partly | "The page contains no terms on automated access." The ESCB page adds only "Access to ESCB statistics may be restricted in exceptional circumstances." The ECB Data Portal API help pages (data.ecb.europa.eu/help/api/overview, /help/api/data, /terms-use) returned HTTP 503 on every attempt, so the API terms are unread. | https://www.ecb.europa.eu/stats/ecb_statistics/governance_and_quality_framework/html/usage_policy.en.html |
| C-005 | ECB offers SDMX 2.1 RESTful web services | confirmed | "SDMX 2.1 RESTful web services" giving "programmatic access to data and metadata disseminated via the ECB Data Portal." Page states no base URL or limits. | https://www.ecb.europa.eu/stats/ecb_statistics/co-operation_and_standards/sdmx/html/index.en.html |
| C-006 | Eurostat reuse of statistical data is permitted with acknowledgement, no written licence | confirmed | "Reuse of statistical data, metadata, publications, and other dissemination tools" is authorised "provided the source is acknowledged"; "There is no special procedure or requirement for a written licence." Editorial content is CC BY 4.0. | https://ec.europa.eu/eurostat/web/main/help/copyright-notice |
| C-007 | Eurostat attribution and change marking | confirmed | "you can re-use the content provided you acknowledge the source and indicate any changes you have made"; for modified data or text: "this must be stated clearly to the end user of the information. A disclaimer regarding the non-responsibility of Eurostat shall be included."; dataset citation "Source: [digital object identifier (DOI) number of the Eurostat dataset], [access date]" | same as C-006 |
| C-008 | Eurostat carve-outs: third-party material and some non-EU data are not freely reusable | confirmed | "The permission granted above does not extend to any material whose copyright is identified as belonging to a third-party." Some material "may not be reused for commercial purposes", including data from sources other than Eurostat and data for non-EU/EFTA/candidate countries. Logos excluded. | same as C-006 |
| C-009 | The Eurostat copyright page says nothing on automated access | confirmed | "The page contains no mention of automated access, scraping, bots, or crawling." (fetch summary) | same as C-006 |
| C-010 | Eurostat API is open, SDMX 2.1 and 3.0 REST, no registration stated | partly | "Statistics API is a REST web service for data query focused on supporting Eurostat Visualisations Tools and open for public use." That sentence describes the Statistics API (JSON-stat 2.0); the SDMX 2.1 and 3.0 services are listed on the same page without it; supports CORS; SDMX 3.0 follows "SDMX technical specifications for version 3.0", 2.1 follows version 2.1; base "ec.europa.eu/eurostat/api/dissemination". The page states no rate limits, headers or registration (silence, not a statement of none). | https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-getting-started |
| C-011 | Eurostat documents structure retrieval (dataflow, DSD, codelist) | confirmed | "/sdmx/2.1/dataflow/ESTAT/NAMA_10_GDP", "/sdmx/2.1/datastructure/ESTAT/NAMA_10_GDP", "/sdmx/2.1/codelist/ESTAT/GEO"; outputs SDMX-ML 2.1, SDMX-CSV, JSON-stat 2.0, TSV. Large requests: "asynchronous requests ... may be useful"; no numeric limits given. | https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-detailed-guidelines/sdmx2-1/structure-queries |
| C-012 | ECB documents structure of a dataflow | unconfirmed | ECB Data Portal help pages returned 503. Dataflow ids not read from an ECB page. | https://data.ecb.europa.eu/help/api/overview |
| C-013 | BIS statistics: use "unrestricted" on conditions | confirmed | "The use of the statistics is unrestricted, provided that:" BIS cited as source; translations flagged "not an official BIS translation"; use "must not be potentially misleading"; inclusion in a product "will not result in any additional charge to subscribers or other users"; no warranty; no investment advice. "No other use is permissible." | https://data.bis.org/help/legal |
| C-014 | BIS general site material is non-commercial redistribution only; Data Portal statistics fall under the statistics terms | confirmed | "Users may download, display, print out, photocopy or redistribute any BIS Material for non-commercial purposes." Data Portal statistics are carved out of the "limited extract" allowance and governed by "About BIS statistics". | https://www.bis.org/terms_conditions.htm |
| C-015 | BIS API terms | confirmed | API "based on the SDMX RESTful web services"; provided "as-is" and may be suspended or ended at any time; "Users therefore agree, for each API, to use the most up-to-date version available"; users may not modify, distribute, decompile or reverse engineer the APIs; BIS reserves "to limit or suspend any User's IP address access to the APIs at any time and without notice." No numeric rate limit, header or registration requirement stated. | https://data.bis.org/help/legal |
| C-016 | BIS API docs and bulk download exist | partly | The data portal footer links "BIS API documentation" (https://stats.bis.org/api-doc/v2/) and "Bulk downloads" (https://data.bis.org/bulkdownload). The API doc page returned footer text only; version and limits unread. | https://data.bis.org/help/api |
| C-017 | Redistribution of BIS raw statistics is covered by the statistics terms | partly | The legal page "doesn't have a separate redistribution clause"; conditions above and "No other use is permissible" are the limits. Whether serving a public copy of raw series qualifies as "use" under those conditions is a question for a person. | https://data.bis.org/help/legal |
| C-018 | OECD API limit is 60 downloads per hour, VPN not permitted | unconfirmed | Every OECD page returned HTTP 403 again (oecd.org/en/about/terms-conditions.html, oecd.org/termsandconditions, .../2024/09/api.html, .../2024/11/Api-best-practices-and-recommendations.html, data.oecd.org/api/sdmx-json-documentation/). A web search result summary attributed to those pages says 60 per hour (raised from 20 on 2025-11-25), "requests originating from VPNs or anonymised sources are not permitted", and some query parameters restricted. That is a search snippet, not an opened page. A person must read the page. | https://www.oecd.org/en/data/insights/data-explainers/2025/02/OECD-Data-Explorer-News.html |
| C-019 | OECD data licence and attribution terms | unconfirmed | OECD terms pages returned 403. Not read. | https://www.oecd.org/en/about/terms-conditions.html |
| C-020 | IMF prohibits automated bulk download without permission | confirmed (earlier run, not re-read) | "prohibits bulk download of information by automated technology without explicit permission" (see `20261204-platform-engineering-best-practices/007-verification.md`, UX-014). IMF is out of v1 (O23). | https://www.imf.org/external/terms.htm |

## Terms table

| Publisher | Redistribution | Automated access | Rate limit | Attribution |
|---|---|---|---|---|
| OECD | unconfirmed (403) | unconfirmed (search snippet only: VPN not permitted) | unconfirmed (snippet: 60 per hour; a person must read it) | unconfirmed |
| BIS | confirmed, conditional: "unrestricted, provided that" cite BIS, no extra charge, not misleading; "No other use is permissible" | confirmed: API allowed "as-is", may be suspended; IP can be limited "without notice"; use latest API version | confirmed none stated | confirmed: cite BIS as source |
| ECB | confirmed for statistics: free reuse "irrespective of any subsequent commercial or non-commercial use", if unmodified (modification clause partly read) | partly: no prohibition on the pages read; API help pages unread (503) | unconfirmed (API pages unread) | confirmed: cite the ECB; state modifications |
| Eurostat | confirmed: reuse authorised "provided the source is acknowledged", no written licence; third-party and some non-EU data excluded | partly: copyright page silent; API "open for public use"; no prohibition found | partly: none stated on pages read; not stated is not none | confirmed: acknowledge source, mark changes, dataset DOI and access date |

## Assessment

| Criterion | ECB | Eurostat |
|---|---|---|
| Licence | Free reuse, commercial included, but a "not modified" condition on statistics and metadata that a transform pipeline may breach | Reuse with acknowledgement and change marking; modification is allowed if stated; carve-outs for third-party and non-EU data are per-dataset checks |
| Automated access | API terms unread | API stated "open for public use"; silent on limits |
| SDMX and API style | SDMX 2.1 REST | SDMX 2.1 and 3.0 REST (JSON-stat, SDMX-CSV, SDMX-ML); more variants to handle |
| Structure documentation | unconfirmed | dataflow, DSD and codelist URL patterns documented with example `NAMA_10_GDP` |
| Stability | Unknown from pages read | Documented versioned API, 2.1 kept beside 3.0; no deprecation notice read |

## Recommendation

Eurostat, conditionally, with the ECB as runner-up. The evidence that Eurostat's terms permit automated access is only partly (C-009, C-010: the copyright page is silent, and "open for public use" is stated for the Statistics API, not the SDMX services), so the choice holds only once a person has read the Eurostat API terms (peer review R-015).

1. Eurostat's terms permit reuse and stated modification with acknowledgement and change marking, which fits a platform that transforms and republishes. The ECB statistics policy conditions reuse on statistics and metadata not being modified, which needs a person's reading before M9.
2. Eurostat's API is stated "open for public use" and its structure documentation (dataflow, DSD, codelist) was readable for M0.9b. The ECB API pages were unreachable (503), so its automated-access terms are unconfirmed.
3. Eurostat serves SDMX 2.1 and 3.0, so it tests the platform against a newer SDMX version than OECD and BIS, which suits a scale-out proof. The cost is more output variants (SDMX-CSV, JSON-stat), and 3.0 support is a risk to watch in the adapter.
4. Choose a dataset from Eurostat's own EU series, not partner-country or third-party data, to stay clear of the commercial-use carve-outs (C-008).

No page read states a rate limit, so the `Source` contract's `max_requests_per_hour` must be set conservatively and confirmed by a person (O24). The ECB becomes the pick if a person finds a blocker in the Eurostat API terms.

## Design-impacting findings

| ID | Finding | Affects | Follow-up |
|---|---|---|---|
| C-006, C-007, C-008 | Eurostat reuse needs source acknowledgement, change marking, a dataset DOI and access date; carve-outs are per dataset | DESIGN 12.5 and 15 licence gate; PLAN M9.4 | M9.4 Source contract: attribution text with DOI and access date; pick EU-only datasets; `serving.public` false until a person confirms |
| C-010, C-011 | Eurostat serves SDMX 2.1 and 3.0 in several formats; structure URL pattern documented | DESIGN 7.1 `sdmx` archetype; PLAN M0.9b, M9.4 | M0.9b builds the synthetic fixture from the documented 2.1 pattern and records the format actually served; one format chosen per Source contract |
| C-015 | BIS: API may be suspended, IP throttled without notice, latest API version required | DESIGN capture and fetch backoff; PLAN M9.4 | Capture treats a block as a pause, not a retry storm; contract records the API version |
| C-018 | OECD 60 per hour is only a search snippet | PLAN M9.4 `max_requests_per_hour`; O24 | A person reads the OECD page and enters the limit; do not hard-code 60 |
| C-013, C-014 | BIS data terms differ from BIS site terms (non-commercial only) | DESIGN 15; licence ids on `Source` | Contract cites `data.bis.org/help/legal`, not the site terms |
| C-003 | ECB "unmodified" condition | DESIGN 15 | Relevant only if ECB replaces Eurostat |

## Not checked

- OECD licence, attribution and the rate limit: all OECD pages returned 403; a person must read the OECD page and record the limit.
- ECB Data Portal API overview, data API and terms-of-use pages: HTTP 503 on repeated attempts; ECB rate limit, headers and structure documentation unread.
- `bis.org/statistics/about_stats.htm` (404) and `stats.bis.org/api-doc/v2/` (footer only): BIS API version and structure documentation unread.
- Eurostat SDMX 3.0 detail pages, any fair-use or throttling notice, and the text of Decision 2011/833/EU.
- The dimensions of the candidate Eurostat dataflow `NAMA_10_GDP` for M0.9b: reading them needs a structure call, which is out of bounds.
- No publisher endpoint was called. The fetch tool sometimes returned summaries, so a person should re-read the pages before the Source contracts are written.
