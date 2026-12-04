# 0034: RustFS as the local object store for compose, tests and CI

- Status: Proposed
- Accepted when: the owner accepts it on its pull request (OT8)
- Date: 2026-12-04
- Amends: 0004, 0012 and 0017 (each says "MinIO locally")

## Context and problem statement

The design assumes MinIO as the S3 stand-in for the compose stack, testcontainers and CI (DESIGN 4, 12.3 and 13; ADRs 0004, 0012 and 0017). MinIO's community repository was archived on 2026-04-25 and publishes no images, so M0.12 has nothing maintained to pin (research [20261204-s3-stand-in-image](../research/20261204-s3-stand-in-image/001-findings.md)). The owner asked for a tournament, and for real S3 everywhere to be weighed seriously (O37). Spike S6 ([charter](../spikes/20261204-s6-s3-stand-in-tournament/001-charter.md), [results](../spikes/20261204-s6-s3-stand-in-tournament/002-results.md)) took 17 candidates to a paper round and ran four through one test script with Lakekeeper 0.15.1, PyIceberg 0.12.0 and DuckDB 2.0.1. Which object store do the local stack, integration tests and CI use, or is it real S3 only?

## Decision drivers

- Tests never hit the network (DESIGN 12.3, CLAUDE.md rule 7). `make up` and `make e2e` work offline. Pull requests from forks run the integration and end-to-end checks of a public repository (ADR 0027).
- Gates G1 to G16 of the S6 charter, derived from the design:
  - Licence and maintenance.
  - Non-root, multi-arch, pinned image.
  - The Iceberg write and read path.
  - Conditional put with `If-None-Match: *`.
  - Multipart, versioning, DuckDB staging writes, paginated listing and batch delete.
  - Persistence.
  - At most a quarter of the 4 GB memory budget.
- Parity with production S3 where the design relies on it: conditional writes, versioning, Object Lock and STS credential vending (ADRs 0004 and 0017).
- Small upkeep: one container, no account, no AWS cost or credentials for contributors and agents (CLAUDE.md "Ask before").

## Considered options

1. RustFS 1.0.7.
2. Silo (a maintained MinIO fork), RELEASE.2026-11-12T00-00-00Z.
3. SeaweedFS 4.56 (`weed mini`).
4. Versity S3 Gateway v1.11.0 (posix backend).
5. Real AWS S3 only, no local store (option R).
6. A local store plus real-S3 checks (option H), in addition to one of options 1 to 4.

Dropped on paper with a quoted source (research [20261204-s6-s3-stand-in-candidates](../research/20261204-s6-s3-stand-in-candidates/001-findings.md)):

- MinIO community, Chainguard MinIO and AIStor Free.
- Zenko CloudServer, Ceph RGW and Apache Ozone.
- LocalStack, Garage, Adobe S3Mock, S3Proxy and s3s-fs.

Not run on expected score: Moto server and Floci.

## Decision outcome

Chosen: option 1, RustFS, plus the no-AWS part of option 6. RustFS passed every gate and scored highest, 99 of 100. It was the smallest of the stores with STS, at a 99 MiB peak, and it vends scoped credentials to PyIceberg and DuckDB with no IAM setup.

- **Image.** `rustfs/rustfs:1.0.7`, pinned by index digest `sha256:69bd3c4d8d79b74723bfd68c9fbd9085155d4d4b44a5a136d87502f3075cc68c` (`linux/amd64` and `linux/arm64`). It runs as uid 10001 by default with a named volume at `/data`, keys from `RUSTFS_ACCESS_KEY` and `RUSTFS_SECRET_KEY`, and a healthcheck of `curl -fsS http://localhost:9000/health`. It is the same image in compose (M0.12), testcontainers (DESIGN 12.3) and CI. A bump re-runs the S6 `run.py`, or the M0.12 integration test that replaces it.
- **Lakekeeper warehouse.** Storage profile `type: s3`, `flavor: s3-compat`, `path-style-access: true`, `sts-enabled: true`, `remote-signing-enabled: false`, with the store's local keys as the storage credential. PyIceberg (PyArrow FileIO) and DuckDB (`ACCESS_DELEGATION_MODE 'vended_credentials'`) hold no S3 keys of their own. Lakekeeper runs with `user: "65532:65532"`. On AWS the profile changes to `flavor: aws` with an `sts-role-arn`; the clients do not change.
- **Clients that write directly** use a local key from the environment. These are `k2e land`, which writes landing objects with boto3, and dbt-duckdb, which writes staging Parquet. In S6, RustFS passed the gate checks: conditional put on plain and versioned buckets, three-part multipart, versioning with delete markers, and a 40 MiB DuckDB `COPY` with a glob read. It passed the paginated listing of 1,050 keys and batch delete of 500.
- **Object Lock checksum rule, client side.** RustFS, like SeaweedFS and Silo, accepts an upload with no `Content-MD5` or checksum header to a bucket with default retention; AWS refuses it (research A-010). M1.4 adds a unit test whose botocore `before-send` hook asserts every landing `PutObject` and `CompleteMultipartUpload` carries a checksum header. Everything else in M1.4's "versioning and Object Lock" tests runs on RustFS.
- **Real-S3 checks at gates, pending the owner.** The real-S3 part of option 6 is a short conformance suite run through `make test-private` at milestone gates. It covers conditional writes, the checksum rule, versioned restore and STS through Lakekeeper with `flavor: aws`, against a scratch bucket with a lifecycle rule. It creates an AWS resource and costs money, so it waits for the owner's approval ("Ask before"). It is not part of this decision.
- **Runner-up and exit.** Silo passed the same checks with the same Lakekeeper profile, so moving to it changes one compose service. If a RustFS release fails the S6 checks, or RustFS fails on arm64 or on GitHub-hosted runners, this ADR is amended to Silo.

