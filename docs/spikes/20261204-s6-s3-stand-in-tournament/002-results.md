# Spike results: which object store should the local stack and CI use, or none (real S3 only)?

- Date: 2026-12-04
- Practice: spike
- Status: Pass
- Author: lead session; agents used: Opus (spike agent: harness, runs, results, ADR 0034 draft)
- Links: charter [001-charter.md](001-charter.md); research [20261204-s6-s3-stand-in-candidates](../../research/20261204-s6-s3-stand-in-candidates/001-findings.md); result [ADR 0034](../../adr/0034-local-object-store.md) (Proposed until OT8); owner decision O37; code in `spikes/20261204-s6-s3-stand-in-tournament/`; independent re-run of RustFS and Silo in the [wave 2 review](../../reviews/20261204-m0-wave-2/001-review.md)

## Answer

All four stores that reached the tournament (SeaweedFS, RustFS, Silo and Versity S3 Gateway) passed every gate. Real S3 only scores 71 of 100 against 90 to 99 for them, mainly because fork pull requests and offline work cannot reach it.

**Recommendation: RustFS 1.0.7** for the compose stack, testcontainers and CI, with Lakekeeper vending STS credentials. It had the highest score (99 of 100). It passed every gate and every scored check except one, and it was the smallest of the stores with STS: 99 MiB peak, 36 MiB idle.

**Runner-up: Silo** (93). It is Lakekeeper's own example store and passed the same checks. It scores lower on memory (193 MiB peak) and licence (AGPL-3.0).

**Add option H's cheap half.** No store with STS refuses an upload without a checksum to an Object Lock bucket, which AWS refuses (research A-010). Only Versity refuses it, and Versity has no STS. M1.4 should therefore test that `k2e land` always sends a checksum, with a botocore hook as T10 does here. AWS-only behaviour should be checked against real S3 through `make test-private` at milestone gates, if the owner approves the AWS cost (decision rule 5).

## Exit criteria

Run on 2026-12-04. Host: Intel Core i7-14700K, 28 CPUs, 62.6 GiB. Docker 29.1.3 runs as Docker Desktop on Linux (a VM, 28 CPUs, 39 GiB), with cgroup v2, not rootless, on amd64. The four final runs used one harness version; E2 shows one `run.py` hash. `D/results/<c>/summary.txt` and `run.txt` hold every line quoted below; `D` is `spikes/20261204-s6-s3-stand-in-tournament`.

