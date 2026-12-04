# Research: S3 stand-in image for the local compose stack and CI (pre-M0.12)

- Date: 2026-12-04
- Practice: research
- Status: Partly complete (design-impacting claims verified 2026-12-04; three questions unanswered, see "Unanswered")
- Author: Sonnet agent, documentation pages only; the lead re-checks the design-impacting claims
- Links: DESIGN.md sections 8 and 13 (MinIO locally), PLAN M0.12, M1.4, M1.9; plan `20261204-m0-foundations-and-spikes/001-plan.md` (pre-M0.12, OT8, ruling 9)
- Verified against sources on 2026-12-04: see docs/plans/20261204-m0-foundations-and-spikes/005-wave-1-verification.md

## Question

Is there a maintained, freely usable container image of an S3-compatible object store for the local compose stack and CI, given that the plan assumes MinIO and doubts its community image status? The store must serve PyIceberg writes through Lakekeeper, DuckDB reads, and the M1.4 landing tests (put-if-absent, versioning, Object Lock). Access date for every row: 2026-12-04.

## Claims

| ID | Claim | Status | Evidence | Source URL | Accessed |
|---|---|---|---|---|---|
| C-001 | MinIO source is AGPLv3 | confirmed | "MinIO source is licensed under the GNU AGPLv3" | https://github.com/minio/minio | 2026-12-04 |
| C-002 | The MinIO repository is no longer maintained | confirmed | "THIS REPOSITORY IS NO LONGER MAINTAINED." Archived by the owner on Apr 25, 2026, read-only | https://github.com/minio/minio | 2026-12-04 |
| C-003 | MinIO community edition is source-only, with no prebuilt releases | confirmed | "The MinIO community edition is now distributed as source code only." and "We will no longer provide pre-compiled binary releases for the community version." | https://github.com/minio/minio | 2026-12-04 |
| C-004 | Old MinIO binaries get no updates | confirmed | "These legacy binaries will not receive updates." | https://github.com/minio/minio | 2026-12-04 |
| C-005 | MinIO publishes no maintained community container image on Docker Hub or Quay | partly | README says to build your own image from the Dockerfile and names no prebuilt image. A direct fetch of the Docker Hub page returned 404. Chainguard (third party) says MinIO "declined to patch MinIO containers". The date (23 Oct 2025) and the last tag come only from secondary sources and conflict | https://github.com/minio/minio ; https://www.chainguard.dev/unchained/secure-and-free-minio-chainguard-containers | 2026-12-04 |
| C-006 | MinIO's own replacement is AIStor Free, with an unnamed "free license" | partly | "AIStor Free: Full-featured, standalone edition for community use (free license)". The licence is not named and the README does not say whether an image is offered. The min.io/download and licence pages were not read | https://github.com/minio/minio | 2026-12-04 |
| C-007 | A third party offers a free MinIO image built from source | partly | Chainguard: free tier "available to all, no payment or account approval required", images `minio` and `minio-client`, rebuilt "typically on a daily basis". Only `:latest` is mentioned, so pinning by digest is possible but a tag scheme, licence and architectures are not stated. It is a third-party build of an unmaintained upstream | https://www.chainguard.dev/unchained/secure-and-free-minio-chainguard-containers | 2026-12-04 |
| C-008 | SeaweedFS is Apache-2.0 | confirmed | "Apache-2.0 license" (repository licence badge; the sentence "Licensed under the Apache License, Version 2.0" was not found on the page) | https://github.com/seaweedfs/seaweedfs | 2026-12-04 |
| C-009 | SeaweedFS publishes a stable image and multi-arch dev images | partly | Stable `chrislusf/seaweedfs` on Docker Hub. "Dev images ... built for linux/amd64 and linux/arm64" and "can break at any commit, and are not recommended for production". Stable tag architectures, digests and non-root user not checked | https://github.com/seaweedfs/seaweedfs | 2026-12-04 |
| C-010 | SeaweedFS supports multipart, versioning, Object Lock, ListObjectVersions and conditional headers | confirmed | The wiki page is a list, not a table. Entries: "GetBucketVersioning Yes See S3 Object Versioning", "PutBucketVersioning Yes", "GetObjectLockConfiguration Yes See S3 Object Lock and Retention", "PutObjectLockConfiguration Yes", "ListObjectVersions", "Conditional Headers (All operations)" / "Yes". A separate page "S3 Conditional Operations — If-Match, If-None-Match, If-Modified-Since, If-Unmodified-Since" exists; per-header detail (If-None-Match on PutObject) is on it and was not opened | https://github.com/seaweedfs/seaweedfs/wiki/Amazon-S3-API | 2026-12-04 |
| C-011 | S3 compatibility is tested in CI by SeaweedFS | confirmed | "The S3 compatibility suite and the SDK, IAM, SSE, policy, and Spark integration tests run in CI on every change." | https://github.com/seaweedfs/seaweedfs | 2026-12-04 |
| C-012 | DuckDB documents an Iceberg setup on SeaweedFS | partly | The DuckDB page names SeaweedFS and Lakekeeper as separate catalog sections. The SeaweedFS section: "SeaweedFS table buckets provide both halves of an Iceberg deployment: the embedded Iceberg REST Catalog serves the table metadata, and the table bucket stores the table data as Parquet files behind the same SeaweedFS S3 gateway." The example uses `ENDPOINT 'seaweedfs_host:8333'`, `URL_STYLE 'path'` and `URI 'http://seaweedfs_host:8181'`. It is SeaweedFS's own catalog, not Lakekeeper over SeaweedFS storage; that combination has no documented example. MinIO is not mentioned | https://duckdb.org/docs/2.0/core_extensions/iceberg/catalogs.html | 2026-12-04 |
| C-013 | Lakekeeper lists S3-compatible storage and names MinIO, Ceph and SeaweedFS | partly | README storage table: "MinIO, Ceph and other S3-compatible stores". Storage docs: "MinIO, SeaweedFS, and Ceph RGW before versions 19.2.6 and 20.2.4 or with `rgw_sigv4_insecure` enabled" do not support remote signing safely, so vended credentials (STS) are needed. RustFS and Garage are not mentioned. No storage backend is called "tested" | https://github.com/lakekeeper/lakekeeper ; https://docs.lakekeeper.io/docs/latest/storage/ | 2026-12-04 |
| C-014 | PyIceberg works with any S3-compatible endpoint | confirmed | "This could be used to use S3FileIO with any s3-compatible object storage service that has a different endpoint." Names no store, no mention of conditional writes | https://py.iceberg.apache.org/configuration/ | 2026-12-04 |
| C-015 | RustFS is Apache-2.0 with versioning and Object Lock | confirmed | "Licensed under Apache 2.0"; Versioning and Object Lock (WORM) "Available". Multipart and conditional writes are "not mentioned"; the README points to a compatibility matrix that was not read | https://github.com/rustfs/rustfs | 2026-12-04 |
| C-016 | RustFS is at a 1.0.x stable release with amd64 and arm64 images | partly | Latest 1.0.7 (26 Nov 2026), not marked pre-release. README: "rustfs/rustfs:latest" and "rustfs/rustfs:1.0.5"; build script targets "linux/amd64, linux/arm64". The releases page lists binaries only; the registry was not verified. "S3 Tables (Iceberg REST)" and "MinIO On-Disk Compatibility" are marked Preview | https://github.com/rustfs/rustfs ; https://github.com/rustfs/rustfs/releases | 2026-12-04 |
| C-017 | Garage lacks versioning, Object Lock and ListObjectVersions | confirmed | "Garage does not (yet) support object versioning." Object lock endpoints "Missing". Conditional write headers are not mentioned | https://garagehq.deuxfleurs.fr/documentation/reference-manual/s3-compatibility/ | 2026-12-04 |
| C-018 | Garage footprint | partly | Stated minimums: 1 GB RAM, 16 GB disk, x86_64 and ARMv7/ARMv8. No licence, image or digest statement on that page | https://garagehq.deuxfleurs.fr/ | 2026-12-04 |
| C-019 | Ceph RGW supports multipart, versioning and Object Lock, but conditional PutObject is not documented | partly | Feature table: multipart and bucket object versions "Supported"; Object Lock: Put Object Retention and Legal Hold documented. PutObject headers list no `If-Match` or `If-None-Match`. Image, arch and footprint not checked. Ceph is a multi-daemon system and is heavy for a compose stack by design (judgement, not from a source) | https://docs.ceph.com/en/latest/radosgw/s3/ ; https://docs.ceph.com/en/latest/radosgw/s3/objectops/ | 2026-12-04 |
| C-020 | Adobe S3Mock is Apache-2.0, supports versioning, Object Lock and multipart, and is test-only | confirmed | "Versioning API: Basic S3 versioning support"; object lock operations marked supported; "S3Mock is a testing tool and lacks the security features required for production use." Path-style only. Conditional writes not listed. It is a JVM test server with no Iceberg or Lakekeeper support documented | https://github.com/adobe/S3Mock | 2026-12-04 |
| C-021 | LocalStack community edition is archived | confirmed | "this repository is now archived and read-only"; development moves to a unified image; free "Hobby plan for non-commercial use". Whether a community image is still pulled without an account was not stated | https://github.com/localstack/localstack | 2026-12-04 |
| C-022 | Resource footprint of SeaweedFS and RustFS | unconfirmed | No stated minimums found on the pages read. Needs measurement in a spike | n/a | 2026-12-04 |
| C-023 | Any candidate image runs as non-root and can be pinned by digest | unconfirmed | Image metadata (user, digest, signing) is in registry pages that were not read. Needs `docker inspect` on a pulled image in M0.12 | n/a | 2026-12-04 |

