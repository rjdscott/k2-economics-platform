# Research: S3 stand-in candidates, Lakekeeper and client facts, and the real-S3-only option (spike S6)

- Date: 2026-12-04
- Practice: research
- Status: Complete (design-impacting claims spot-checked by the spike agent, see "Spot checks")
- Author: lead session; agents used: Sonnet (four topics: SeaweedFS and RustFS; Silo, MinIO images, Versity, Garage and CloudServer; other stores with Lakekeeper, DuckDB and PyIceberg facts; AWS prices and GitHub Actions limits), Opus (spike agent: registry observations, spot checks, paper round)
- Links: spike [S6 charter](../../spikes/20261204-s6-s3-stand-in-tournament/001-charter.md) and results; earlier record [20261204-s3-stand-in-image](../20261204-s3-stand-in-image/001-findings.md); owner decision O37; result ADR 0034

## Question

Which maintained S3-compatible stores could stand in for S3 in the local compose stack and CI, and which survive the S6 charter's must-haves on paper? What do Lakekeeper, DuckDB and PyIceberg need from a store? What would real AWS S3 only cost, and what does it do to CI on fork pull requests? It also answers the earlier record's open questions: whether the Lakekeeper image runs non-root and has a health endpoint, Lakekeeper storage support per store, and STS support per store.

Every row was read on 2026-12-04. Rows marked "observed" were read from the registry with `docker buildx imagetools inspect` and `docker image inspect` by the spike agent; the registry is the primary source for an image's digest, platforms, user and size.

## Claims

### Registry observations (spike agent)

| ID | Claim | Status | Evidence | Source | Accessed |
|---|---|---|---|---|---|
| I-001 | SeaweedFS `chrislusf/seaweedfs:4.56` is a multi-arch index | confirmed (observed) | Index `sha256:01e431db4f26c46be5c9a038e52931e7a067066b4d1fa3cbf08f720481f8466d`; platforms linux/amd64, linux/arm64, linux/arm/v7, linux/386, linux/ppc64le, linux/s390x; amd64 image 297 MB; `Config.User` empty (starts as root; `entrypoint.sh` drops to uid 1000 with `su-exec`); `weed version 30GB 4.56 604d39101`; curl and wget present | Docker Hub registry | 2026-12-04 |
| I-002 | RustFS `rustfs/rustfs:1.0.7` | confirmed (observed) | Index `sha256:69bd3c4d8d79b74723bfd68c9fbd9085155d4d4b44a5a136d87502f3075cc68c`; linux/amd64 and linux/arm64; 139 MB; `Config.User` `rustfs`, `id` gives uid 10001; `rustfs 1.0.7`; curl and `rc` present | Docker Hub registry | 2026-12-04 |
| I-003 | Silo `pgsty/silo:RELEASE.2026-11-12T00-00-00Z` | confirmed (observed) | Index `sha256:c20d112390b9a9ce8c11b8af95ad35bcaa62f4759663c09c936cd8d2b511f329`; linux/amd64 and linux/arm64; 60 MB; `Config.User` empty (root); binary prints "License: GNU AGPLv3", "Copyright: 2015-2025 MinIO, Inc.", "Modifications: Copyright 2025-2026 PGSTY". The `-distroless` tag (`sha256:a72e17773bdeb151999f9bf9d3bd842fb03850a577b730ab8c63343bb1f468fd`) also sets user `0` | Docker Hub registry | 2026-12-04 |
| I-004 | Versity Gateway `versity/versitygw:v1.11.0` | confirmed (observed) | Index `sha256:8319a530d08d537426e2f855bae5280709795dc73a3f0c347973ef915d6343c5`; linux/amd64 and linux/arm64; 38 MB; `Config.User` empty (root); wget present; `posix` backend flags include `--versioning-dir` and `--object-lock-mode` | Docker Hub registry; `versitygw posix --help` | 2026-12-04 |
| I-005 | Garage `dxflrs/garage:v2.6.0` | confirmed (observed) | Index `sha256:4b5a318fc9fe2fbec5d3af590eeafe05d83492e6411266fa0b9e215c20264013`; linux/amd64, linux/arm64, linux/386; 28 MB; `Config.User` empty; `garage v2.6.0`; single static binary with no shell | Docker Hub registry | 2026-12-04 |
| I-006 | Zenko CloudServer images are amd64 only | confirmed (observed) | `ghcr.io/scality/cloudserver:9.6.3` (`sha256:f2866fb05f4906118b4d9a16bae7a8cc76fb444b59e40328b23d90d376f48209`) and `9.5.13` list only linux/amd64 | GHCR registry | 2026-12-04 |
| I-007 | Lakekeeper `quay.io/lakekeeper/catalog:v0.15.1` | confirmed (observed) | Index `sha256:22dcb6044c106a962c242b70051bd226bd50c9134c763121d8713c37fe9a70ec`; linux/amd64 and linux/arm64; 84 MB; `Config.User` empty, so it starts as uid 0 unless compose sets `user:`; subcommands `migrate`, `serve`, `healthcheck` ("Check the health endpoint of the server"), `wait-for-db` | Quay registry; `lakekeeper --help` | 2026-12-04 |
| I-008 | Postgres `postgres:16` and the runner `ghcr.io/astral-sh/uv:0.9.25-python3.12-bookworm-slim` | confirmed (observed) | Postgres index `sha256:ce81150802644ddfac1db4da9e63be6f2a3818aa6ee98a7a28838aeea65dc37a`; uv index `sha256:e47cbc1a37bc146191f85069663f98dff4644667873a0a3051b8d7effe69ea82` (Python 3.12.12, uv 0.9.25) | Docker Hub and GHCR registries | 2026-12-04 |
| I-009 | PyIceberg 0.12.0 has no fast-forward method | confirmed (observed) | `ManageSnapshots` in the installed 0.12.0 wheel exposes `commit, create_branch, create_tag, remove_branch, remove_tag, rollback_to_snapshot, rollback_to_timestamp, set_current_snapshot`; `set_current_snapshot(ref_name=...)` sets `main` to the ref's snapshot | PyPI wheel `pyiceberg==0.12.0` | 2026-12-04 |

