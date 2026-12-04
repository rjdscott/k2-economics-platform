# 0012: Local first, AWS later

- Status: Amended by 0027
- Date: 2026-12-04

## Context and problem statement

Development speed matters most early, and the AWS budget once hosted is $50 to $150 a month. But publishers keep no vintage history, so every release not captured is lost for good (0017). When and how do we move to AWS?

## Decision drivers

- Fast local loop, with the same images and config model as production.
- Capture raw payloads as early as possible.
- No Terraform without a cost model.
- The cheapest hosting that meets the SLIs.

## Considered options

1. AWS from day one.
2. Local only until the AWS milestone, with no exceptions.
3. Local first, one early exception for landing capture, AWS in M10.

## Decision outcome

Chosen: option 3.

- M0 to M9 run on Docker Compose, with the same images and twelve-factor config used later on AWS, and S3 (MinIO) and Iceberg REST catalog (Lakekeeper) APIs from day one.
- Exception: from M1, early landing capture runs on AWS, with a versioned, Object-Locked S3 bucket and a scheduled runner (0017). It is pre-approved spend, and 0017 is its cost model.
- Before any other Terraform, a cost-model ADR compares hosting options. Evaluated first: a single small EC2 host running the same compose file, plus S3 and CloudFront. ECS Fargate is the alternative. The same ADR picks the observability backend.
- Terraform uses GitHub OIDC, budget alarms and no NAT gateway. The landing bucket has its own Terraform state with `prevent_destroy`.
- A restore drill (landing, Iceberg, Postgres dumps per 0019) is a done-criterion of M10.
- The MCP server is not hosted (0020).

```mermaid
flowchart LR
  LOCAL["M0 to M9<br/>Docker Compose, MinIO, Lakekeeper"]
  CAPTURE["From M1<br/>landing bucket and capture runner on AWS, 0017"]
  COST["Cost-model ADR<br/>before any other Terraform"]
  AWS["M10<br/>platform on AWS, restore drill"]
  LOCAL --> COST
  COST --> AWS
  CAPTURE -->|"same bucket"| AWS
```

Option 1 pays for idle infrastructure while the design is still moving. Option 2 loses every release published before M10.

## Consequences

Good:
- Cloud spend starts only when there is something worth hosting; capture costs cents a month.
- The single-host option reuses the compose file, so local and AWS differ least.

Bad:
- Two operating modes from M1 to M9: capture on AWS, everything else local. Local runs read captured payloads from the bucket (0017).
- Local-only assumptions can creep in; using S3 and REST catalog APIs from day one limits this.
- A single host is a single point of failure; the cost-model ADR sets its availability target.