| ID | Check | Gate | SeaweedFS 4.56 | RustFS 1.0.7 | Silo 2026-11-12 | Versity v1.11.0 |
|---|---|---|---|---|---|---|
| E1 | Paper round | G1 to G5, G8, G11, G12 | Pass: 17 candidates, 11 dropped with a quoted source, 6 survive, 4 run (research record, "Paper round") | | | |
| T1 | Stack up, pinned | G5 | Pass, 6.4 s | Pass, 5.1 s | Pass, 5.2 s | Pass, 4.8 s |
| T2 | Non-root, platforms | G3, G4 | Pass: uid 1000; amd64, arm64 and 4 more | Pass: uid 10001 (image default); amd64, arm64 | Pass: uid 1000; amd64, arm64 | Pass: uid 1000; amd64, arm64 |
| T3 | Warehouse | G6 | Pass | Pass | Pass | Pass |
| T4 | PyIceberg writes | G6 | Pass, largest file 24.3 MiB | Pass | Pass | Pass |
| T5 | DuckDB read, current and first snapshot | G7 | Pass | Pass | Pass | Pass |
| T6 | Branch and fast-forward | INFO | Pass | Pass | Pass | Pass |
| T7 | Conditional put, plain and versioned | G8 | Pass, 412 `PreconditionFailed` | Pass | Pass | Pass |
| T7 | Same, Object Lock bucket; conditional `CompleteMultipartUpload` | scored | Pass; pass | Pass; pass | Pass; pass | Pass; pass |
| T8 | Multipart, 3 parts, 21 MiB | G9 | Pass | Pass | Pass | Pass |
| T9 | Versioning | G12 | Pass | Pass | Pass | Pass |
| T9 | Delete marker listed; put over a marker | scored | Pass; pass | Pass; pass | Pass; pass | Pass; pass |
| T10 | Object Lock: retention, delete refused, bypass | scored | Pass | Pass | Pass | Pass |
| T10 | Upload with no checksum to a locked bucket | scored | Accepted (AWS refuses) | Accepted | Accepted | Refused, as on AWS |
| T11 | Credential modes | G10 | Pass: vended and static | Pass: vended and static | Pass: vended and static | Pass: static only |
| T11 | Vended credential reaches only its table | INFO | 3 of 3 outside calls refused | 3 of 3 refused | 3 of 3 refused | No STS |
| T12 | DuckDB `COPY` to S3, 40.4 MiB, glob read, PyArrow read | G13 | Pass | Pass | Pass | Pass |
| T13 | 1,050 keys over 2 pages; deletes | G14, G15 | Pass, 1.8 s | Pass, 3.3 s | Pass, 1.6 s | Pass, 1.7 s |
| T14 | Cold start, three runs, seconds | G5 | Pass: 4.33, 4.25, 4.25 (median 4.25) | Pass: 1.20, 1.33, 1.42 (1.33) | Pass: 1.28, 1.38, 0.84 (1.28) | Pass: 1.36, 1.94, 1.69 (1.69) |
| T15 | Store peak during the run | G16 | Pass, 599 MiB | Pass, 99 MiB | Pass, 193 MiB | Pass, 51 MiB |
| T15 | Store idle; stack peak (at most); image, uncompressed | INFO | 110 MiB; 728 MiB; 284 MiB | 36 MiB; 223 MiB; 133 MiB | 91 MiB; 312 MiB; 36 MiB | 16 MiB; 168 MiB; 36 MiB |
| T16 | Persistence across `down` and `up` | G11 | Pass: new container ids, named volume at `/data`, table, objects, versions and staging file read back | Pass | Pass | Pass |
| | `run.py` wall time | | 5.9 s | 7.7 s | 5.1 s | 4.9 s |
| E2 | One script, unchanged | | Pass: `jq -r .run_py_sha256 D/results/*/run.json D/results/*/verify.json \| sort -u` prints one hash, `0481bb1f41cc367aefbaae1c705ddec88d16a1d2084fd1de0bb5d57ef537ccb4` | | | |
| E3 | Clean-up | | Pass: no `s6-` container, volume or network remains | | | |

**Exact error text worth keeping.**

- Versity, vended credentials: `HTTP 412: Storage validation failed [vended-credentials-issued]: Failed to create short-term credential: STS request failed: HTTP 405`. Lakekeeper refuses to create the warehouse, so a store without STS fails safe.
- Every store, DuckDB on a remote-signing warehouse: `HTTP GET error reading 's3://s6-warehouse/s6-signing/.../snap-...avro' (HTTP 403 Forbidden)`. DuckDB cannot sign through the catalog (research K-009). By the charter's attribution rule this counts against no store. PyIceberg with fsspec FileIO signed and wrote on all four.
- Versity, no-checksum upload: `HTTP 400 InvalidRequest: Content-MD5 OR x-amz-checksum- HTTP header is required for Put Object requests with Object Lock parameters`. The other three accepted it. The hook confirmed that no `Content-MD5` or `x-amz-checksum-*` header left the client.
- Locked version delete without bypass: SeaweedFS, RustFS and Versity return 403 `AccessDenied`, as AWS does (A-011); Silo returns 400 `InvalidRequest: Object is WORM protected and cannot be overwritten`.

**Spike outcome: pass.** E1, E2 and E3 hold. Every runner has a complete result for T1 to T16, and the decision rule is applied below.

## Measurements and scores

Each criterion is scored 0 to 5 using the charter's rubric. Points are weight × score / 5.