### SeaweedFS

Wiki pages read as `https://raw.githubusercontent.com/wiki/seaweedfs/seaweedfs/<Page>.md`; repository files from `https://raw.githubusercontent.com/seaweedfs/seaweedfs/master/`.

| ID | Claim | Status | Evidence | Source URL | Accessed |
|---|---|---|---|---|---|
| S-001 | Licence Apache-2.0 | confirmed | API `spdx_id` "Apache-2.0"; Docker Hub: "an alternative to MinIO, Apache 2.0 license" | https://api.github.com/repos/seaweedfs/seaweedfs | 2026-12-04 |
| S-002 | Released about weekly; latest 4.56 on 2026-11-30 | confirmed | 4.56 (11-30), 4.55 (11-23), 4.54 (11-16), 4.53 (11-08), 4.52 (11-02) | https://api.github.com/repos/seaweedfs/seaweedfs/releases | 2026-12-04 |
| S-003 | Backing | partly | Organisation `seaweedfs`; releases authored by one lead developer; a commercial Enterprise Edition is advertised by `weed version`. No company named in the files read | same; `weed version` output | 2026-12-04 |
| S-004 | Security policy | confirmed | SECURITY.md: "Security fixes land in the latest release." Private vulnerability reporting | .../master/SECURITY.md | 2026-12-04 |
| S-005 | Non-root | partly | Dockerfile has no `USER`; `entrypoint.sh` chowns `/data` then `exec su-exec seaweed`. PID 1 starts as root; compose `user: 1000:1000` starts it non-root | .../master/docker/Dockerfile.go_build ; .../docker/entrypoint.sh | 2026-12-04 |
| S-006 | Default command is a one-process cluster | confirmed | `CMD ["mini", "-dir=/data"]`, "Default to a complete single-process cluster (master+volume+filer+S3+admin)". `weed mini` is "appropriate for development and testing"; "defaults ... may evolve between releases. Pin a SeaweedFS version" | Dockerfile.go_build ; wiki Quick-Start-with-weed-mini | 2026-12-04 |
| S-007 | `If-None-Match: *` on PutObject and CompleteMultipartUpload | confirmed | "`*` matches only when the object does not exist (compare-and-create)"; "supported on GET, HEAD, PUT, POST (`CompleteMultipartUpload`), and COPY"; "At most one of any number of concurrent PUTs for the same key succeeds; the rest return 412" | wiki S3-Conditional-Operations | 2026-12-04 |
| S-008 | Multipart | confirmed | CreateMultipartUpload, UploadPart, CompleteMultipartUpload, AbortMultipartUpload, ListParts all "Yes" | wiki Amazon-S3-API | 2026-12-04 |
| S-009 | Versioning | confirmed | PutBucketVersioning, ListObjectVersions, DeleteObject with version id "Yes"; `get-object --version-id` example | wiki S3-Object-Versioning | 2026-12-04 |
| S-010 | Object Lock with GOVERNANCE, legal hold and bypass | confirmed | "Object Lock can only be enabled when creating a bucket"; "Users with `s3:BypassGovernanceRetention` permission can override protection; Admin users can always bypass" | wiki S3-Object-Lock-and-Retention | 2026-12-04 |
| S-011 | Default bucket retention | unconfirmed | No example of a default retention rule found; the tournament tests it | same | 2026-12-04 |
| S-012 | STS AssumeRole on the S3 port, on by default | confirmed | AssumeRole, AssumeRoleWithWebIdentity and others; "STS shares the S3 port"; "STS is on whenever the advanced IAM system is running, which is the default for `weed s3`, `weed server -s3` and `weed mini`". Trust policies are "deny by default" | wiki STS | 2026-12-04 |
| S-013 | Documented with Lakekeeper vended credentials | partly | Wiki "Lakekeeper Iceberg Integration": "Lakekeeper uses STS `AssumeRole` to obtain temporary credentials", with a role `LakekeeperVendedRole` in an IAM config. Written around SeaweedFS's S3 Tables API; it does not mention `flavor: s3-compat` | wiki Lakekeeper-Iceberg-Integration | 2026-12-04 |
| S-014 | Credentials | confirmed | `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` "seed initial S3 credentials"; with none, "All S3 operations are allowed without authentication" | wiki Quick-Start-with-weed-mini | 2026-12-04 |
| S-015 | Health endpoint on the S3 port | confirmed | S3 router registers `/status` and `/healthz`; image has curl | .../master/weed/s3api/s3api_server.go | 2026-12-04 |
| S-016 | Memory footprint | unconfirmed | No figure found; measured in the tournament | wiki Quick-Start-with-weed-mini | 2026-12-04 |

