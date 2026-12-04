# 0010: Hybrid catalog UI with Astro and React islands

- Status: Accepted
- Date: 2026-12-04

## Context and problem statement

The catalog must be fast, accessible and cheap to host, while showing live data, revision viewers and lineage. It must refresh when data is published, with or without Airflow. How do we build and refresh it?

## Decision drivers

- Static hosting cost on S3 and CloudFront.
- Live charts and revision viewers from the API.
- WCAG 2.2 AA and performance targets with a fixed measurement method.
- Refresh after each publish from the outbox (0015).
- One chart library.

## Considered options

1. Next.js app with a server runtime.
2. Fully static site.
3. Python UI (Streamlit, Evidence).
4. Astro static pages with React islands.

Chart library: Observable Plot; ECharts; Vega-Lite.

## Decision outcome

Chosen: option 4 with Observable Plot.

- Astro generates static pages from compiled catalog JSON. React islands call the API for live charts, revision viewers, lineage and status.
- Observable Plot is the only chart library. Pagefind serves catalog search.
- The catalog build is the outbox consumer `catalog` (0015): on `VintagePublished` and `CorrectionPublished` it regenerates catalog JSON for the affected dataset or product and rebuilds the affected pages. Contract changes rebuild through CI.
- Hosted on S3 and CloudFront from M10.
- Accessibility: WCAG 2.2 AA, checked by axe and Playwright journeys in CI.
- Performance: Lighthouse 90 or more in every category, measured in CI with mobile emulation, median of 3 runs per page, on this page set (DESIGN.md section 1.3): the home page, the `abs.cpi` dataset page, one `abs.cpi` series page, the `product.real_rates` product page and the status page.

Next.js needs a server runtime and costs more to host. A fully static site cannot show live revision viewers. Python UIs are fast to start but give stakeholders a weaker experience. ECharts is more capable but larger; Vega-Lite adds a grammar layer we do not need; Observable Plot is small and suits revision charts.

## Consequences

Good:
- Cheap hosting; most traffic never reaches the API.
- Performance results are comparable over time because the page set and method are fixed.

Bad:
- Two rendering paths (static and islands) to test.
- Build time grows with the number of series pages; per-dataset incremental builds keep it bounded.
- Observable Plot has few built-in interactions; zoom and brushing are our code.