| Criterion | Weight | SeaweedFS | RustFS | Silo | Versity | Option R |
|---|---|---|---|---|---|---|
| Credential mode | 10 | 5 (10) | 5 (10) | 5 (10) | 2 (4): static keys only | 5 (10) |
| Conditional-write parity | 10 | 5 (10) | 5 (10) | 5 (10) | 5 (10) | 5 (10) |
| Versioning beyond the gate | 5 | 5 (5) | 5 (5) | 5 (5) | 5 (5) | 5 (5) |
| Object Lock | 5 | 4 (4) | 4 (4) | 4 (4) | 5 (5) | 5 (5) |
| Offline development and fork pull requests | 15 | 5 (15) | 5 (15) | 5 (15) | 5 (15) | 1 (3) |
| Maintenance and project health | 15 | 5 (15) | 5 (15) | 5 (15) | 5 (15) | 5 (15) |
| Setup and upkeep effort | 10 | 5 (10) | 5 (10) | 5 (10) | 3 (6): init container, volume ownership | 1 (2) |
| Peak memory | 10 | 2 (4): 599 MiB | 5 (10): 99 MiB | 4 (8): 193 MiB | 5 (10): 51 MiB | 5 (10) |
| Speed | 5 | 4 (4): 4.25 s | 5 (5) | 5 (5) | 5 (5) | 2 (2) |
| Cost | 5 | 5 (5) | 5 (5) | 5 (5) | 5 (5) | 2 (2) |
| Licence | 10 | 5 (10): Apache-2.0 | 5 (10): Apache-2.0 | 3 (6): AGPL-3.0 | 5 (10): Apache-2.0 | not applicable |
| **Total** | 100 | **92** | **99** | **93** | **90** | **71** (64 of 90) |

**Maintenance evidence**, from the GitHub API on 2026-12-04, is in the table below. All four score 5. Each has a security policy; Versity's is at `.github/SECURITY.md`, which corrects research V-001. People were counted over the first 300 commits of the last 90 days, bots excluded.

| | SeaweedFS | RustFS | Silo | Versity |
|---|---|---|---|---|
| Releases since 2026-06-04 | 25 | 24, 16 of them pre-releases | 9 | 6 |
| People committing in the last 90 days | 25 | 19 | 7 | 24 |
| Published security advisories since 2026-06-04 (not scored) | 57, 19 critical | 21, 1 critical | 0 | 9, 1 critical |

The advisory counts are not in the rubric. They show active disclosure, and a high defect rate in SeaweedFS and RustFS. Silo publishes no advisories of its own for code inherited from MinIO, so its zero is not evidence of fewer defects.

Notes on the scores:

- **Credential mode.** SeaweedFS, RustFS and Silo issued vended credentials through STS using only their root keys, with no IAM file, user, role or policy. Lakekeeper's validation passed, including `vended-credentials-scope-enforced` (research K-004). The harness's own scope check was also refused 3 of 3 times. RustFS did better than the research feared: R-009 said its credentials inherit the caller's policies. SeaweedFS needed none of the role setup its wiki describes (S-013). Versity has no `AssumeRole` (V-006), so Lakekeeper refuses a vended warehouse. Remote signing worked for PyIceberg on all four stores, but it cannot serve DuckDB, and Lakekeeper calls it safe only on AWS and Garage (K-003). So it earns no points.
- **Setup and upkeep.** SeaweedFS and Silo need a compose `user:`, but no volume ownership work. SeaweedFS's `/data` belongs to uid 1000 in the image. Silo's `-distroless` variant has a world-writable `/data` and its own healthcheck. Its standard variant has a root-owned `/data` and would need an init step. RustFS runs as uid 10001 by default. Versity needs a root init container to create and hand over its directories.
- **Speed.** No recorded `run.py` wall time was more than twice the fastest (4.9 s), so no point was taken off. The independent review's same-host re-run of RustFS took 9.9 s, just over twice Versity's 4.9 s, which would take one point (99 to 98); that point is within run-to-run noise and does not change the ranking or the recommendation.
- **Cold start.** The T14 median varies by up to a factor of two between runs on the same host: the review's re-run gave RustFS 0.61 s (recorded 1.33 s) and Silo 0.98 s (recorded 1.28 s). Every value is far inside the 3-second band for full marks, so no score changes; RustFS cold-starts in about 1 s.
- **Memory.** Docker stats was streamed about twice a second, giving 7 to 13 store samples per run. Docker stats leaves out inactive page cache, so a short spike between samples could be missed. SeaweedFS's 599 MiB is `weed mini` running master, volume, filer, S3 and admin in one process. It is under the 1 GiB gate but takes most of a quarter of the 4 GB budget.

## Decision rule applied