### RustFS

Repository files from `https://raw.githubusercontent.com/rustfs/rustfs/main/`; documentation from `https://docs.rustfs.com/en/`.

| ID | Claim | Status | Evidence | Source URL | Accessed |
|---|---|---|---|---|---|
| R-001 | Licence Apache-2.0 | confirmed | README "Licensed under Apache 2.0"; Dockerfile label | https://api.github.com/repos/rustfs/rustfs | 2026-12-04 |
| R-002 | Releases every one to two weeks; 1.0.0 on 2026-09-16, 1.0.7 on 2026-11-26 | confirmed | Release list | https://api.github.com/repos/rustfs/rustfs/releases | 2026-12-04 |
| R-003 | Company-backed | confirmed | Dockerfile `vendor="RustFS Team"`, `url="https://rustfs.com"` | .../main/Dockerfile | 2026-12-04 |
| R-004 | Security policy supports the latest release only | confirmed | SECURITY.md: supported "Latest", "< 1.0" not supported | .../main/SECURITY.md | 2026-12-04 |
| R-005 | Non-root by default | confirmed | `USER rustfs`, uid 10001; "every mounted path must be writable by that user" | .../main/Dockerfile ; README | 2026-12-04 |
| R-006 | `If-None-Match: *` on PutObject and multipart | partly | Inferred from the s3-tests gate list, not prose: `test_put_object_ifnonmatch_overwrite_existed_failed`, `test_multipart_put_current_object_if_none_match` are listed as implemented | .../main/scripts/s3-tests/implemented_tests.txt | 2026-12-04 |
| R-007 | Multipart | confirmed | "Create, upload parts, complete, and abort: Tested" | https://docs.rustfs.com/en/reference/s3-compatibility.md | 2026-12-04 |
| R-008 | Versioning and Object Lock | confirmed | "A normal delete creates a delete marker"; GOVERNANCE "Blocks deletion ... unless the caller has bypass permission and explicitly requests a bypass"; "Default bucket retention is calculated when a new object version or multipart upload is initiated" | .../administration/data/object/versioning.md ; .../object-lock.md | 2026-12-04 |
| R-009 | STS AssumeRole, with caller-inherited policies | partly | "Two actions are supported: AssumeRole, AssumeRoleWithWebIdentity"; "RoleArn ... Accepted for AWS compatibility"; "The temporary credential inherits the caller's policies"; for "regular IAM users"; whether the root key may call it is not stated | https://docs.rustfs.com/en/security-compliance/iam/sts.md | 2026-12-04 |
| R-010 | Lakekeeper documentation | unconfirmed | No Lakekeeper page found; RustFS ships its own Iceberg REST catalog, marked Preview | https://docs.rustfs.com/llms.txt ; README | 2026-12-04 |
| R-011 | Bounded compatibility claim | confirmed | s3-tests gate: 455 implemented, 17 unimplemented, 270 excluded; "does not claim complete coverage" | https://docs.rustfs.com/en/reference/s3-compatibility.md | 2026-12-04 |
| R-012 | Health endpoints | confirmed | `GET /health`, `/health/live`, `/health/ready` on port 9000 | https://docs.rustfs.com/en/operations/status-check.md | 2026-12-04 |

### Other stores

| ID | Claim | Status | Evidence | Source URL | Accessed |
|---|---|---|---|---|---|
| O-001 | Adobe S3Mock: Apache-2.0, maintained, non-root image | confirmed | 5.2.3 on 2026-09-19; "the image runs as the non-root `cnb` user" | https://raw.githubusercontent.com/adobe/S3Mock/main/README.md | 2026-12-04 |
| O-002 | S3Mock: persistence across restart not supported | confirmed | "reusing persisted data across restarts is not officially supported" | same | 2026-12-04 |
| O-003 | S3Mock: `If-None-Match` and STS | unconfirmed | Only "If-(Un)modified-Since" listed; no STS; "Supply any dummy credentials" | same | 2026-12-04 |
| O-004 | Moto server: Apache-2.0, maintained, root image | confirmed | 5.2.6 on 2026-11-23; Dockerfile `FROM python:3.13-alpine` with no `USER` | https://raw.githubusercontent.com/getmoto/moto/master/docs/docs/server_mode.rst | 2026-12-04 |
| O-005 | Moto: conditional writes, versioning, Object Lock, STS mocked | confirmed | `if if_none_match == "*" ... raise PreconditionFailed`; STS `assume_role` ("the role does not need to exist") | https://raw.githubusercontent.com/getmoto/moto/master/moto/s3/responses.py ; .../docs/docs/services/sts.rst | 2026-12-04 |
| O-006 | Moto: no authentication by default, no documented persistence | partly | "moto will never perform any authentication at all" unless configured; no persistence docs | https://raw.githubusercontent.com/getmoto/moto/master/docs/docs/iam.rst | 2026-12-04 |
| O-007 | LocalStack needs an auth token | confirmed | Repository archived; an Auth Token is "a mandatory credential required to start the LocalStack container"; free Hobby plan "for non-commercial use" | https://docs.localstack.cloud/aws/getting-started/auth-token/ ; https://raw.githubusercontent.com/localstack/localstack/main/README.md | 2026-12-04 |
| O-008 | S3Proxy: Apache-2.0, maintained; filesystem backend lacks versioning | partly | 4.3.0 on 2026-11-28; versioning "azureblob only"; conditional writes emulated per backend | https://raw.githubusercontent.com/gaul/s3proxy/master/README.md | 2026-12-04 |
| O-009 | Ceph demo container repository is deprecated | confirmed | "This `ceph-container` GitHub repository is deprecated and read-only" | https://raw.githubusercontent.com/ceph/ceph-container/main/README.md | 2026-12-04 |
| O-010 | Ceph RGW: conditional PutObject not documented | unconfirmed | Object-ops page lists `If-None-Match` only under Copy Object | https://docs.ceph.com/en/latest/radosgw/s3/objectops/ | 2026-12-04 |
| O-011 | Apache Ozone quick start is a seven-service cluster | partly | om, scm, recon, s3g and three datanodes; conditional PutObject from 2.2 per the project blog | https://ozone.apache.org/docs/quick-start/installation/docker ; https://ozone.apache.org/blog/2026/07/08/ozone-s3-conditional-request | 2026-12-04 |
| O-012 | Floci: MIT AWS emulator with S3, Object Lock and STS | partly | "No account. No auth token."; conditional writes, arm64, non-root and release date not found | https://raw.githubusercontent.com/hectorvent/floci/main/README.md | 2026-12-04 |
| O-013 | s3s-fs is experimental | confirmed | "An experimental S3 server based on file system ... DO NOT USE IT IN PRODUCTION" | https://docs.rs/crate/s3s-fs/latest | 2026-12-04 |