## Comparison

| Store | Licence | Maintained | Versioning and Object Lock | Conditional writes | Multipart | Arm and x86 | Iceberg docs |
|---|---|---|---|---|---|---|---|
| MinIO community | AGPLv3 | No, archived 25 Apr 2026; source-only | Yes (frozen) | Not checked | Yes | Build yourself | Lakekeeper names it |
| MinIO via Chainguard free image | Unstated | Third-party rebuild, daily | Same code as above | Same | Same | Unstated | Same |
| SeaweedFS | Apache-2.0 | Yes, CI-tested | Yes | Yes (header detail unread) | Yes | Dev images both; stable not checked | DuckDB, Lakekeeper |
| RustFS | Apache-2.0 | Yes, 1.0.7 on 26 Nov 2026 | Yes | Unconfirmed | Unconfirmed | Build targets both | Not found |
| Garage | Unstated on page read | Yes | No | Unconfirmed | Yes | x86 and Arm | None |
| Ceph RGW | Not checked | Yes | Yes | Not documented for PutObject | Yes | Not checked | Lakekeeper names it |
| Adobe S3Mock | Apache-2.0 | Yes | Yes (basic) | Unconfirmed | Yes | Topics list both | None |
| LocalStack community | Apache-2.0 plus EULA | Archived | Not checked | Not checked | Not checked | Not checked | None |