1. Highest-scoring local candidate that passes every gate: RustFS, 99, 6 points ahead of Silo (93). That is outside the 5-point tie band, so no tie-break applies.
2. Runner-up: Silo, 93, one point ahead of SeaweedFS (92) and three ahead of Versity (90).
3. Option R, 71, does not outscore the best local candidate, so it is not recommended.
4. Not triggered: every runner passed every gate.
5. Triggered: RustFS misses the no-checksum refusal on an Object Lock bucket, which production relies on (ADR 0017's landing bucket, A-010). Option H is recommended in addition (below).
6. No candidate has a serious flaw that the scores hide. The flaws that matter are listed under "Risks".

## Option R, real S3 only, per use case

Assessed on paper. No AWS call was made.

| Use case | Real S3 only | Local store (RustFS) |
|---|---|---|
| Unit and property tests | Unaffected: the pure core and in-memory DuckDB need no store | Unaffected |
| testcontainers integration tests (laptop, agent) | Every test session calls AWS. It needs credentials, a network, a prefix or bucket per run, and clean-up code. Locked test objects need a governance bypass to delete (A-011). This breaks DESIGN 12.3 and CLAUDE.md rule 7 ("Tests never hit the network"). Agents would need AWS credentials, which the CLAUDE.md "Ask before" item and the M0.3b deny rules forbid | One container per session, offline after the first pull, about 1 s to start |
| `make up`, `make e2e` on a laptop | Each contributor to a public repository (ADR 0027) needs an AWS account and bucket, or shared credentials. No offline work | Works offline |
| CI, pull requests from this repository's branches | Possible with an OIDC role trusting the `pull_request` subject (GH-004). DESIGN 14 trusts `main` only, so this needs an amendment. Cost per run; parallel pull requests isolated by prefix | Runs in the job |
| CI, pull requests from forks | Impossible: no secrets and no OIDC token (GH-001, GH-002), and `pull_request_target` with pull request code is unsafe (GH-003). Integration and end-to-end checks would not run for outside contributors | Runs in the job |
| CI on `main` | Works with OIDC | Runs in the job |
| M1.9 restore drill, M4.9 replay | Copy into a scratch real bucket: needs a write role and costs money | Copy into the local store, as designed (ADR 0017) |
| Fidelity | The reference: conditional writes, the Object Lock checksum rule, STS, IAM | All gates and parity checks except the checksum rule |
| Cost | Estimate: about $26 a month (low $2, high $110; charter) plus tens of milliseconds per small request (A-013), which adds minutes per run | Nothing |

Real S3 only would need amendments to DESIGN 12.3, 12.4, 13 and 14, CLAUDE.md rule 7 and "Ask before", the M0.3b deny rules, ADR 0012 (which chose local first), ADR 0017's local sync and ADR 0004's "MinIO locally".

## Option H, hybrid

Recommended in addition to RustFS by decision rule 5, cheapest part first:

1. **No AWS: a client-side test.** In M1.4, a unit test registers a botocore `before-send` hook, as T10 does. It asserts that every landing `PutObject` and `CompleteMultipartUpload` carries `Content-MD5` or an `x-amz-checksum-*` header. This covers the one parity gap the local store leaves, at no cost.
2. **Real S3 at gates: `make test-private`.** A short conformance suite runs with the owner's credentials (O24) at milestone gates. It covers conditional put and `CompleteMultipartUpload`, the no-checksum refusal, versioned restore and STS vending through Lakekeeper with `flavor: aws`. It writes to a scratch bucket with a lifecycle rule. It is not ADR 0017's capture bucket, whose locked objects could not be cleaned up. This needs the owner's approval, because it creates an AWS resource and costs money ("Ask before").
3. **Not recommended now: a CI job on `main` with its own OIDC role.** It adds an IAM role, trust policy and bucket to maintain, for checks that change only when the store or client versions change.

## Risks

- **RustFS is young.** 1.0.0 shipped on 2026-09-16 (R-002). Its own compatibility page is bounded: 455 s3-tests implemented, 17 not implemented and 270 excluded (R-011). A later release could regress. Mitigations: pin by digest, run this spike's `run.py` (or M0.12's integration test) when bumping the image, and keep Silo as a drop-in. All three STS stores use the same Lakekeeper profile (`flavor: s3-compat`, `sts-enabled: true`, root keys), so a swap changes one compose service.
- **RustFS publishes many security advisories:** 21 since 2026-06-04, 1 critical. The local store holds only placeholder keys and public data, so the exposure is small. Keep it on the compose network, never publish its port beyond localhost, and bump the digest when an advisory lands.
- **No local store enforces the Object Lock checksum rule**, except Versity. Covered by option H item 1.
- **Measured on amd64 only**, on Docker Desktop's VM. The arm64 images were only listed, not run. Memory and timings on a GitHub runner or an arm64 laptop may differ.
- **Remote signing is not a fallback for DuckDB.** If vended credentials ever fail, DuckDB needs a static secret.
- **Lakekeeper vends with the store's root keys.** That is acceptable locally, where every key is a placeholder. It is not a pattern for AWS, where Lakekeeper assumes a role (`sts-role-arn`).

