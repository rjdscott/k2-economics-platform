# Research: ABS and RBA licence and access terms, for owner confirmation (OT1)

- Date: 2026-12-04
- Practice: research
- Status: Complete as research; owner confirmation (OT1) still required
- Author: Sonnet agent, documentation and terms pages only, no publisher data, API, structure or data-file requests
- Links: plan `20261204-m0-foundations-and-spikes/001-plan.md` (OT1, M0.9a, working rules), CLAUDE.md rules 7 and 11, earlier record `20261204-publisher-and-tooling-facts/001-findings.md` items 4 to 6
- Verified against sources on 2026-12-04: see docs/plans/20261204-m0-foundations-and-spikes/005-wave-1-verification.md

## Question

What licence and access terms apply to ABS and RBA statistical data, can small extracts be redistributed in a public repository, with what attribution, what is excluded, what applies to automated access, and which series in RBA tables F1 and F2 are the RBA's own? The owner confirms this in OT1 before any request to either publisher. Access date for every row: 2026-12-04.

## Claims: ABS

| ID | Claim | Status | Evidence (verbatim) | Source URL | Accessed |
|---|---|---|---|---|---|
| A-001 | Licence is CC BY 4.0 for website material | confirmed | "All material presented on this website is provided under a Creative Commons Attribution 4.0 International licence" | https://www.abs.gov.au/website-privacy-copyright-and-disclaimer | 2026-12-04 |
| A-002 | Copyright holder | confirmed | "The Commonwealth owns the copyright in all material produced by the Australian Bureau of Statistics (ABS)." | https://www.abs.gov.au/ccby | 2026-12-04 |
| A-003 | The licence statement covers the Data API itself | unconfirmed | The licence text says "material presented on this website". The pages read do not mention APIs. The API user guide has no licence or terms text; it links only a privacy policy and the site-wide page. No API-specific licence page was found | https://www.abs.gov.au/about/data-services/application-programming-interfaces-apis/data-api-user-guide ; https://www.abs.gov.au/ccby | 2026-12-04 |
| A-004 | Redistribution of small extracts in a public repository | partly | CC BY 4.0 allows copying and redistribution with attribution for covered material (the licence deed was not re-read; this is the licence's standard grant). Not stated for API output, see A-003. Also: "Where no indication of licensing is provided within the product, full copyright terms will apply." | https://www.abs.gov.au/ccby | 2026-12-04 |
| A-005 | Attribution wording required | partly | Primary pages say only: "Material obtained from this website is to be attributed to this department." and point to "Attributing ABS material". That page would not render for the fetcher (footer links only). Search snippets suggest "Source: ABS" for unchanged and "Based on ABS data" for modified material, which is secondary and unverified. A person must read the page | https://www.abs.gov.au/privacy-and-legals ; https://www.abs.gov.au/websitedbs/d3310114.nsf/Home/Attributing+ABS+Material | 2026-12-04 |
| A-006 | Exclusions | confirmed | Not covered: "the Commonwealth Coat of Arms", "the ABS logo", "material protected by a trade mark", "unit record data (microdata)", "content supplied by third parties"; also sub-brands (DataLab, SEAD) and Census and other branding | https://www.abs.gov.au/ccby | 2026-12-04 |
| A-007 | Third-party material | confirmed | "Wherever a third party holds copyright in material presented on this website, the copyright remains with that party." and "Their permission may be required to use the material." | https://www.abs.gov.au/ccby | 2026-12-04 |
| A-008 | No-endorsement wording | partly | Only: "The inclusion of non-ABS data does not constitute either an endorsement or a recommendation by the ABS of this material." There is no explicit "must not imply endorsement" clause on the pages read (CC BY 4.0 itself has one; deed not re-read) | https://www.abs.gov.au/ccby | 2026-12-04 |
| A-009 | API key | confirmed | "Data API keys have been removed" (29 November 2024). "The Data API is freely accessible without the need for an API key." | https://www.abs.gov.au/about/data-services/application-programming-interfaces-apis/data-api-user-guide | 2026-12-04 |
| A-010 | Rate limits, fair use, prohibited uses, required headers | unconfirmed | None stated on the user guide, copyright or privacy-and-legals pages. Only: "Performance and availability may be impacted during periods of high use." and the service "only responds to a single GET method". The `/using-api` and changelog pages were not re-read for this | https://www.abs.gov.au/about/data-services/application-programming-interfaces-apis/data-api-user-guide | 2026-12-04 |
| A-011 | Availability and change warning | confirmed | "Availability of the ABS Data API (Beta) is not guaranteed." "The service may be subject to change." Notifications by contacting the ABS contact address given on the cited page (register of interest) | same | 2026-12-04 |
| A-012 | Automated access, robots, crawling | unconfirmed | The site-wide copyright and privacy pages say nothing on it. robots.txt was not read | https://www.abs.gov.au/privacy-and-legals | 2026-12-04 |
| A-013 | Disclaimer | confirmed | "You access and use material at your own risk." "We do not permit you to display pages from this website within frames on another website." | https://www.abs.gov.au/privacy-and-legals | 2026-12-04 |

## Claims: RBA

| ID | Claim | Status | Evidence (verbatim) | Source URL | Accessed |
|---|---|---|---|---|---|
| R-001 | General licence | confirmed | Section 2: "all RBA Material is provided under a Creative Commons Attribution 4.0 International License" | https://www.rba.gov.au/copyright/ | 2026-12-04 |
| R-002 | Statistical tables fall under "Financial Data" terms, not plain CC BY | confirmed (that tables are Financial Data Materials is a reading of the definition) | Section 2 lists under Excluded Material, "not provided under the CC BY 4.0 Licence": "RBA Financial Data: Use of information, rates, facts or knowledge represented in numerical or statistical form (including any annotations) published by the RBA other than the Cash Rate (Financial Data) and the use of materials (including graphs, tables, webpages or other publications made available by the RBA) that include Financial Data (Financial Data Materials) is permitted subject to the terms and conditions specified in Section 5 below." The notice does not use the words "statistical tables". | https://www.rba.gov.au/copyright/ | 2026-12-04 |
| R-003 | Permitted use and redistribution of Financial Data | confirmed | Section 5: "the Financial Data and Financial Data Materials may be used, reproduced, published, communicated to the public or otherwise referenced for personal or commercial use only if it is not stated, represented or in any way implied (other than in respect of proper attribution as required by Section 3 above) that the RBA endorses any use...". Further Section 5 conditions: third-party content "may not be reproduced, published, communicated to the public, adapted, referenced or otherwise used without obtaining the consent of the third party"; "The RBA may withdraw, modify or amend any Financial Data"; and "improper commercial exploitation" is banned, including "charging a fee to customers for access to the Financial Data and/or Financial Data Materials without informing customers that the Financial Data and/or Financial Data Materials are published on this website without a fee being charged by the RBA" and "misrepresenting the Financial Data and/or Financial Data Materials as being attributable to, or deriving from some other source". | https://www.rba.gov.au/copyright/ | 2026-12-04 |
| R-004 | Attribution wording | confirmed | Section 3: "Source: Reserve Bank of Australia [year] OR Source: RBA [year]" | https://www.rba.gov.au/copyright/ | 2026-12-04 |
| R-005 | No-endorsement wording | confirmed | "Attribution cannot be done in any way that suggests that the RBA endorses you or your use of the RBA Material." Also Section 5: "The RBA does not endorse or promote any financial instrument, transaction or other use" | https://www.rba.gov.au/copyright/ | 2026-12-04 |
| R-006 | Exclusions | confirmed | Section 2 excludes the RBA logo, banknote images, multimedia ("may not be reproduced, published, communicated to the public"), site scripts, styles and fonts, and Third Party Material: "Material containing, or derived from or prepared using, content obtained from a third party" "may not be reproduced, published, communicated to the public, adapted or otherwise used in whole or part" | https://www.rba.gov.au/copyright/ | 2026-12-04 |
| R-007 | Cash Rate has its own terms | confirmed | Section 2: use of the Interbank Overnight Cash Rate and materials "is permitted subject to the terms and conditions specified in Section 4 below." Section 4 carries the same no-endorsement condition: "may be used, reproduced, published, communicated to the public or otherwise referenced for personal or commercial use only if it is not stated, represented or in any way implied ... that the RBA endorses". F1 carries the cash rate. | https://www.rba.gov.au/copyright/ | 2026-12-04 |
| R-008 | Disclaimers the repo must carry or respect | confirmed | Section 5: "the RBA does not recommend use of any Financial Data or Financial Data Materials as a Financial Benchmark"; "Users ... assume the entire risk related to their use"; "The RBA may withdraw, modify or amend any Financial Data". Section 7.1: "the RBA accepts no responsibility for the accuracy or completeness of any RBA Material" | https://www.rba.gov.au/copyright/ | 2026-12-04 |
| R-009 | ABS data on RBA pages | confirmed | Section 7.2: "Australian Bureau of Statistics (ABS) data are used with permission"; "copyright for ABS data resides with the Commonwealth of Australia."; "The conditions for using ABS data are available on the ABS website." | https://www.rba.gov.au/copyright/ | 2026-12-04 |
| R-010 | Automated access terms, rate limits, required headers or keys | unconfirmed | The copyright notice has no provision on crawling, scraping or bulk download. No API terms page was found. robots.txt not read. The statistics page says only that tables "are subject to revisions and may be withdrawn or discontinued at any time (in whole or in part)." | https://www.rba.gov.au/copyright/ ; https://www.rba.gov.au/statistics/tables/ | 2026-12-04 |
| R-011 | Linking and framing | confirmed | Section 8: "You may link to this website, provided you do so in a way that is fair and legal and does not damage or take advantage of the RBA's reputation. You must not: establish a link in such a way as to suggest any form of association, approval or endorsement with or by the RBA where none exists; establish a link to this website in any website that is not owned by you; or frame this website on any other site." The RBA may withdraw linking permission without notice. Relevant to documentation links in a public repo | https://www.rba.gov.au/copyright/ | 2026-12-04 |
| R-012 | Statistical-tables page: other-organisation content | partly | The page says tables are "produced by the Reserve Bank of Australia and other organisations." It gives no F1 or F2 specific source statement | https://www.rba.gov.au/statistics/tables/ | 2026-12-04 |

## RBA F1 and F2: series and stated sources

The tables' own notes (series lists with Source rows) sit in the table files, which this run must not download. No separate F1 or F2 notes or documentation page exists on the sites read (the tables index lists only data files and the F1 "Use of Expert Judgement" file). So the per-series Source row is **unconfirmed for every series**; the owner reads it in the table notes (OT1). What the published change log and other pages say:

| ID | Table | Finding | Status | Evidence | Source URL |
|---|---|---|---|---|---|
| S-001 | F1 | Cash rate (interbank overnight), cash market data and Expert Judgement detail are RBA-compiled | partly | Change log 12 Apr 2022: F1 "will provide additional data on some days where Expert Judgement has been applied"; "Cash Rate Total Return Index has been added as a data series in F1" (9 May 2016). The cash rate is an RBA series, but no source statement per series was read | https://www.rba.gov.au/statistics/tables/changes-to-tables.html |
| S-002 | F1 | Treasury Note yields (1, 3, 6 month) were added in 2010; a dealer survey by the RBA was discontinued 20 May 2013. The current source of the Treasury Note series is not stated on pages read | unconfirmed | 21 Jan 2010: "1-, 3- and 6-month Treasury Note yields" added. 21 May 2013: "the dealer survey of 4.30 pm Treasury Note closing yields conducted by the RBA has been discontinued." Possible third-party series: flag for owner | same |
| S-003 | F2 (daily), F2.1 (monthly) | Since 29 Dec 2023 the bond series are RBA assessments of closing yields on Australian Government Securities. Series: Australian Government 2, 3, 5, 10 year and 10 year inflation-indexed (F2.1: Commonwealth Government). Source stated as "RBA" for new table F16 | confirmed (for F2 and F2.1 current series) | "calculated from the RBA's assessment of closing bond yields"; "These yields are not (and are not administered by the RBA as) financial benchmarks"; assessments "informed by information provided to the RBA by a number of market participants, although the assessments are solely made by the RBA" (second wording from a search snippet of the RBA site; the change-log wording confirmed in the fetch is "These yields are not (and are not administered by the RBA as) financial benchmarks".) | same |
| S-004 | F2, F2.1 | NSW Treasury Corporation 3, 5 and 10 year series (a state-government issuer) were removed 29 Dec 2023 | confirmed | Change log 29 Dec 2023: "Three NSW Treasury Corporation bond series (3, 5 and 10 year) were removed." Removed, so not in the current table, but present in older vintages and historical files | same |
| S-005 | F2, F2.1 | History before 1 Jan 2021 was deleted for several interest-rate series "for commercial reasons", and the methodology changed (31 Mar 2023) | confirmed | "These deletions and changes are due to commercial reasons." This suggests a licensed third-party source existed for the deleted history. The change log does not name it | same |
| S-006 | F16 (not F1 or F2) | In 2013 yields were "sourced from Yieldbroker Pty Limited" | confirmed | 21 May 2013 and 18 Sep 2013 entries. Context only: F16 is outside the scope here, but it shows the RBA has used a third-party feed for yields | same |
| S-007 | F1 and F2 | Exact series list and per-series Source rows | unconfirmed | Not on any page read; in the table files only. A person must read the notes of F1, F1.1, F2 and F2.1 | n/a |

Flag for the owner: S-002 (Treasury Note series in F1) is the one possibly non-RBA series; S-004 and S-005 matter only if old vintages or historical files are recorded. The plan rule (ruling 5) says a table with any third-party series is never committed.

## Design-impacting findings

| ID | Finding | Affects | Follow-up |
|---|---|---|---|
| R-002, R-003 | RBA statistical data appears to be under the Financial Data terms, not plain CC BY; reproduction is allowed on a no-endorsement condition, but the carve-out and full condition list need the owner's reading | Source contract `licence` for `rba` (CLAUDE.md rule 11, licence id `RBA-Financial-Data`), M0.9a | OT1 confirms; attribution `Source: RBA [year]` plus a no-endorsement and no-benchmark disclaimer in `ATTRIBUTION.md` |
| A-003 | ABS licence for the API itself is not stated anywhere read; the CC BY grant is for "this website" | `abs` Source contract, M0.9a real fixtures | OT1; optionally ask the ABS through the ABS contact address given on the cited page (owner decision) |
| A-010, R-010 | Neither publisher states rate limits, required headers or prohibited uses for automated access | `access_terms` and `k2e land` politeness (M1.5), M0.9a | Contract records `request_limit` from owner decision; use a conservative default and a generic User-Agent |
| S-002, S-005 | F1 may hold a third-party Treasury Note series; F2 history had commercially restricted content | Fixture choice for RBA (ruling 5, AC6) | OT1 reads F1 and F2 notes; if any third-party series, record only a table without them |
| A-005 | ABS attribution wording not verified | `ATTRIBUTION.md` for ABS | A person reads "Attributing ABS material" |
| R-011 | RBA forbids linking from sites not owned by the linker | Docs and READMEs that link to RBA pages | Owner decides whether links to rba.gov.au are acceptable, or cites URLs as plain text |
| R-009 | RBA pages carrying ABS data are under ABS conditions | RBA tables with ABS-sourced series | Covered by the F1 and F2 series check |

## Checklist for the owner (OT1)

ABS
- [ ] I read the ABS copyright page and "Attributing ABS material" and the attribution wording to use is: ______
- [ ] CC BY 4.0 permits redistributing small extracts of Data API output in a public repository (or I have asked ABS and recorded the answer)
- [ ] No ABS-API-specific terms, rate limit or required header exist beyond: ______ (state any request limit)
- [ ] I will exclude the ABS logo, Coat of Arms, microdata and third-party content from the repo
- [ ] Date I read the pages: ______

RBA
- [ ] I read Section 5 (Financial Data), including the carve-out from CC BY and the full conditions, and reproduction in a public repository is permitted on those terms
- [ ] Attribution wording: "Source: RBA [year]", with no wording that implies RBA endorsement; the repo carries the no-benchmark and no-warranty disclaimers
- [ ] I read Section 4 (Cash Rate) and it allows what F1 needs
- [ ] No rate limit, key or header is required for automated access; none is prohibited beyond: ______ (state any request limit)
- [ ] I read the notes of F1, F1.1, F2 and F2.1: every series is the RBA's own, or the third-party ones are: ______ (S-002 first)
- [ ] I have decided whether documentation may link to rba.gov.au pages (Section 8)
- [ ] Date I read the pages: ______

## Not checked

- Contents of the ABS "Attributing ABS material" page (did not render), the CC BY 4.0 deed, and any ABS API-specific terms page.
- robots.txt and any terms for automated access on both sites; any request limit set by either publisher.
- RBA copyright Sections 1, 4 (Cash Rate terms), 6 and the full Section 5 wording (only excerpts under the fetcher's quote limit were captured, so verbatim-quote rows are partial).
- The series lists and Source rows inside the F1, F1.1, F2 and F2.1 tables (files not downloaded, by rule).
- RBA change-log entries dated before 2010 and after the first 100,000 characters were only partly read.
- The lead's re-check of these claims against the sources has not yet been done.
