# Research questions: platform and data engineering best practices

- Date: 2026-12-04
- Practice: research
- Status: In progress
- Lead: main session (plans, briefs, verifies). Researchers: four Sonnet agents, one per area. Gap analysis: one Opus agent.
- Decision that depends on it: which practices to fold into DESIGN.md v0.2, docs/PLAN.md, ADRs and skills. Owner approves each item first; no doc changes before approval.

## Question

What do the best public economic data services, open-source data platforms, large engineering organisations and standards bodies do that K2 Economics should adopt, so that it is both a principal-level engineering showcase and a dependable public data service?

## Owner scope (2026-12-04)

- Purpose: showcase plus real service.
- Benchmarks: economic data services (FRED and ALFRED, DBnomics, OECD Data Explorer, IMF Data, Our World in Data, Nasdaq Data Link); open-source data platform repos; published big-tech practice (Google SRE, Netflix, Uber, Airbnb, Spotify, LinkedIn); standards bodies (ODCS, data product specs, SDMX, DCAT, FAIR, OpenLineage, OpenTelemetry, SLSA, OpenSSF).
- Depth: all four areas below.

## Areas and files

| File | Area | Core questions |
|---|---|---|
| 002-data-engineering.md | Data engineering rigor | Data contract and data product standards; quality testing practice; lineage; schema evolution; backfill and reprocessing; bitemporal and vintage modelling as done by ALFRED and others; lakehouse table maintenance |
| 003-reliability-operations.md | Reliability and operations | SLOs and error budgets for data; data freshness and correctness SLIs; incident response; observability conventions; backup, restore drills and disaster recovery; cost control |
| 004-delivery-supply-chain.md | Delivery and supply chain | CI/CD and trunk-based flow; DORA metrics; release management; SLSA, SBOM, OpenSSF Scorecard and Best Practices badge; dependency and secrets policy; infrastructure as code practice |
| 005-developer-user-experience.md | Developer and user experience | API design, versioning and deprecation; how economic data services expose vintages, citation and bulk access; catalog and metadata standards (DCAT, schema.org Dataset, FAIR); documentation structure; repository excellence |
| 006-gap-analysis.md | Gap analysis | Each practice against our docs: status (met, partly, missing, deliberately not adopted), proposed change, cost, milestone |

## Rules for researchers

Primary sources only. Every claim has a status (confirmed, wrong, partly, unconfirmed), a source URL, an access date and a short quote or observation. Never answer from memory. Outbound requests carry no personal or project-identifying details.