### Lakekeeper, DuckDB and PyIceberg

| ID | Claim | Status | Evidence | Source URL | Accessed |
|---|---|---|---|---|---|
| K-001 | S3 profile fields | confirmed | `sts-enabled` (required), `remote-signing-enabled` (default true), `flavor` (`aws` or `s3-compat`), `endpoint`, `sts-endpoint`, `path-style-access`, `sts-role-arn` ("Either one is required when `sts-enabled` is true and `flavor` is `aws`"); for `s3-compat` "A role ARN is therefore not required" | https://docs.lakekeeper.io/docs/latest/storage-s3/ | 2026-12-04 |
| K-002 | Vended credentials tested on AWS, Silo and SeaweedFS | confirmed | "Vended credentials were tested against AWS, Silo (a MinIO fork), and SeaweedFS" (summarised by the fetch tool; spot-checked by the spike agent) | same | 2026-12-04 |
| K-003 | Remote signing is safe only where the store checks every part of a signed request | confirmed | "as AWS S3 and Garage do"; "MinIO, SeaweedFS, and Ceph RGW before versions 19.2.6 and 20.2.4 or with `rgw_sigv4_insecure` enabled do not"; "Use vended credentials with these stores" | https://docs.lakekeeper.io/docs/latest/storage/ | 2026-12-04 |
| K-004 | Warehouse creation validates storage, including the scope of vended credentials | confirmed | Checks `lakekeeper-read-write` ("write, read back and delete a probe file"), `vended-credentials-issued`, `vended-credentials-read-write`, `vended-credentials-scope-enforced`; skip with `LAKEKEEPER__SKIP_STORAGE_VALIDATION=true` | https://docs.lakekeeper.io/docs/latest/storage-validation/ | 2026-12-04 |
| K-005 | Lakekeeper's own example uses Silo | confirmed | v0.15.1 minimal compose: `pgsty/silo:RELEASE.2026-09-03T13-18-01Z`, "Silo is a maintained fork of MinIO. It serves the S3 API plus the STS AssumeRole endpoint from a single process"; warehouse `flavor: s3-compat`, `sts-enabled: true`, root access key as the storage credential | https://raw.githubusercontent.com/lakekeeper/lakekeeper/v0.15.1/examples/minimal/docker-compose.yaml | 2026-12-04 |
| K-006 | Lakekeeper image user | confirmed | Final stage `FROM scratch` with no `USER`; observed `Config.User` empty (I-007). The image runs as root unless compose sets `user:` | https://raw.githubusercontent.com/lakekeeper/lakekeeper/v0.15.1/docker/full.Dockerfile | 2026-12-04 |
| K-007 | Lakekeeper health endpoint | confirmed | `.route("/health", ...)`; `healthcheck` subcommand; the example compose healthcheck runs the binary with `healthcheck` | https://raw.githubusercontent.com/lakekeeper/lakekeeper/v0.15.1/crates/lakekeeper-bin/src/main.rs | 2026-12-04 |
| K-008 | Postgres 15 or later | confirmed | "Postgres needs to be Version 15 or higher." | https://docs.lakekeeper.io/docs/latest/configuration/ | 2026-12-04 |
| K-009 | DuckDB iceberg supports vended credentials or a user secret, not remote signing | confirmed | `ACCESS_DELEGATION_MODE`: "Allowed values are `vended_credentials` and `none`"; remote signing not documented | https://duckdb.org/docs/2.0/core_extensions/iceberg/iceberg_options.html | 2026-12-04 |
| K-010 | DuckDB with a non-AWS endpoint uses an S3 secret | confirmed | `TYPE s3, ..., ENDPOINT 'seaweedfs_host:8333', URL_STYLE 'path', USE_SSL false` | https://duckdb.org/docs/2.0/core_extensions/iceberg/catalogs.html | 2026-12-04 |
| K-011 | DuckDB reads branches | unconfirmed | No branch or ref option documented; only snapshot id and timestamp | iceberg_options page | 2026-12-04 |
| K-012 | PyIceberg sends vended-credentials by default | confirmed | `ACCESS_DELEGATION_DEFAULT = "vended-credentials"`, header `X-Iceberg-Access-Delegation` | https://raw.githubusercontent.com/apache/iceberg-python/pyiceberg-0.12.0/pyiceberg/catalog/rest/__init__.py | 2026-12-04 |
| K-013 | PyIceberg remote signing needs `FsspecFileIO` | confirmed | "Remote signing is only implemented for `FsspecFileIO`"; property `s3.signer` | https://py.iceberg.apache.org/configuration/ | 2026-12-04 |
| K-014 | PyIceberg fast-forward | partly | `fast_forward_branch` appears in the docs and on `main`, not at tag 0.12.0 (see I-009); in 0.12.0 `set_current_snapshot(ref_name=...)` moves `main` "with no ancestor check" | https://raw.githubusercontent.com/apache/iceberg-python/pyiceberg-0.12.0/pyiceberg/table/update/snapshot.py | 2026-12-04 |