## Recommendation

**Primary: SeaweedFS** (Apache-2.0). It is the only candidate with maintained code, a stated CI-run S3 compatibility suite, versioning, Object Lock and conditional headers all documented, and a worked DuckDB Iceberg example and Lakekeeper mention. Conditions: use vended credentials (STS) rather than remote signing in Lakekeeper; confirm in M0.12 that a stable tag is available by digest, runs as non-root, and handles the M1.4 put-if-absent plus Object Lock tests (C-009, C-023).

**Runner-up: RustFS** (Apache-2.0). It documents versioning and Object Lock and reached 1.0.x, but multipart and conditional writes are unconfirmed, Iceberg and Lakekeeper docs do not mention it, and the project is young. Swap in only if SeaweedFS fails the non-root or Object Lock checks.

**Not recommended:** MinIO (archived, no maintained image; a Chainguard rebuild of frozen code would not receive upstream fixes), Garage (no versioning or Object Lock, which M1.4 and M1.9 need), S3Mock and LocalStack (test-only or archived).

Because the recommendation is not MinIO, **an ADR is needed (rule 9) and is not written here.** Lead ruling after peer review R-005: ADR 0034 is a wave 2 task. The questions under "Unanswered" are answered from documentation first, and spike S1 proves Lakekeeper on SeaweedFS storage with vended credentials before the owner accepts the ADR (OT8).

## Design-impacting findings

| ID | Finding | Affects | Follow-up |
|---|---|---|---|
| C-002, C-003 | The plan's doubt is right: MinIO community is archived and source-only | DESIGN.md sections 8 and 13 ("MinIO locally"), PLAN M0.12, M1.4, M1.9, `make up` text | ADR for the S3 stand-in (0034 or later), owner acceptance OT8, then DESIGN and PLAN wording ("MinIO" becomes the chosen store) |
| C-010, C-017 | The store must support versioning and Object Lock for M1.4 and M1.9, which rules out Garage | M1.4, M1.9 | Keep these as ADR selection criteria |
| C-013 | Lakekeeper remote signing is unsafe on SeaweedFS and Ceph; vended credentials are required | M0.12 Lakekeeper config, spike S1 | Configure `sts-enabled`; S1 exercises it |
| C-012 | DuckDB needs `URL_STYLE 'path'` and a custom endpoint for non-AWS stores | S1, S2 spikes | Note in spike charters |
| C-022, C-023 | Footprint, digest and non-root are unconfirmed | M0.12 test `test_core_stack_healthy`, rule 12 | Check in M0.12 with `docker inspect`; add to the ADR as consequences |
| Plan text | The plan says the research should confirm Lakekeeper's image runs non-root and exposes a health endpoint. This record did not check that | M0.12, ADR 0034 | Unanswered; documentation research in wave 2, before ADR 0034 is drafted (lead ruling) |

## Unanswered

pre-M0.12's done-criteria ("the record answers both questions with sources; the ADR exists if a replacement is needed") are not met. Open:

1. Does the Lakekeeper image run as non-root, and does it expose a health endpoint? (the plan's second question; not checked)
2. SeaweedFS stable image: digests, non-root user and arm64 (C-009, C-023).
3. Lakekeeper with SeaweedFS as its storage, using vended credentials: no documentation example covers it (C-012, C-013).

Questions 1 and 2 go to documentation research in wave 2, before ADR 0034 is drafted. Question 3 needs running code: spike S1 proves it before the ADR is accepted.

## Not checked

- Lakekeeper image user and health endpoint (the plan's second question).
- Registry pages (Docker Hub, GHCR, Quay): digests, non-root users, tag schemes, image sizes. Docker Hub pages refuse or 404 on automated fetches, so a person must read them.
- AIStor Free licence terms and image availability (min.io/download not read).
- Exact MinIO last-image date and tag: only secondary sources, which conflict.
- Per-header conditional write support (`If-None-Match: *` on PutObject) for SeaweedFS and RustFS; RustFS and Garage multipart and compatibility matrices.
- Ceph RGW image, architectures and licence; Garage licence and image; LocalStack image availability.
- Memory and disk use of any candidate (needs measurement).