## What would change the recommendation

- RustFS fails the same checks on arm64 hardware or on a GitHub-hosted runner, or a release removes STS or conditional writes. Then the runner-up applies.
- The owner wants the local store itself to prove the Object Lock checksum rule, rather than a client-side test. Then Versity is the only store that does. It would cost STS, so DuckDB would need static keys (score 90).
- The owner weighs security advisory history or project age above memory and licence. Silo has published no advisories of its own and carries MinIO's long-tested code, at 6 points behind. SeaweedFS has released weekly for years but published 57 advisories in six months, at 7 points behind.
- The repository goes private with no outside contributors. Real S3's fork pull request problem then disappears, but offline development and agent credentials still count against it.

## Unverified

- Behaviour on arm64 hardware and on a GitHub-hosted runner.
- RustFS's IAM beyond what credential vending needs. Session policies were checked only by Lakekeeper's validation and the 3 outside calls.
- Memory peaks shorter than the sampling interval.
- The cause of one cold-start probe timeout in an earlier attempt (see "Deviations").
- AWS's own behaviour. Options R and H rest on documentation (research A-001 to A-014), not on calls.

## Deviations from the charter

- **boto3 1.43.117, not 1.44.18.** PyIceberg's remote signing needs s3fs, whose aiobotocore 3.10 caps botocore below 1.43.118. Checksum defaults are the same (`when_supported` for requests and responses, recorded in every `run.json`).
- **The T14 probe runs in a container.** The host could not reach container addresses or published ports from this environment, because Docker Desktop runs the engine in a VM. The probe (`run.py --probe`) waits on a network made beforehand (`compose.cold.yaml`) and reports wall-clock time. Containers share the host clock. The measured time includes `docker compose up -d` itself. The probe was the same for every candidate.
- **T15 streams `docker stats`.** The charter said one sample a second; the stream gives about two. The stack peak is the sum of each service's own peak, an upper bound. Idle memory was sampled once, 30 seconds after the stack came up.
- **Added checks.** T11 now checks that a vended credential reaches only its table. T2 also reports Postgres's uid.
- **Earlier attempts.** Three full attempts came before the final runs. In SeaweedFS's first attempt, 1 of 3 cold-start probes timed out after 120 s (`Could not connect to the endpoint URL: "http://store:8333/"`). The re-run and the final run each passed 3 of 3, so the result is recorded as flaky with the cause not found; failure diagnostics were added but never triggered. The memory sampler and stack-peak sum were corrected after SeaweedFS's second attempt. Versity's first attempt crashed in the harness, an unbound variable after Lakekeeper refused the vended warehouse. The fix was made before the final runs, which all used one harness version (E2).

## Findings for other spikes

- **S1 and S2.** With Lakekeeper 0.15.1 and PyIceberg 0.12.0 on all four stores, these worked:
  - Branch `audit` creation and an append to it.
  - The ancestry check, then `set_current_snapshot(ref_name="audit")`.
  - DuckDB reading the result.
  - DuckDB reading the first snapshot by id.

  PyIceberg 0.12.0 has no fast-forward method (research I-009). S2 still owns the concurrent-commit case and ref removal.