### AWS prices and behaviour

Price list files: S3 publication `20261129213300`, data transfer file published 2026-11-19, from `https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/`. No AWS API was called.

| ID | Claim | Status | Evidence | Source URL | Accessed |
|---|---|---|---|---|---|
| A-001 | S3 Standard storage, first 50 TB | confirmed | us-east-1 $0.023 per GB-month; ap-southeast-2 $0.025 | .../AmazonS3/20261129213300/us-east-1/index.json ; .../ap-southeast-2/index.json | 2026-12-04 |
| A-002 | PUT, COPY, POST, LIST per 1,000 | confirmed | us-east-1 $0.005; ap-southeast-2 $0.0055 | same | 2026-12-04 |
| A-003 | GET and other per 1,000 | confirmed | us-east-1 $0.0004; ap-southeast-2 $0.00044 (files give per 10,000) | same; https://aws.amazon.com/s3/pricing/ | 2026-12-04 |
| A-004 | Transfer in free; transfer out to the internet | confirmed | In: $0. Out, first 10 TB: us-east-1 $0.090 per GB, ap-southeast-2 $0.114; "100GB of data transfer out to the internet, aggregated globally, each month" free | .../AWSDataTransfer/current/region_index.json | 2026-12-04 |
| A-005 | No separate charge for versioning or Object Lock | partly | No SKU for either; extra versions are presumably ordinary storage | S3 price files | 2026-12-04 |
| A-006 | New accounts get credits, not a fixed S3 free allowance | partly | "USD $100 in credits after you create an account"; "Your free account plan ends after six months or when your credits are fully used" | https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html | 2026-12-04 |
| A-007 | STS pricing | unconfirmed | No statement found | n/a | 2026-12-04 |
| A-008 | `If-None-Match` on PutObject, CompleteMultipartUpload and CopyObject; 412 on an existing object | confirmed | "You can use the If-None-Match header with the following APIs: PutObject, CompleteMultipartUpload, CopyObject"; "412 Precondition Failed"; on versioned buckets it "only applies to the current version" | https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html | 2026-12-04 |
| A-009 | A refused conditional write is billed | confirmed | "including for failed requests" | https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-requests.html | 2026-12-04 |
| A-010 | Object Lock needs a checksum on uploads with retention | confirmed | "The Content-MD5 or x-amz-sdk-checksum-algorithm header is required for any request to upload an object with a retention period configured using Object Lock" | https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-managing.html | 2026-12-04 |
| A-011 | Locked versions cannot be deleted; compliance mode cannot be bypassed | confirmed | Permanent delete of a protected version returns "Access Denied (403 Forbidden)"; compliance mode: "The only way to delete an object ... before its retention date expires is to delete the associated AWS account" | https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html | 2026-12-04 |
| A-012 | Object Lock cannot be turned off | confirmed | "After you enable Object Lock on a bucket, you can't disable Object Lock or suspend versioning" | https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-configure.html | 2026-12-04 |
| A-013 | Latency of small requests | partly | "median latencies are often in the tens of milliseconds range" for requests under 512 KB | https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance-design-patterns.html | 2026-12-04 |
| A-014 | Default bucket quota | confirmed | "up to 10,000 general purpose buckets per AWS account" | https://docs.aws.amazon.com/AmazonS3/latest/userguide/BucketRestrictions.html | 2026-12-04 |

### GitHub Actions