```mermaid
flowchart LR
  subgraph LOCAL["Compose, testcontainers, CI"]
    LK["Lakekeeper<br/>sts-enabled, s3-compat"]
    RF[("RustFS<br/>S3 and STS")]
    PY["PyIceberg"]
    DD["DuckDB"]
    LAND["k2e land, dbt-duckdb staging"]
  end
  subgraph AWS["Production (later)"]
    LKA["Lakekeeper<br/>sts-enabled, aws, role"]
    S3[("S3 and STS")]
  end
  LK -->|"AssumeRole, scoped"| RF
  PY -->|"vended credentials"| RF
  DD -->|"vended credentials"| RF
  LAND -->|"local key, checksum asserted in a unit test"| RF
  LKA -->|"AssumeRole with role"| S3
  GATE["make test-private at gates<br/>(pending owner approval)"] -.->|"conformance suite"| S3
```

Why the others lost, judged against the drivers:

- **Silo**, 93. Its peak memory was nearly twice RustFS's (193 MiB), and its licence is AGPL-3.0. That is acceptable for an unmodified container, but it scores below Apache-2.0.
- **SeaweedFS**, 92. `weed mini` peaked at 599 MiB, most of a quarter of the 4 GB budget, and cold-started in 4.3 s against about 1 s.
- **Versity**, 90. It is the only store that refused the no-checksum upload, as AWS does. But it has no STS `AssumeRole` (Lakekeeper refuses a vended warehouse: `STS request failed: HTTP 405`), so DuckDB would need static keys. It also needs a root init container to set up its volume.
- **Real S3 only**, 71. It is the reference for every parity point. But pull requests from forks get no secrets or OIDC token (research GH-001, GH-002), so outside contributors' changes could not be integration-tested. Offline development is impossible. Every test session by a contributor or agent would need AWS credentials, contrary to DESIGN 12.3, CLAUDE.md rule 7, "Ask before" and the M0.3b deny rules. It costs an estimated $2 to $110 a month and adds minutes per run.

## Consequences

Good:
- M0.12 has a maintained, Apache-2.0, non-root, multi-arch image that passed every gate in S6. It cold-starts in about 1 s (a median of 0.6 to 1.3 s over two runs on the same host), idles at 36 MiB and peaked at 99 MiB under the S6 workload.
- Local clients use vended credentials, as they will on AWS, so credential handling is exercised from M0. The S6 scope check confirmed that a vended credential reaches only its own table.
- Tests, `make up` and `make e2e` stay offline and free. Fork pull requests run every check.
- The S6 harness doubles as an upgrade check for the image.

Bad:
- RustFS is young. 1.0.0 shipped on 2026-09-16, and its s3-tests coverage is bounded (455 implemented, 17 not implemented, 270 excluded). A release can regress, so image bumps must re-run the S6 checks.
- RustFS published 21 security advisories in the six months to 2026-12-04, 1 of them critical. The local store holds placeholder keys and public data only, stays on the compose network, and its port is never published beyond localhost. Its digest is bumped when an advisory lands.
- The local store does not enforce AWS's Object Lock checksum rule. The client-side unit test covers `k2e land`, but nothing local catches a new writer that forgets it until the gate suite runs, if the owner approves it.
- Measured on amd64 under Docker Desktop only. arm64 laptops and GitHub-hosted runners are unverified until M0.12's integration test runs there.
- Locally, Lakekeeper vends from the store's root keys, which is not the AWS pattern (a role ARN). The AWS profile is untested until deployment or the gate suite.
- Follow-up edits are needed:
  - DESIGN 4, 12.3, 13 and 14.
  - PLAN M0.12, M0.13, M1.4, M1.9 and M4.9.
  - ADRs 0004, 0012 and 0017.
  - The M0 plan's MinIO wording.
  - DESIGN 4's PyIceberg row, which names a `fast_forward_branch` that PyIceberg 0.12.0 does not have. The equivalent is `set_current_snapshot(ref_name=...)` with an ancestry check, pending S2.

  The S6 results list each one.