- **M0.12.** Run Lakekeeper with `user: "65532:65532"`; its healthcheck is the binary's `healthcheck` subcommand. Postgres 16 runs with `user: "999:999"`. Use `compose.base.yaml` and `candidates/rustfs/compose.yaml` as the starting point.

## Versions and digests

| Component | Version | Image |
|---|---|---|
| RustFS | 1.0.7 | `rustfs/rustfs@sha256:69bd3c4d8d79b74723bfd68c9fbd9085155d4d4b44a5a136d87502f3075cc68c` |
| SeaweedFS | 4.56 | `chrislusf/seaweedfs@sha256:01e431db4f26c46be5c9a038e52931e7a067066b4d1fa3cbf08f720481f8466d` |
| Silo | RELEASE.2026-11-12T00-00-00Z, `-distroless` | `pgsty/silo@sha256:a72e17773bdeb151999f9bf9d3bd842fb03850a577b730ab8c63343bb1f468fd` |
| Versity S3 Gateway | v1.11.0 | `versity/versitygw@sha256:8319a530d08d537426e2f855bae5280709795dc73a3f0c347973ef915d6343c5` |
| Lakekeeper | v0.15.1 | `quay.io/lakekeeper/catalog@sha256:22dcb6044c106a962c242b70051bd226bd50c9134c763121d8713c37fe9a70ec` |
| Postgres | 16 | `postgres@sha256:ce81150802644ddfac1db4da9e63be6f2a3818aa6ee98a7a28838aeea65dc37a` |
| Runner | uv 0.9.25, Python 3.12.12 | `ghcr.io/astral-sh/uv@sha256:e47cbc1a37bc146191f85069663f98dff4644667873a0a3051b8d7effe69ea82` |
| Clients | PyIceberg 0.12.0, PyArrow 26.0.1, DuckDB 2.0.1 (iceberg extension `f979b5b28a`), boto3 and botocore 1.43.117, s3fs 2026.9.0 | `run.py.lock` |

Every pinned store reference is a multi-platform index that lists `linux/amd64` and `linux/arm64` (`D/results/<c>/platforms.txt`).

## Test stack

```mermaid
flowchart LR
  DRV["tournament.sh on the host"]
  subgraph NET["compose network of one candidate"]
    RUN["runner container: run.py<br/>PyIceberg, DuckDB, boto3"]
    LK["Lakekeeper 0.15.1"]
    PG[("Postgres 16")]
    ST[("Store: RustFS, SeaweedFS,<br/>Silo or Versity")]
  end
  subgraph COLD["network s6-cold, T14 only"]
    PRB["probe: run.py --probe"]
    ST2[("Store alone, fresh volume")]
  end
  DRV -->|"up, down, docker stats, top, inspect"| NET
  DRV -->|"up -d store, timed"| COLD
  PRB -->|"ListBuckets every 0.2 s"| ST2
  RUN -->|"management and REST catalog"| LK
  RUN -->|"S3 API"| ST
  LK --- PG
  LK -->|"metadata, STS AssumeRole"| ST
```

## Edits needed if ADR 0034 is accepted

Not made by this spike:

- **DESIGN.md**
  - Section 4: "S3 (MinIO locally)" becomes RustFS. The PyIceberg row's "`fast_forward_branch`" becomes `manage_snapshots().set_current_snapshot(ref_name=...)` with an ancestry check, unless S2 decides otherwise.
  - Section 12.3: testcontainers list.
  - Section 13: the `make up` comment and the compose diagram (`minio` node).
  - Section 14: image list, if it names the stand-in.
- **PLAN.md**
  - M0.12, M0.13 (S1) and M1.9: "MinIO" becomes the local store.
  - M1.4: test text "on MinIO with versioning and Object Lock" becomes the local store. Add the checksum-header unit test.
  - M4.9: "local MinIO".
- **ADR 0004**: "MinIO locally" in context, diagram and the S1 criteria, plus the known-limits line on `fast_forward_branch`.
- **ADR 0012**: "S3 (MinIO)" and the diagram.
- **ADR 0017**: "syncing the bucket into MinIO" and the diagram.
- **M0 plan** (`docs/plans/20261204-m0-foundations-and-spikes/001-plan.md`): M0.12's "MinIO unless ...", the risk row and the ADR row.
- **CLAUDE.md**: no edit; it does not name the store.