| ID | Claim | Status | Evidence | Source URL | Accessed |
|---|---|---|---|---|---|
| GH-001 | Fork pull requests get no secrets | confirmed | "With the exception of GITHUB_TOKEN, secrets are not passed to the runner when a workflow is triggered from a forked repository." | https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions | 2026-12-04 |
| GH-002 | Fork pull requests get read-only tokens, so no OIDC token | partly | "The GITHUB_TOKEN has read-only permissions in pull requests from forked repositories"; write permissions become read only; OIDC "requires id-token: write". The docs never state the `id-token` case explicitly | https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax ; https://docs.github.com/en/actions/reference/security/oidc | 2026-12-04 |
| GH-003 | `pull_request_target` with pull request code is unsafe | confirmed | "Avoid using this event if you need to build or run code from the pull request." Security Lab: "a dangerous practice" | https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows ; https://securitylab.github.com/resources/github-actions-preventing-pwn-requests/ | 2026-12-04 |
| GH-004 | OIDC subjects for branches, environments and pull requests | confirmed | `repo:ORG/REPO:ref:refs/heads/BRANCH`, `...:environment:NAME`, `...:pull_request`; newer repositories use an ID-based default subject | https://docs.github.com/en/actions/reference/security/oidc | 2026-12-04 |
| GH-005 | Runner cloud and region not documented | partly | "a new virtual machine (VM) hosted by GitHub"; "multi-cloud compute pool"; standard public Linux runner has 4 CPUs, 16 GB, 14 GB SSD | https://docs.github.com/en/actions/reference/runners/github-hosted-runners | 2026-12-04 |

### Silo, MinIO images, Versity, Garage and CloudServer

| ID | Claim | Status | Evidence | Source URL | Accessed |
|---|---|---|---|---|---|
| SL-001 | Silo is AGPL-3.0-or-later, an independent fork of MinIO by Pigsty | confirmed | "Silo is AGPL-3.0-or-later, derived from minio/minio"; "not affiliated with, endorsed by, or sponsored by MinIO, Inc."; renamed from `pgsty/minio` on 2026-08-06 | https://raw.githubusercontent.com/pgsty/silo/main/README.md | 2026-12-04 |
| SL-002 | Silo's maintenance commitment | confirmed | "Releases ship typically every one to two months, and at most a quarter apart"; "If active maintenance stops for six months, we will say so publicly and archive the project" | https://silo.pgsty.com/about/manifesto/ | 2026-12-04 |
| SL-003 | Silo releases | confirmed | Eight releases from 2026-08-04 to 2026-11-12 | https://github.com/pgsty/silo/releases | 2026-12-04 |
| SL-004 | Silo maintainer count | unconfirmed | Not stated | https://silo.pgsty.com/about/manifesto/ | 2026-12-04 |
| SL-005 | Silo security policy | confirmed | "Only the current Silo release line is supported unless an advisory says otherwise"; private advisories | https://raw.githubusercontent.com/pgsty/silo/main/SECURITY.md | 2026-12-04 |
| SL-006 | Silo runs as root by default | confirmed | No `USER` in `Dockerfile.goreleaser`; observed in I-003 | https://raw.githubusercontent.com/pgsty/silo/main/Dockerfile.goreleaser | 2026-12-04 |
| SL-007 | Silo handles `If-None-Match` on PutObject and CompleteMultipartUpload | partly | Source only: both handlers set `CheckPrecondFn` when `If-None-Match` is present | https://raw.githubusercontent.com/pgsty/silo/main/cmd/object-multipart-handlers.go | 2026-12-04 |
| SL-008 | Silo keeps MinIO's versioning, Object Lock and STS code | partly | Compatibility page on locked versions; `cmd/sts-handlers.go` has `AssumeRole` | https://silo.pgsty.com/compatibility/server/ ; https://raw.githubusercontent.com/pgsty/silo/main/cmd/sts-handlers.go | 2026-12-04 |
| SL-009 | Silo health endpoint | confirmed | `/minio/health/live`; standard image bundles `curl` and `mcli` | https://silo.pigsty.io/compatibility/feature/healthcheck/index.md | 2026-12-04 |
| MC-001 | Chainguard's free MinIO image is `latest` only | confirmed | Free: `latest` and `latest-dev`; versioned tags "Contact us for access to this image" | https://images.chainguard.dev/directory/image/minio/versions | 2026-12-04 |
| MC-002 | AIStor Free licence | confirmed | "MinIO AIStor Free Tier License Agreement": "for non-commercial purposes"; "development and test purposes only"; "You may not use the Software in a production environment of any kind"; terminable "for convenience" | https://www.min.io/legal/aistor-free-agreement | 2026-12-04 |
| MC-003 | AIStor Free needs a licence file | partly | The container guide mounts `/minio.license`, requested from the pricing page | https://docs.min.io/enterprise/aistor-object-store/installation/container/install | 2026-12-04 |
| V-001 | Versity Gateway is Apache-2.0, backed by Versity Software, released monthly or faster | confirmed | v1.11.0 (2026-11-06), v1.10.0 (10-22), v1.9.0 (10-13), v1.8.0 (09-04). Corrected during the tournament: a security policy exists at `.github/SECURITY.md` (private advisories, "Latest (v1.x.x)" supported); the first read looked only at the root | https://github.com/versity/versitygw/releases ; https://raw.githubusercontent.com/versity/versitygw/main/README.md ; https://raw.githubusercontent.com/versity/versitygw/main/.github/SECURITY.md | 2026-12-04 |
| V-002 | Versity image runs as root | confirmed | "The image has no USER directive, so it runs as root unless you pass --user" | https://github.com/versity/versitygw/wiki/Docker | 2026-12-04 |
| V-003 | Versity conditional writes on posix | partly | Source: `PutObject` and `CompleteMultipartUpload` call `checkPutPreconditions`; it returns `ErrNotImplemented` when the object-lock mode is `none` (default `flock`) | https://raw.githubusercontent.com/versity/versitygw/main/backend/posix/posix.go | 2026-12-04 |
| V-004 | Versity versioning on posix needs `--versioning-dir` | confirmed | "specify the directory to store all non-current object versions with the `--versioning-dir` option"; without it, `VersioningNotConfigured` | https://github.com/versity/versitygw/wiki/POSIX-versioning | 2026-12-04 |
| V-005 | Versity Object Lock | partly | Source has `PutObjectLockConfiguration`, retention, legal hold and bypass handling; no wiki text | posix.go | 2026-12-04 |
| V-006 | Versity has no STS AssumeRole | confirmed | "Only AssumeRoleWithWebIdentity and GetCallerIdentity are implemented on STS"; "there is no way to trade long-term credentials for a session" | https://github.com/versity/versitygw/wiki/Incompatibilities-With-AWS-S3 | 2026-12-04 |
| G-001 | Garage is AGPL-3.0, by the non-profit Deuxfleurs | confirmed | "released under the terms of the AGPLv3" | https://github.com/deuxfleurs-org/garage | 2026-12-04 |
| G-002 | Garage single-node start | confirmed | `/garage server --single-node --default-bucket` with `GARAGE_DEFAULT_ACCESS_KEY`, `GARAGE_DEFAULT_SECRET_KEY`, `GARAGE_DEFAULT_BUCKET` | https://garagehq.deuxfleurs.fr/documentation/quick-start/ | 2026-12-04 |
| G-003 | Garage conditional PutObject | unconfirmed | Not on the compatibility page; no `If-None-Match` handling in `put.rs` or `multipart.rs` (only `get.rs`); likely absent | https://raw.githubusercontent.com/deuxfleurs-org/garage/main-v2/src/api/s3/get.rs | 2026-12-04 |
| G-004 | Garage has no versioning, Object Lock or STS | confirmed | "Garage does not (yet) support object versioning"; object lock endpoints "Missing"; STS not mentioned; "signature v4" and path style implemented | https://garagehq.deuxfleurs.fr/documentation/reference-manual/s3-compatibility/ | 2026-12-04 |
| G-005 | Garage image has no shell | confirmed | "does not contain a shell" | https://garagehq.deuxfleurs.fr/documentation/cookbook/real-world/ | 2026-12-04 |
| Z-001 | CloudServer is Apache-2.0, backed by Scality, released often | confirmed | Several releases on 2026-12-02 | https://github.com/scality/cloudserver/releases | 2026-12-04 |
| Z-002 | CloudServer runs as root; Docker Hub image stale | confirmed | 9.6 Dockerfile has no `USER`; `zenko/cloudserver` "Updated almost 4 years ago" | https://raw.githubusercontent.com/scality/cloudserver/development/9.6/Dockerfile ; https://hub.docker.com/r/zenko/cloudserver | 2026-12-04 |
| Z-003 | CloudServer conditional writes and STS | unconfirmed | No `If-None-Match` handling found in the put or complete handlers; STS through an external Vault component | https://raw.githubusercontent.com/scality/cloudserver/development/9.6/lib/api/objectPut.js | 2026-12-04 |

