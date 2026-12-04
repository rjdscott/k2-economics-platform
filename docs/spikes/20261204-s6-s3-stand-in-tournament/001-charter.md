# Spike: which object store should the local stack and CI use, or none (real S3 only)?

- Date: 2026-12-04
- Practice: spike
- Status: Pass (every runner passes every gate; see [002-results.md](002-results.md))
- Author: lead session; agents used: Opus (spike agent: charter, harness, runs, results, ADR 0034 draft), Sonnet (four documentation research topics), Opus (independent charter review)
- Links: owner decision O37 and lead ruling 2 ([005-owner-decisions-wave-1-review.md](../../plans/20261204-v1-implementation-plan/005-owner-decisions-wave-1-review.md)); research [20261204-s6-s3-stand-in-candidates](../../research/20261204-s6-s3-stand-in-candidates/001-findings.md) (this spike's paper round) and the earlier [20261204-s3-stand-in-image](../../research/20261204-s3-stand-in-image/001-findings.md); result ADR 0034 (Proposed until OT8); feeds M0.12 and spike S1 ([M0 plan](../../plans/20261204-m0-foundations-and-spikes/001-plan.md)); DESIGN.md sections 1.3, 4, 6.1, 7.3, 8.2, 11.4, 11.5, 12.3, 12.4, 13 and 14; ADRs 0004, 0008, 0012, 0017, 0027; code in `spikes/20261204-s6-s3-stand-in-tournament/`

## Question and hypothesis

- Question: which S3-compatible object store should the local compose stack (`make up`), the integration tests (testcontainers, DESIGN 12.3) and CI use? Or should there be no local store, with real AWS S3 everywhere?
- Hypothesis: at least one maintained store passes every must-have below. Whether it outscores real S3 only is open: real S3 is the production store with full fidelity and nothing to run, but it needs a network and credentials.

The MinIO community image the design assumes is archived and source-only (earlier research, C-002 and C-003), so the choice is open. The owner asked for a tournament, not a documentation answer (O37).

## What the design needs from the store

Derived from the design, not from any candidate. A must-have is a gate: one confirmed failure drops the candidate. A nice-to-have is scored.

**Must-haves (gates)**

| ID | Requirement | Where the design needs it |
|---|---|---|
| G1 | An OSI-approved open-source licence; runs with no account, licence key or registration | Public repository (ADR 0027): any contributor runs `make up` |
| G2 | The upstream source is maintained: not archived, and a release on or after 2026-06-04 (six months) | Rule 12: patched, pinned images |
| G3 | The pinned `repo@sha256:` reference is a multi-platform index with `linux/amd64` and `linux/arm64`, on a public registry, pulled with no account | Rule 12; `image-check` (DESIGN 12.4); GitHub runners are amd64 and contributors to a public repository (ADR 0027) use arm64 laptops, where amd64 images run only under emulation |
| G4 | No store process runs as uid 0, with the image default or a compose `user:` | Rule 12; M0.12 `test_core_stack_healthy` |
| G5 | One container for a single node (a one-shot init container is allowed); answers a signed S3 `ListBuckets` within 60 seconds of `up -d`, images already pulled | Compose core profile (DESIGN 13); testcontainers start a store per test session (DESIGN 12.3) |
| G6 | The store-dependent part of the Iceberg write path through Lakekeeper: a warehouse on the store, a namespace, a table, appends, and a data file over 16 MiB | ADR 0004; DESIGN 6.1 |
| G7 | DuckDB (iceberg extension) reads the table through the Lakekeeper REST catalog and gets exactly the expected rows, at the current snapshot and at the first snapshot by id | ADR 0004; DESIGN 8.2 step 4 |
| G8 | Conditional put: `PutObject` with `If-None-Match: *` succeeds once; a second one with other bytes is refused with HTTP 412 `PreconditionFailed`, and the object keeps its first bytes; on a plain bucket and on a versioned bucket | DESIGN 6.1 and 7.3 step 1; ADR 0017; PLAN M1.4 ("a manifest overwrite is refused", on a versioned bucket) |
| G9 | Multipart upload of an object in three parts; the read-back is byte-identical | Iceberg data files; large landing payloads (about 230 MB a day for Labour Force, lead ruling 1) |
| G10 | At least one credential mode (vended credentials, remote signing, or static keys in the clients) works for both PyIceberg and DuckDB through Lakekeeper | ADR 0004 |
| G11 | Data survives `docker compose down` and `up` with the named volume kept | `make down` and `make up` (DESIGN 13) |
| G12 | Versioning: enable it on a bucket; two puts give two versions in `ListObjectVersions`; `GetObject` by the first version id returns its bytes; a delete leaves a delete marker; deleting the marker restores the latest version | PLAN M1.4 (tests "on MinIO with versioning and Object Lock"), M1.9 ("a deleted or overwritten object ... is recovered from its prior version"), the landing restore runbook (DESIGN 11.4), exercised on the local stack; ADR 0017 restore drill |
| G13 | DuckDB writes Parquet larger than one part to the store with `COPY ... TO 's3://...'` and reads it back through a glob; PyArrow reads the same file | dbt-duckdb writes staging Parquet (DESIGN 6.1); `k2e publish` reads it |
| G14 | `ListObjectsV2` with a prefix returns all of more than 1,000 keys through pagination, and no key outside the prefix | Fetch-log month prefixes for `k2e land --due` and `k2e landing verify` (M1.5); rebuild |
| G15 | `DeleteObject` and a batch `DeleteObjects` remove their keys | `k2e maintain` staging and orphan clean-up, metadata clean-up after commit (DESIGN 11.5) |
| G16 | The store's peak memory during the full run stays under 1 GiB | The core and `airflow` profiles share a 4 GB peak budget (DESIGN 1.3 and 13; spike S4) with Postgres, Lakekeeper, the API, the web server and three Airflow services; a quarter of it is the most the store can take |

**Nice-to-haves (scored), decided from the design**

- **Object Lock.** The production landing bucket uses Object Lock in governance mode with a default retention (ADR 0017), set by Terraform; no runtime role can delete. `k2e` never calls an Object Lock API, so locally Object Lock tests the store, not our code. One parity point matters: AWS requires `Content-MD5` or a checksum header on an upload to a bucket with retention (research A-010), so a store that enforces it catches a client that omits it. A winner without Object Lock means PLAN M1.4's test text changes, with the owner's approval.
- **Vended credentials (STS).** ADR 0004 does not fix the credential mode. On AWS the natural mode is vended credentials through STS, and DuckDB supports only vended credentials or its own S3 secret, never remote signing (research K-009). Lakekeeper documents remote signing as unsafe on MinIO, SeaweedFS and older Ceph (K-003). A store with working STS lets local clients run with no S3 keys of their own, as they would on AWS.
- **Conditional `CompleteMultipartUpload`.** AWS honours `If-None-Match` on it (A-008); a large landing payload sent in parts needs it to stay write-once.
- Peak memory below the gate, cold start, maintenance health, setup and upkeep effort, licence.

**Not needs.** Branch creation and fast-forward are catalog operations, Lakekeeper's and PyIceberg's, not the store's, and spike S2 owns them. They run here and are recorded as INFO for S2 and S1, never as a gate.

## Options

**Long list.** SeaweedFS, RustFS, Garage, Silo (a maintained MinIO fork; Lakekeeper's own example uses it, research K-005), the Chainguard MinIO image, MinIO AIStor Free, Versity S3 Gateway, Zenko CloudServer, Ceph RGW in one container, the Apache Ozone S3 gateway, Adobe S3Mock, LocalStack, Moto server, S3Proxy, and any other maintained store the research finds.

**Paper round.** The research record gives each long-list candidate its licence, maintenance, image, user, platforms and documented S3 features, with source URLs and access dates. A candidate is dropped on paper only for a documented failure of G1 to G5, G8, G11 or G12, with the source quoted. If more than four survive, the four with the highest expected scores run. An expected score is the rubric applied to the documentation, and it is 0 when the documentation offers no way to meet a gate; the expected scores are written in the research record before any run. If fewer than three survive, every survivor runs and the record says so.

**Option R, real AWS S3 only, on paper.** No AWS call and no AWS resource. Scored on the rubric below, now, before any run, and assessed per use case in the results: unit and property tests; testcontainers integration tests; `make up` and `make e2e` on a laptop; CI on pull requests from branches of this repository; CI on pull requests from forks; CI on `main`; the M1.9 restore drill and M4.9 replay. The assessment names every rule, ADR and DESIGN section that real S3 only would need amended.

**Option H, hybrid, on paper.** A local stand-in for development, integration tests and `make e2e`, plus a small real-S3 conformance suite (conditional put, the Object Lock checksum rule, versioned restore, STS) against AWS. Two variants are assessed: a CI job on `main` with its own OIDC role, and the existing owner-credential path `make test-private` run at gates. Not scored; recommended in addition to the winner if the winner misses a parity point production relies on. Either variant touches AWS, so it needs the owner's approval ("Ask before").

## Test stack

A base compose file `D/compose.base.yaml` (Postgres 16, a Lakekeeper `migrate` step, Lakekeeper 0.15.1) is shared by every candidate, and an overlay `D/candidates/<c>/compose.yaml` adds the store and, if it needs one, a one-shot init container. Every image is pinned by digest. The shared test script `D/run.py` runs, unchanged, in a pinned `uv` runner container on the stack's network, so Lakekeeper and the clients reach the store under the same host name. `D/tournament.sh <c>` drives one candidate from the host; `D/coldstart.py` measures cold start from the host. `D` is `spikes/20261204-s6-s3-stand-in-tournament`.

```mermaid
flowchart LR
  DRV["tournament.sh on the host<br/>compose up and down, docker stats each second, docker top, docker inspect"]
  COLD["coldstart.py on the host<br/>signed ListBuckets every 0.2 s"]
  subgraph NET["compose network of one candidate"]
    RUN["runner container<br/>run.py: PyIceberg, DuckDB, boto3"]
    MIG["Lakekeeper migrate step"]
    LK["Lakekeeper 0.15.1<br/>Iceberg REST catalog"]
    PG[("Postgres 16<br/>lakekeeper database")]
    ST[("Candidate store<br/>S3 API, STS if offered")]
    INIT["init container, if needed"]
  end
  DRV -->|"up, down, measure"| NET
  DRV -->|"docker run on the network"| RUN
  COLD -->|"published port, cold-start project only"| ST
  MIG --> PG
  RUN -->|"management API: bootstrap, warehouses"| LK
  RUN -->|"REST catalog: tables, branches"| LK
  RUN -->|"data files, conditional put, multipart, versions, lists, deletes"| ST
  LK --- PG
  LK -->|"metadata files, STS AssumeRole"| ST
  INIT --> ST
```

Versions: PyIceberg 0.12.0 with its default PyArrow FileIO (fsspec FileIO only for remote signing, which PyIceberg supports only there, research K-013), DuckDB 2.0.1 with its iceberg extension, Lakekeeper 0.15.1 and Postgres 16 (DESIGN 4), Python 3.12, boto3 1.44.18 (current on 2026-12-04) with its default checksum settings, all pinned in `run.py`'s inline metadata and `run.py.lock`. `run.py` prints them and its own SHA-256.

## Timebox

Start 2026-12-04, end 2026-12-06 (2 days).

## Exit criteria

Written before any code. Commands run from the repository root. `tournament.sh <c>` pre-pulls the images, runs T1 to T16 for candidate `<c>`, prints one `PASS`, `FAIL` or `INFO` line per check with the exact error text on a failure, writes `D/results/<c>/`, removes the candidate's containers and volumes, and exits 0 only if every gate check passed. A gate failure is re-run once and recorded as confirmed or flaky. The result files record versions, image digests, `run.py`'s SHA-256 and the time of each check.

| ID | Check | Gate | Command | Expected result |
|---|---|---|---|---|
| E1 | Paper round | G1 to G5, G8, G11, G12 | Read `docs/research/20261204-s6-s3-stand-in-candidates/001-findings.md` | Every long-list candidate is kept or dropped with a source URL and access date; the runners are listed |
| T1 | Stack up, pinned | G5 | `D/tournament.sh <c>`: `docker compose up -d --wait`; `grep` every `image:` line | Every service healthy within 120 seconds (recorded); every `image:` carries `@sha256:` |
| T2 | Non-root and platforms | G3, G4 | Same: `docker top <ctr> -o pid,uid,args` for the store and Lakekeeper; `docker inspect` `.Config.User`; `docker buildx imagetools inspect <repo@sha256:>`; `docker info` rootless flag | No process with uid 0 in the store or Lakekeeper; Docker is not rootless; the pinned reference is an index listing `linux/amd64` and `linux/arm64` |
| T3 | Warehouse | G6 | Same; `run.py` | `POST /management/v1/bootstrap` returns 2xx (or "already bootstrapped" on a re-run); `POST /management/v1/warehouse` returns 201 for the static-key warehouse and it is listed by `GET /management/v1/warehouse` |
| T4 | PyIceberg writes, static keys | G6 | Same; `run.py` | Namespace and table (`string`, `date`, `decimal(38,12)` columns) created; an append of 3 rows; an append of 2 rows; an append of incompressible data whose largest data file in `table.inspect.files()` has `file_size_in_bytes` over 16 MiB. INFO: whether that file was sent in parts is not observable and is not claimed |
| T5 | DuckDB read, static keys | G7 | Same; `run.py` | The current snapshot reads exactly the 5 small rows, sorted and compared value by value, plus the large append's row count; the first snapshot, read by id, reads exactly the first 3 rows |
| T6 | Branch and fast-forward | INFO | Same; `run.py` | Recorded for S2: branch `audit` created at the current snapshot; an append to `audit` leaves `main` unchanged; after a reload from the catalog the audit snapshot's parent is `main`'s snapshot; `set_current_snapshot(ref_name="audit")` (PyIceberg 0.12.0 has no fast-forward method, research I-009) moves `main`; after a reload `main` equals the audit snapshot; DuckDB reads 2 more rows |
| T7 | Conditional put | G8 | Same; `run.py` with boto3 defaults | On a plain bucket and on a versioned bucket, each with a fresh key: `head_object` returns 404; `put_object(IfNoneMatch="*")` returns 200; a second with other bytes raises `ClientError` with HTTP status 412 and code `PreconditionFailed`; `get_object` returns the first bytes. Scored, not gated: the same on an Object Lock bucket, and `complete_multipart_upload(IfNoneMatch="*")` onto an existing key refused with 412 |
| T8 | Multipart | G9 | Same; boto3 `create_multipart_upload`, three `upload_part` calls of 8, 8 and 5 MiB, `complete_multipart_upload` | The read-back SHA-256 equals the upload's. INFO: the ETag |
| T9 | Versioning | G12 | Same | Every G12 step passes on a fresh bucket and key |
| T10 | Object Lock | scored | Same | Per step: bucket created with Object Lock; default retention GOVERNANCE 1 day set and read back; a put with a checksum succeeds and `get_object_retention` reports GOVERNANCE; a put sent with `request_checksum_calculation="when_required"`, an event hook asserting no `Content-MD5` or `x-amz-checksum-*` header left the client, is refused as on AWS, or accepted; a version delete without bypass is refused; with `BypassGovernanceRetention` it succeeds |
| T11 | Credential modes | G10 | Same; one warehouse per mode | For vended credentials (`sts-enabled` true, remote signing off), remote signing (`sts-enabled` false, remote signing on) and static keys (both off, clients bring the store's root keys): warehouse creation, a PyIceberg create and append, and a DuckDB read, each pass or fail with the error. In the vended and remote modes the runner environment has no S3 keys, DuckDB has no user S3 secret, and the table's FileIO properties hold `s3.session-token` (vended) or a signer URI (remote). PyIceberg uses fsspec FileIO in the remote mode |
| T12 | DuckDB staging write | G13 | Same; DuckDB with an S3 secret for the store | `COPY` of incompressible rows to `s3://<bucket>/staging/run1/part-0.parquet`, over 16 MiB, returns; `read_parquet('s3://<bucket>/staging/run1/*.parquet')` returns the same row count and checksum; PyArrow reads the same file with the same row count |
| T13 | List and delete | G14, G15 | Same; boto3 | 1,050 keys under `fetch/2026/12/` and 5 under `fetch/2026/11/`: paginated `list_objects_v2(Prefix="fetch/2026/12/")` returns exactly the 1,050; `delete_object` removes one key; `delete_objects` of 500 keys reports 500 deleted and a fresh listing shows 549 |
| T14 | Cold start | G5 | `D/coldstart.py <c>`: store service alone, fresh volume, images pulled, three runs | Each run: seconds from `up -d` to the first successful signed `ListBuckets`, polled every 0.2 seconds with the same probe for every candidate. The median is recorded; every run is under 60 seconds |
| T15 | Memory and image size | G16 | `tournament.sh`: `docker stats --no-stream` every second from the first check to the last; idle reading 30 seconds after a fresh start, before any check; `docker image inspect` | Store peak during the run under 1024 MiB; store idle, stack peak and the uncompressed amd64 image size recorded |
| T16 | Persistence | G11 | `tournament.sh`: `docker compose down` without `-v`, `up -d --wait`, `run.py --verify` in a new runner container | Container ids changed; `docker inspect` shows the named volume mounted at the store's data directory; DuckDB reads the same rows as T5 (and T6's rows if T6 passed); the T7 objects keep their first bytes; the T9 versions are still listed; the T12 Parquet reads back |
| E2 | One script, unchanged | | `jq -r .run_py_sha256 D/results/*/run.json \| sort -u` | One hash for every candidate |
| E3 | Clean-up | | `docker ps -a --filter name=s6- -q; docker volume ls --filter name=s6- -q` after the last run | No output |

A store that fails a gate check still runs every other check, so its record is complete.

**Attribution.** A check that fails on every candidate with the same error is classed as a catalog, client or harness failure: it is reported to S1 or S2 and counts against no store.

**Spike outcome.** The spike passes when E1, E2 and E3 hold, every runner has a complete result for T1 to T16, and the decision rule below has been applied, whatever any candidate scores. It fails if the timebox ends first.

## Scoring rubric

Each criterion is scored 0 to 5 from the evidence; the weighted score is the sum of weight × score / 5. Where bands are given, the lowest band whose bound is met applies. Only candidates that pass every gate are ranked.

| Criterion | Weight | Levels |
|---|---|---|
| Credential mode | 10 | 5: vended credentials through STS work end to end for PyIceberg and DuckDB. 3: remote signing works for PyIceberg and the store is one Lakekeeper calls safe for it (K-003). 2: static keys in the clients only. 1: remote signing only, on a store Lakekeeper calls unsafe |
| Conditional-write parity | 10 | 5: T7 passes on all three bucket kinds and on `CompleteMultipartUpload`. 4: all but one of those. 3: plain and versioned buckets only |
| Versioning beyond the gate | 5 | 5: `ListObjectVersions` also reports the delete marker, and `If-None-Match` succeeds over a delete marker as on AWS (A-008). 3: one of the two. 1: neither |
| Object Lock | 5 | 5: every T10 step passes and the no-checksum put is refused as on AWS. 4: every step but the no-checksum put is refused. 2: some steps. 0: none |
| Offline development and fork pull requests | 15 | 5: every use case works with no network and no credentials. 1: works only online, only for pull requests from this repository's branches and `main`. 0: none |
| Maintenance and project health | 15 | 5: at least 6 releases in the last 6 months, a security policy, and a backing organisation or at least 3 people committing in the last 90 days. 3: a release at least every two months and a security policy. 1: less. Counted from the GitHub API on 2026-12-04 |
| Setup and upkeep effort | 10 | Start at 5, one point off for each of: an init container or bootstrap step beyond `CreateBucket`; a config file; a `user:` override that needs volume ownership work; no healthcheck tool in the image; credential vending needs roles, users or policies set up. Option R is scored from its own list below |
| Peak memory | 10 | Store peak during the run: 5 up to 128 MiB; 4 up to 256; 3 up to 512; 2 up to 768; 1 up to 1024 |
| Speed | 5 | Cold-start median: 5 up to 3 seconds; 4 up to 6; 3 up to 12; 2 up to 30; 1 up to 60. One point off if `run.py`'s wall time is more than twice the fastest candidate's |
| Cost | 5 | Money only, per month for development and CI: 5 nothing; 4 under $5; 3 under $25; 2 under $100; 1 more |
| Licence | 10 for local candidates, not applicable to option R | 5: Apache-2.0, MIT or BSD. 3: AGPL-3.0, used unmodified as a separate container. 0: not OSI-approved |

Weights total 100. Option R's total is scored out of 90 (licence not applicable) and rescaled to 100.

**Option R, scored now, before any run.**

| Criterion | Score | Why |
|---|---|---|
| Credential mode | 5 | Native STS; Lakekeeper vends on AWS |
| Conditional-write parity | 5 | AWS is the reference (A-008) |
| Versioning beyond the gate | 5 | Reference |
| Object Lock | 5 | Reference, including the checksum rule (A-010) |
| Offline development and fork pull requests | 1 | Fork pull requests get no secrets and no OIDC token (GH-001, GH-002); offline development is impossible; pull requests from this repository's branches and `main` can use OIDC |
| Maintenance and project health | 5 | Nothing to patch |
| Setup and upkeep effort | 1 | An AWS account and billing; an OIDC role for CI with trust beyond `main` (DESIGN 14 trusts `main` only) and its upkeep; test isolation per run (prefix or bucket), clean-up code and a lifecycle rule; locked test objects need a governance bypass to clean up (A-011); agents need AWS credentials, which the CLAUDE.md "Ask before" item and the M0.3b deny rules forbid today; cost alarms |
| Peak memory | 5 | Nothing runs locally |
| Speed | 2 | No cold start, but each request costs tens of milliseconds (A-013) against a local store; a run of thousands of requests adds minutes |
| Cost | 2 | Estimate, ap-southeast-2 prices (A-001 to A-004): 700 runs a month (CI and one developer), each 4,000 writes, 20,000 reads and 0.2 GB read out: 2.8M writes $15.40, 14M reads $6.16, 140 GB out less 100 GB free $4.56; about $26 a month. The low case (300 runs, a quarter of the requests) is about $2; the high case (1,000 runs, 2.5 times the requests) about $110. Scored from the middle case |
| Licence | not applicable | |
| **Total** | **64 of 90, 71 of 100** | 10 + 10 + 5 + 5 + 3 + 15 + 2 + 10 + 2 + 2 |

**Decision rule, fixed before the runs.**

1. Recommend the highest-scoring local candidate that passes every gate, for compose, testcontainers and CI. Between local candidates within 5 points, prefer working vended credentials, then the permissive licence. The record lists every PLAN or DESIGN change the winner needs because it lacks a nice-to-have.
2. The runner-up is the next one that passes every gate.
3. Recommend option R if it outscores the best local candidate that passes every gate. The recommendation then lists the amendments it needs: DESIGN 12.3 ("Tests never hit the network") and 12.4, CLAUDE.md "Ask before" for AWS cost on every agent test run, the M0.3b deny rules, OIDC trust beyond `main` (DESIGN 14), ADR 0012 (which rejected AWS from day one), ADR 0017's local sync and ADR 0004's "MinIO locally".
4. If no shortlisted candidate passes every gate, the spike does not default to option R. It puts the least-bad options to the owner: the candidates with the fewest gate failures and the mitigation for each, option R with its amendments, and option H.
5. Recommend option H in addition if the winner misses a parity point production relies on: the no-checksum refusal on an Object Lock bucket, or conditional `CompleteMultipartUpload`.
6. If every candidate has a serious flaw, the results say so plainly, whatever the scores.

## Out of scope

- Partition spec, sort order, `k2e.*` summary properties and time travel by timestamp (S1); a fast-forward after `main` moved first, ref removal, and whether Lakekeeper ref operations are complete (S2); dbt (S3); Airflow memory (S4).
- Clients running from the host against a published port, as `k2e` and testcontainers do, where the host and the network see the store under different endpoints. That is store-independent and belongs to M0.12 and S1.
- The M0.12 compose file, healthchecks, `Makefile` targets and the integration test. This spike's compose files are throwaway.
- Any AWS call or resource. Options R and H are assessed on paper.
- Runs on arm64 hardware: only the registry's platform list is checked.
- Benchmarks beyond cold start, memory, image size and the script's wall time; multi-node, erasure coding, TLS, encryption at rest; IAM policy fidelity beyond what credential vending needs.
- Building images. Only published images are pulled.

## Recorded with the result

- Versions of Python, uv, PyIceberg, PyArrow, DuckDB and its iceberg extension, boto3 and its checksum defaults, Lakekeeper, Postgres and each store; every image digest and its platform list.
- Host CPU model and count, memory, Docker version, cgroup version and whether Docker is rootless. Timings are local.
- Wall time per check.

## Review

An independent Opus agent reviewed the first draft: 2 blockers, 9 majors, 13 minors, verdict "ready after fixes". Changes made:

- Branch and fast-forward are INFO for S2, with an attribution rule for failures common to every candidate (B1).
- Option R is scored now, row by row; licence is not applicable to it; the account requirement counts once; setup and upkeep effort replaces operational simplicity; the hypothesis no longer presumes the result (B2).
- Versioning is a gate, from PLAN M1.4, M1.9 and the landing restore runbook (M1); T16 checks versions only after T9.
- DuckDB staging writes, paginated listing and deletes are gates (M3).
- Peak memory is sampled every second and gated at a quarter of the 4 GB budget (M4).
- The conditional put asserts status and code, a 404 first, and runs on plain and versioned buckets (M5).
- The no-checksum put is proved by a hook (M6).
- Credential modes are proved by the FileIO properties and the absence of keys, and are scored on observable facts (M7).
- Cold start uses one probe for every candidate (M8).
- Multipart is driven part by part, and the large data file is measured (M9).
- Option R is assessed per use case with its amendments (M10).
- Minor fixes: the pinned reference is inspected, a rootless check is added, persistence proof is added, the fast-forward ancestry is asserted, T4 and T5 run with static keys for every candidate, decision-rule gaps are closed, a spike outcome is defined, paper-round cuts are written down, T3 statuses are given, rubric levels are counted, an option H variant through `make test-private` is added, and the migrate step and the endpoint limit are in the diagram and scope.

## Results

Recorded in [002-results.md](002-results.md).