## Paper round

Against the S6 charter's paper gates: G1 licence and no account, G2 maintained upstream, G3 public multi-arch image pinned by digest, G4 non-root, G5 single container, and documented absence of conditional `PutObject` (G8), persistence (G11) or versioning (G12). Written before any tournament run.

| Candidate | Result | Reason (claim IDs) |
|---|---|---|
| MinIO community | Dropped | G2 and G3: archived 2026-04-25, source-only (earlier record C-002, C-003) |
| Chainguard MinIO | Dropped | G2: a rebuild of archived upstream code; only `latest` is free, so a pinned digest is never a named release (MC-001). Silo carries the same code with maintained fixes |
| MinIO AIStor Free | Dropped | G1: proprietary licence, non-commercial, development only, needs a licence file (MC-002, MC-003) |
| Zenko CloudServer | Dropped | G3: images are amd64 only (I-006); root by default and conditional writes unconfirmed (Z-002, Z-003) |
| Ceph RGW | Dropped | G3 and G5: the single-container demo repository is deprecated; no maintained single-container image found (O-009) |
| Apache Ozone | Dropped | G5: the documented quick start is seven services (O-011) |
| LocalStack | Dropped | G1: needs an auth token (O-007) |
| Garage | Dropped | G12: "Garage does not (yet) support object versioning" (G-004); conditional `PutObject` also likely absent (G-003). Its one distinction, being safe for remote signing (K-003), cannot satisfy G10, because DuckDB cannot use remote signing (K-009) |
| Adobe S3Mock | Dropped | G11: "reusing persisted data across restarts is not officially supported" (O-002) |
| S3Proxy | Dropped | G12: versioning on the azureblob backend only, none on the filesystem backend (O-008) |
| s3s-fs | Dropped | G2 in spirit: "experimental", "DO NOT USE IT IN PRODUCTION" (O-013) |
| SeaweedFS, RustFS, Silo, Versity Gateway, Moto server, Floci | Survive the paper gates | Six survivors, more than four, so the expected scores below decide |

**Expected scores** (rubric of the charter applied to the documentation; 0 when the documentation offers no way to meet a gate). Points per criterion in the order credential, conditional parity, versioning beyond the gate, Object Lock, offline, maintenance, setup, peak memory, speed, cost, licence; unknowns scored at the middle level.

| Candidate | Expected | Points | Basis |
|---|---|---|---|
| SeaweedFS | 85 | 10, 8, 3, 4, 15, 15, 6, 6, 3, 5, 10 | STS and Lakekeeper vending documented (S-012, K-002); conditional writes on PUT and Complete (S-007); weekly releases, security policy (S-002, S-004); an IAM config may be needed for STS |
| RustFS | 84 | 7, 8, 3, 4, 15, 15, 8, 6, 3, 5, 10 | STS with caller-inherited policies may fail Lakekeeper's scope check (R-009, K-004); company-backed, frequent releases (R-002, R-003); non-root by default (R-005) |
| Silo | 78 | 10, 8, 3, 5, 15, 9, 8, 6, 3, 5, 6 | Lakekeeper's example store, vending tested (K-002, K-005); AGPL (SL-001); maintainer count unknown (SL-004); root by default (SL-006) |
| Versity Gateway | 77 | 4, 8, 3, 3, 15, 9, 8, 8, 4, 5, 10 | No STS AssumeRole, static keys only (V-006); no security policy found at the time (V-001, since corrected; the expected score is left as written before the runs); root by default (V-002) |
| Floci | about 65 | 4, 5, 3, 3, 15, 3, 8, 6, 3, 5, 10 | MIT, persistence modes documented; conditional writes, release history, arm64 and non-root unconfirmed (O-012) |
| Moto server | 0 | | No documented way to meet G11: state lives in the server process and the reset API removes "all state that was kept" (https://raw.githubusercontent.com/getmoto/moto/master/docs/docs/server_mode.rst, read 2026-12-04); authentication is off by default (O-006) |

**Runners:** SeaweedFS, RustFS, Silo and Versity Gateway.

## Answers to the earlier record's open questions

1. **Lakekeeper image.** It runs as root unless compose sets `user:` (I-007, K-006). It has a `/health` endpoint and a `healthcheck` subcommand for a distroless healthcheck (K-007). The tournament runs it as uid 65532.
2. **SeaweedFS image.** Index digest, arm64 and non-root behaviour in I-001 and S-005.
3. **Lakekeeper storage per store.** Lakekeeper names AWS, Silo and SeaweedFS as tested for vended credentials (K-002), and AWS and Garage as safe for remote signing (K-003). RustFS, Versity and Garage are not named for vended credentials. Behaviour is in the S6 results.
4. **STS per store.** SeaweedFS: AssumeRole on the S3 port, on by default (S-012). RustFS: AssumeRole, policies inherited from the caller (R-009). Silo: MinIO's AssumeRole handler (SL-008). Versity: no AssumeRole (V-006). Garage: none (G-004).

## Design-impacting findings

| ID | Finding | Affects | Follow-up |
|---|---|---|---|
| I-009, K-014 | PyIceberg 0.12.0 has no `fast_forward_branch`; `set_current_snapshot(ref_name=...)` moves `main` with no ancestor check | DESIGN 4 ("Branch writes and `fast_forward_branch`"), ADR 0004 known limits, spike S2 | S2 asserts ancestry itself before moving `main`, or pins a PyIceberg release that has the method; DESIGN 4 wording corrected when ADR 0034 or S2's ADR is accepted |
| K-009 | DuckDB supports vended credentials or a user secret, never remote signing | ADR 0004 credential mode | With a store that has no STS, DuckDB needs static keys; recorded in ADR 0034 |
| K-004 | Lakekeeper checks that vended credentials are scoped to the table | ADR 0004, M0.12 | A store's STS must enforce session policies for warehouse creation to pass with `sts-enabled` |
| I-007, K-006 | The Lakekeeper image runs as root by default | M0.12 compose, rule 12 | M0.12 sets `user: "65532:65532"` |
| A-010 | AWS refuses an upload to an Object Lock bucket without a checksum | M1.4 landing writer | `k2e land` sends a checksum; checked against a store that enforces it, or against real S3 |
| GH-001, GH-002 | Fork pull requests get no secrets and no OIDC token | Real-S3-only option, DESIGN 12.4 | Real S3 cannot serve integration tests or `make e2e` on fork pull requests |

## Spot checks

The spike agent re-read these sources itself on 2026-12-04: K-001, K-002 and K-003 (Lakekeeper storage pages, fetched first-hand); A-008 (AWS conditional writes page: the three APIs, "412 Precondition Failed", and the versioned-bucket rule, verbatim); S-007 (SeaweedFS wiki: "`*` matches only when the object does **not** exist (compare-and-create)" and CompleteMultipartUpload listed); V-006 (Versity wiki: "Only AssumeRoleWithWebIdentity and GetCallerIdentity are implemented on STS"); I-001 to I-009 (observed directly). All hold as recorded.

## Not checked

- STS pricing (A-007); an explicit "no charge" statement for versioning and Object Lock (A-005).
- Garage, Silo, Versity and RustFS conditional-write prose documentation: the tournament tests behaviour instead.
- Arm64 behaviour at run time: only the registry's platform list was read; every tournament run was on amd64.
- Memory figures from any vendor: measured in the tournament instead.
- Whether an anonymous `docker pull` of LocalStack still works (it needs a token to start either way).
