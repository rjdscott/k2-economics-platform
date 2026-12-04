# /// script
# requires-python = "==3.12.*"
# dependencies = [
#   "pyiceberg[pyarrow,s3fs]==0.12.0",
#   "duckdb==2.0.1",
#   "boto3==1.43.117",  # newest that s3fs 2026.9.0 (aiobotocore 3.10) allows
# ]
# ///
"""Spike S6 shared test script. Runs unchanged against every candidate store.

Runs inside the runner container on the candidate's compose network, so Lakekeeper
and the clients reach the store under one host name. Configuration comes only from
S6_* environment variables (candidates/<c>/candidate.env). Side effects: creates
buckets, warehouses and tables on the throwaway stack; writes
results/<c>/run.json (or verify.json with --verify) and results/<c>/state.json.

Exit 0 only if every gate check passed; 1 if a gate check failed; 2 on a harness error.
Check ids follow the charter (docs/spikes/20261204-s6-s3-stand-in-tournament/001-charter.md).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import random
import sys
import time
import traceback
import urllib.error
import urllib.request
import uuid
from decimal import Decimal
from pathlib import Path

import boto3
import botocore
import duckdb
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.fs as pafs
import pyarrow.parquet as pq
import pyiceberg
from botocore.config import Config
from botocore.exceptions import ClientError
from pyiceberg.catalog import load_catalog
from pyiceberg.schema import Schema
from pyiceberg.types import DateType, DecimalType, NestedField, StringType

CANDIDATE = os.environ["S6_CANDIDATE"]
ENDPOINT = os.environ["S6_ENDPOINT"]  # for example http://store:8333
ACCESS = os.environ["S6_ACCESS_KEY"]
SECRET = os.environ["S6_SECRET_KEY"]
REGION = os.environ.get("S6_REGION", "us-east-1")
STS_ROLE_ARN = os.environ.get("S6_STS_ROLE_ARN", "")
LK = "http://lakekeeper:8181"
WAREHOUSE_BUCKET = "s6-warehouse"
HOSTPORT = ENDPOINT.split("://", 1)[1]
MIB = 1024 * 1024
OUT = Path(__file__).parent / "results" / CANDIDATE
STATE = OUT / "state.json"

SCHEMA = Schema(
    NestedField(1, "series_key", StringType(), required=False),
    NestedField(2, "period", DateType(), required=False),
    NestedField(3, "value", DecimalType(38, 12), required=False),
    NestedField(4, "note", StringType(), required=False),
)
ARROW_SCHEMA = pa.schema(
    [
        ("series_key", pa.string()),
        ("period", pa.date32()),
        ("value", pa.decimal128(38, 12)),
        ("note", pa.string()),
    ]
)
ROWS_1 = [
    ("A", dt.date(2026, 1, 1), Decimal("1.000000000001"), "first"),
    ("A", dt.date(2026, 2, 1), Decimal("-2.500000000000"), None),
    ("B", dt.date(2026, 1, 1), Decimal("123456789.123456789012"), "x"),
]
ROWS_2 = [
    ("B", dt.date(2026, 2, 1), Decimal("0.000000000000"), "second"),
    ("C", dt.date(2025, 12, 1), Decimal("99999999999999999999.999999999999"), None),
]
ROWS_AUDIT = [
    ("D", dt.date(2026, 3, 1), Decimal("7.000000000000"), "audit"),
    ("D", dt.date(2026, 4, 1), Decimal("8.000000000000"), "audit"),
]
BIG_ROWS = 2_000_000

checks: list[dict[str, object]] = []


def record(cid: str, gate: str, status: str, detail: str, seconds: float = 0.0) -> None:
    """Print one result line and keep it for the JSON file."""
    checks.append({"id": cid, "gate": gate, "status": status, "detail": detail, "seconds": round(seconds, 3)})
    print(f"{status} {cid} [{gate}] {detail} ({seconds:.2f} s)", flush=True)


def err(e: BaseException) -> str:
    if isinstance(e, ClientError):
        r = e.response
        return f"ClientError HTTP {r.get('ResponseMetadata', {}).get('HTTPStatusCode')} {r.get('Error', {}).get('Code')}: {r.get('Error', {}).get('Message')}"
    return f"{type(e).__name__}: {str(e)[:600]}"


class Check:
    """Run a block as one check: PASS unless it raises; the block may set .detail or .status."""

    def __init__(self, cid: str, gate: str) -> None:
        self.cid, self.gate, self.detail, self.status = cid, gate, "", "PASS"

    def __enter__(self) -> "Check":
        self.t0 = time.monotonic()
        return self

    def __exit__(self, et, e, tb) -> bool:
        secs = time.monotonic() - self.t0
        if e is not None:
            record(self.cid, self.gate, "FAIL" if self.gate != "INFO" else "INFO", f"{self.detail} {err(e)}".strip(), secs)
            return True
        record(self.cid, self.gate, self.status, self.detail, secs)
        return False


def s3client(**cfg: object):
    cfg.setdefault("retries", {"max_attempts": 2, "mode": "standard"})
    return boto3.client(
        "s3",
        endpoint_url=ENDPOINT,
        aws_access_key_id=ACCESS,
        aws_secret_access_key=SECRET,
        region_name=REGION,
        config=Config(s3={"addressing_style": "path"}, **cfg),
    )


def http(method: str, path: str, body: object | None = None) -> tuple[int, str]:
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(LK + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def create_warehouse(name: str, sts: bool, signing: bool) -> None:
    profile: dict[str, object] = {
        "type": "s3",
        "bucket": WAREHOUSE_BUCKET,
        "key-prefix": name,
        "endpoint": ENDPOINT,
        "region": REGION,
        "path-style-access": True,
        "flavor": "s3-compat",
        "sts-enabled": sts,
        "remote-signing-enabled": signing,
    }
    if sts and STS_ROLE_ARN:
        profile["sts-role-arn"] = STS_ROLE_ARN
    body = {
        "warehouse-name": name,
        "storage-profile": profile,
        "storage-credential": {"type": "s3", "credential-type": "access-key", "access-key-id": ACCESS, "secret-access-key": SECRET},
    }
    status, text = http("POST", "/management/v1/warehouse", body)
    if status != 201:
        raise RuntimeError(f"warehouse {name}: HTTP {status}: {text[:600]}")
    status, text = http("GET", "/management/v1/warehouse")
    if status != 200 or name not in text:
        raise RuntimeError(f"warehouse {name} not listed: HTTP {status}")


def catalog(warehouse: str, mode: str):
    props: dict[str, str] = {"type": "rest", "uri": f"{LK}/catalog", "warehouse": warehouse}
    if mode == "static":
        props.update({"s3.endpoint": ENDPOINT, "s3.access-key-id": ACCESS, "s3.secret-access-key": SECRET, "s3.region": REGION})
        props["header.X-Iceberg-Access-Delegation"] = ""
    elif mode == "vended":
        props["header.X-Iceberg-Access-Delegation"] = "vended-credentials"
    elif mode == "signing":
        props["header.X-Iceberg-Access-Delegation"] = "remote-signing"
        props["py-io-impl"] = "pyiceberg.io.fsspec.FsspecFileIO"  # PyIceberg signs only through fsspec
    return load_catalog(warehouse, **props)


def duck(secret: bool):
    con = duckdb.connect()
    con.execute("SET autoinstall_known_extensions = false; SET autoload_known_extensions = false")
    for ext in ("httpfs", "avro", "iceberg"):
        con.execute(f"INSTALL {ext}")
        con.execute(f"LOAD {ext}")
    if secret:
        con.execute(
            f"CREATE SECRET s6 (TYPE s3, KEY_ID '{ACCESS}', SECRET '{SECRET}', ENDPOINT '{HOSTPORT}', "
            f"URL_STYLE 'path', USE_SSL false, REGION '{REGION}')"
        )
    return con


def attach(con, warehouse: str, delegation: str) -> None:
    con.execute(
        f"ATTACH '{warehouse}' AS lk (TYPE iceberg, ENDPOINT '{LK}/catalog', AUTHORIZATION_TYPE 'none', "
        f"ACCESS_DELEGATION_MODE '{delegation}')"
    )


def small_rows(con, table: str, at: str = "") -> list[tuple]:
    return con.execute(
        f"SELECT series_key, period, value, note FROM {table} {at} WHERE series_key <> 'BIG' ORDER BY 1, 2"
    ).fetchall()


def big_table() -> pa.Table:
    rng = random.Random(6)
    ints = pa.array([rng.getrandbits(62) for _ in range(BIG_ROWS)], pa.int64())
    return pa.table(
        {
            "series_key": pa.array(["BIG"] * BIG_ROWS, pa.string()),
            "period": pa.array([dt.date(2000, 1, 1)] * BIG_ROWS, pa.date32()),
            "value": pc.cast(ints, pa.decimal128(38, 12)),
            "note": pa.nulls(BIG_ROWS, pa.string()),
        },
        schema=ARROW_SCHEMA,
    )


def ensure_bucket(c, name: str, **kw: object) -> None:
    try:
        c.head_bucket(Bucket=name)
    except ClientError:
        c.create_bucket(Bucket=name, **kw)


def conditional_put(c, bucket: str) -> dict[str, str]:
    """G8 on one bucket: 404 first, put once, second refused with 412 PreconditionFailed, first bytes kept."""
    key = f"landing/s6/{uuid.uuid4().hex}.json"
    try:
        c.head_object(Bucket=bucket, Key=key)
        raise AssertionError("head_object found a fresh key")
    except ClientError as e:
        if e.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
            raise
    c.put_object(Bucket=bucket, Key=key, Body=b"first", IfNoneMatch="*")
    try:
        c.put_object(Bucket=bucket, Key=key, Body=b"second, other bytes", IfNoneMatch="*")
        raise AssertionError("second conditional put was accepted")
    except ClientError as e:
        status = e.response["ResponseMetadata"]["HTTPStatusCode"]
        code = e.response["Error"]["Code"]
        if (status, code) != (412, "PreconditionFailed"):
            raise AssertionError(f"second put refused with {status} {code}, expected 412 PreconditionFailed") from e
    body = c.get_object(Bucket=bucket, Key=key)["Body"].read()
    assert body == b"first", f"object changed: {body[:40]!r}"
    return {"bucket": bucket, "key": key}


def main_run() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    state: dict[str, object] = {}
    c = s3client()
    versions = {
        "python": sys.version.split()[0],
        "pyiceberg": pyiceberg.__version__,
        "pyarrow": pa.__version__,
        "duckdb": duckdb.__version__,
        "boto3": boto3.__version__,
        "botocore": botocore.__version__,
        "botocore_request_checksum_calculation": c.meta.config.request_checksum_calculation,
        "botocore_response_checksum_validation": c.meta.config.response_checksum_validation,
    }
    con0 = duck(secret=False)
    versions["duckdb_iceberg"] = con0.execute(
        "SELECT extension_version FROM duckdb_extensions() WHERE extension_name = 'iceberg'"
    ).fetchone()[0]
    con0.close()
    print("versions", json.dumps(versions), flush=True)
    assert not any(k.startswith("AWS_") for k in os.environ), "runner environment must hold no AWS_* variables"

    # Buckets. Versioning is enabled here so T7 can use the versioned bucket; T9 checks it.
    ensure_bucket(c, WAREHOUSE_BUCKET)
    ensure_bucket(c, "s6-plain")
    ensure_bucket(c, "s6-versioned")
    ensure_bucket(c, "s6-list")
    try:
        c.put_bucket_versioning(Bucket="s6-versioned", VersioningConfiguration={"Status": "Enabled"})
    except ClientError as e:
        print("setup: enabling versioning failed:", err(e), flush=True)
    locked_ok = False
    try:
        c.create_bucket(Bucket="s6-locked", ObjectLockEnabledForBucket=True)
        c.put_object_lock_configuration(
            Bucket="s6-locked",
            ObjectLockConfiguration={"ObjectLockEnabled": "Enabled", "Rule": {"DefaultRetention": {"Mode": "GOVERNANCE", "Days": 1}}},
        )
        locked_ok = True
    except ClientError as e:
        print("setup: Object Lock bucket failed:", err(e), flush=True)

    # T3 warehouse (static keys) and bootstrap.
    with Check("T3", "G6") as ch:
        status, text = http("POST", "/management/v1/bootstrap", {"accept-terms-of-use": True})
        if not (200 <= status < 300 or "already" in text.lower()):
            raise RuntimeError(f"bootstrap HTTP {status}: {text[:300]}")
        create_warehouse("s6-static", sts=False, signing=False)
        ch.detail = f"bootstrap HTTP {status}; warehouse s6-static 201 and listed"

    # T4 PyIceberg writes with static keys.
    snaps: dict[str, int] = {}
    tbl = None
    with Check("T4", "G6") as ch:
        cat = catalog("s6-static", "static")
        cat.create_namespace("s6")
        tbl = cat.create_table("s6.obs", schema=SCHEMA)
        tbl.append(pa.Table.from_pylist([dict(zip(ARROW_SCHEMA.names, r)) for r in ROWS_1], schema=ARROW_SCHEMA))
        snaps["s1"] = tbl.current_snapshot().snapshot_id
        tbl.append(pa.Table.from_pylist([dict(zip(ARROW_SCHEMA.names, r)) for r in ROWS_2], schema=ARROW_SCHEMA))
        snaps["s2"] = tbl.current_snapshot().snapshot_id
        tbl.append(big_table())
        snaps["s3"] = tbl.current_snapshot().snapshot_id
        sizes = tbl.inspect.files().column("file_size_in_bytes").to_pylist()
        biggest = max(sizes)
        assert biggest > 16 * MIB, f"largest data file {biggest} bytes, not over 16 MiB"
        ch.detail = f"3 appends; largest data file {biggest / MIB:.1f} MiB; FileIO {type(tbl.io).__name__}"
    state["snapshots"] = snaps

    # T5 DuckDB reads with static keys.
    with Check("T5", "G7") as ch:
        con = duck(secret=True)
        attach(con, "s6-static", "none")
        got = small_rows(con, "lk.s6.obs")
        assert got == sorted(ROWS_1 + ROWS_2), f"current snapshot rows differ: {got}"
        n_big = con.execute("SELECT count(*) FROM lk.s6.obs WHERE series_key = 'BIG'").fetchone()[0]
        assert n_big == BIG_ROWS, f"BIG rows {n_big}"
        first = small_rows(con, "lk.s6.obs", f"AT (VERSION => {snaps['s1']})")
        assert first == sorted(ROWS_1), f"first snapshot rows differ: {first}"
        con.close()
        ch.detail = f"5 small rows and {BIG_ROWS} BIG rows at the current snapshot; 3 rows at snapshot {snaps['s1']}"

    # T6 branch and fast-forward (INFO for S2).
    expected_small = sorted(ROWS_1 + ROWS_2)
    with Check("T6", "INFO") as ch:
        cat = catalog("s6-static", "static")
        t = cat.load_table("s6.obs")
        main_before = t.current_snapshot().snapshot_id
        t.manage_snapshots().create_branch(main_before, "audit").commit()
        t.append(pa.Table.from_pylist([dict(zip(ARROW_SCHEMA.names, r)) for r in ROWS_AUDIT], schema=ARROW_SCHEMA), branch="audit")
        t = cat.load_table("s6.obs")
        assert t.current_snapshot().snapshot_id == main_before, "main moved after an append to audit"
        audit_id = t.metadata.refs["audit"].snapshot_id
        assert t.snapshot_by_id(audit_id).parent_snapshot_id == main_before, "audit is not a child of main"
        with t.manage_snapshots() as ms:
            ms.set_current_snapshot(ref_name="audit")
        t = cat.load_table("s6.obs")
        assert t.current_snapshot().snapshot_id == audit_id, "main does not equal the audit snapshot"
        con = duck(secret=True)
        attach(con, "s6-static", "none")
        got = small_rows(con, "lk.s6.obs")
        con.close()
        assert got == sorted(ROWS_1 + ROWS_2 + ROWS_AUDIT), f"rows after fast-forward differ: {got}"
        expected_small = got
        ch.status = "PASS"
        ch.detail = f"branch audit, append, main unchanged, ancestry checked, set_current_snapshot(ref_name='audit'), DuckDB reads {len(got)} small rows"
    state["expected_small"] = [[r[0], r[1].isoformat(), str(r[2]), r[3]] for r in expected_small]

    # T7 conditional put.
    cp: dict[str, object] = {}
    for bucket, gate in (("s6-plain", "G8"), ("s6-versioned", "G8"), ("s6-locked", "scored")):
        with Check(f"T7.{bucket.split('-')[1]}", gate) as ch:
            if bucket == "s6-locked" and not locked_ok:
                raise RuntimeError("no Object Lock bucket")
            cp[bucket] = conditional_put(c, bucket)
            ch.detail = "404 before; 200; 412 PreconditionFailed; first bytes kept"
    with Check("T7.complete-multipart", "scored") as ch:
        key = cp.get("s6-plain", {}).get("key") if isinstance(cp.get("s6-plain"), dict) else None
        if not key:
            raise RuntimeError("no existing key from T7.plain")
        up = c.create_multipart_upload(Bucket="s6-plain", Key=key)
        part = c.upload_part(Bucket="s6-plain", Key=key, UploadId=up["UploadId"], PartNumber=1, Body=b"multipart overwrite")
        try:
            c.complete_multipart_upload(
                Bucket="s6-plain", Key=key, UploadId=up["UploadId"],
                MultipartUpload={"Parts": [{"ETag": part["ETag"], "PartNumber": 1}]}, IfNoneMatch="*",
            )
            raise AssertionError("conditional CompleteMultipartUpload onto an existing key was accepted")
        except ClientError as e:
            status = e.response["ResponseMetadata"]["HTTPStatusCode"]
            code = e.response["Error"]["Code"]
            try:
                c.abort_multipart_upload(Bucket="s6-plain", Key=key, UploadId=up["UploadId"])
            except ClientError:
                pass
            if status != 412:
                raise AssertionError(f"refused with {status} {code}, expected 412") from e
            ch.detail = f"refused with {status} {code}"
        assert c.get_object(Bucket="s6-plain", Key=key)["Body"].read() == b"first", "object changed"
    state["conditional"] = cp

    # T8 multipart, part by part.
    with Check("T8", "G9") as ch:
        key = f"mp/{uuid.uuid4().hex}.bin"
        parts_data = [os.urandom(8 * MIB), os.urandom(8 * MIB), os.urandom(5 * MIB)]
        up = c.create_multipart_upload(Bucket="s6-plain", Key=key)
        parts = []
        for i, data in enumerate(parts_data, start=1):
            r = c.upload_part(Bucket="s6-plain", Key=key, UploadId=up["UploadId"], PartNumber=i, Body=data)
            parts.append({"ETag": r["ETag"], "PartNumber": i})
        done = c.complete_multipart_upload(Bucket="s6-plain", Key=key, UploadId=up["UploadId"], MultipartUpload={"Parts": parts})
        back = c.get_object(Bucket="s6-plain", Key=key)["Body"].read()
        want = hashlib.sha256(b"".join(parts_data)).hexdigest()
        assert hashlib.sha256(back).hexdigest() == want, "read-back differs"
        ch.detail = f"3 parts, 21 MiB, byte-identical; ETag {done.get('ETag')}"

    # T9 versioning.
    vstate: dict[str, object] = {}
    with Check("T9", "G12") as ch:
        st = c.get_bucket_versioning(Bucket="s6-versioned").get("Status")
        assert st == "Enabled", f"versioning status {st!r}"
        key = f"landing/v/{uuid.uuid4().hex}.json"
        v1 = c.put_object(Bucket="s6-versioned", Key=key, Body=b"v1")["VersionId"]
        v2 = c.put_object(Bucket="s6-versioned", Key=key, Body=b"v2")["VersionId"]
        vs = c.list_object_versions(Bucket="s6-versioned", Prefix=key).get("Versions", [])
        assert len(vs) == 2, f"{len(vs)} versions listed"
        assert c.get_object(Bucket="s6-versioned", Key=key, VersionId=v1)["Body"].read() == b"v1", "v1 bytes differ"
        d = c.delete_object(Bucket="s6-versioned", Key=key)
        assert d.get("DeleteMarker") is True, f"delete response has no delete marker: {d.get('DeleteMarker')}"
        dm = d["VersionId"]
        try:
            c.get_object(Bucket="s6-versioned", Key=key)
            raise AssertionError("object still readable after delete")
        except ClientError as e:
            assert e.response["ResponseMetadata"]["HTTPStatusCode"] == 404, err(e)
        c.delete_object(Bucket="s6-versioned", Key=key, VersionId=dm)
        assert c.get_object(Bucket="s6-versioned", Key=key)["Body"].read() == b"v2", "latest version not restored"
        vstate = {"key": key, "versions": 2}
        ch.detail = "enabled; 2 versions; get by id; delete marker; marker removed restores v2"
    state["versioning"] = vstate
    with Check("T9.marker-listed", "scored") as ch:
        key = f"landing/v/{uuid.uuid4().hex}.json"
        c.put_object(Bucket="s6-versioned", Key=key, Body=b"x")
        c.delete_object(Bucket="s6-versioned", Key=key)
        dms = c.list_object_versions(Bucket="s6-versioned", Prefix=key).get("DeleteMarkers", [])
        assert len(dms) == 1, f"{len(dms)} delete markers listed"
        ch.detail = "ListObjectVersions reports the delete marker"
    with Check("T9.put-over-marker", "scored") as ch:
        c.put_object(Bucket="s6-versioned", Key=key, Body=b"after marker", IfNoneMatch="*")
        ch.detail = "If-None-Match put over a delete marker succeeds, as on AWS"

    # T10 Object Lock.
    with Check("T10.config", "scored") as ch:
        if not locked_ok:
            raise RuntimeError("Object Lock bucket or default retention could not be set (see setup line)")
        cfg = c.get_object_lock_configuration(Bucket="s6-locked")["ObjectLockConfiguration"]
        dr = cfg.get("Rule", {}).get("DefaultRetention", {})
        assert (cfg.get("ObjectLockEnabled"), dr.get("Mode"), dr.get("Days")) == ("Enabled", "GOVERNANCE", 1), f"read back {cfg}"
        ch.detail = "bucket with Object Lock; default GOVERNANCE 1 day read back"
    lock_key = f"landing/l/{uuid.uuid4().hex}.json"
    lock_vid = ""
    with Check("T10.put-retention", "scored") as ch:
        lock_vid = c.put_object(Bucket="s6-locked", Key=lock_key, Body=b"locked")["VersionId"]
        ret = c.get_object_retention(Bucket="s6-locked", Key=lock_key, VersionId=lock_vid)["Retention"]
        assert ret.get("Mode") == "GOVERNANCE", f"retention {ret}"
        ch.detail = f"put with the default checksum; retention {ret.get('Mode')} until {ret.get('RetainUntilDate')}"
    with Check("T10.no-checksum", "scored") as ch:
        sent: list[dict[str, str]] = []
        c2 = s3client(request_checksum_calculation="when_required")
        c2.meta.events.register("before-send.s3.PutObject", lambda request, **_: sent.append(dict(request.headers)))
        try:
            c2.put_object(Bucket="s6-locked", Key=f"landing/l/{uuid.uuid4().hex}.json", Body=b"no checksum")
            outcome = "accepted (AWS refuses)"
            ch.status = "FAIL"
        except ClientError as e:
            outcome = f"refused as on AWS: {err(e)}"
        hdrs = {k.lower() for k in sent[-1]} if sent else set()
        leaked = sorted(h for h in hdrs if h == "content-md5" or h.startswith("x-amz-checksum") or h == "x-amz-sdk-checksum-algorithm")
        assert not leaked, f"hook saw checksum headers {leaked}"
        ch.detail = f"no Content-MD5 or checksum header sent (hook); {outcome}"
    with Check("T10.delete-refused", "scored") as ch:
        try:
            c.delete_object(Bucket="s6-locked", Key=lock_key, VersionId=lock_vid)
            raise AssertionError("locked version deleted without bypass")
        except ClientError as e:
            ch.detail = f"refused: {err(e)}"
    with Check("T10.bypass", "scored") as ch:
        c.delete_object(Bucket="s6-locked", Key=lock_key, VersionId=lock_vid, BypassGovernanceRetention=True)
        ch.detail = "deleted with BypassGovernanceRetention"

    # T11 credential modes (static keys already proven by T3 to T5).
    modes: dict[str, str] = {}
    for mode, sts, signing in (("vended", True, False), ("signing", False, True)):
        wh = f"s6-{mode}"
        props: dict[str, str] = {}
        with Check(f"T11.{mode}.warehouse", "INFO") as ch:
            create_warehouse(wh, sts=sts, signing=signing)
            ch.detail = "201 and listed"
        with Check(f"T11.{mode}.pyiceberg", "INFO") as ch:
            cat = catalog(wh, mode)
            cat.create_namespace("probe")
            t = cat.create_table("probe.t", schema=SCHEMA)
            props = t.io.properties
            if mode == "vended":
                assert props.get("s3.session-token"), f"no s3.session-token in FileIO properties: {sorted(props)}"
                assert "s3.access-key-id" in props and props["s3.access-key-id"] != ACCESS, "FileIO uses the root key"
            else:
                assert any(k.startswith("s3.signer") or k == "s3.remote-signing-enabled" for k in props), f"no signer in {sorted(props)}"
            t.append(pa.Table.from_pylist([dict(zip(ARROW_SCHEMA.names, ROWS_1[0]))], schema=ARROW_SCHEMA))
            ch.detail = f"create and append with {type(t.io).__name__}"
        with Check(f"T11.{mode}.duckdb", "INFO") as ch:
            con = duck(secret=False)
            assert con.execute("SELECT count(*) FROM duckdb_secrets()").fetchone()[0] == 0, "DuckDB holds a user secret"
            attach(con, wh, "vended_credentials")
            n = con.execute("SELECT count(*) FROM lk.probe.t").fetchone()[0]
            con.close()
            assert n == 1, f"{n} rows"
            ch.detail = "read 1 row with vended_credentials delegation and no user secret"
        if mode == "vended" and props.get("s3.session-token"):
            # Safety: the vended credential reaches its own table and nothing else.
            with Check("T11.scope.vended", "INFO") as ch:
                vc = boto3.client(
                    "s3", endpoint_url=ENDPOINT, region_name=REGION, aws_access_key_id=props["s3.access-key-id"],
                    aws_secret_access_key=props["s3.secret-access-key"], aws_session_token=props["s3.session-token"],
                    config=Config(s3={"addressing_style": "path"}, retries={"max_attempts": 1}),
                )
                bucket, prefix = t.metadata.location.split("://", 1)[1].split("/", 1)
                n_own = vc.list_objects_v2(Bucket=bucket, Prefix=prefix + "/").get("KeyCount", 0)
                plain_key = cp.get("s6-plain", {}).get("key", "missing")
                allowed = []
                for desc, call in (
                    ("get an object in another bucket", lambda: vc.get_object(Bucket="s6-plain", Key=plain_key)),
                    ("list another warehouse's prefix", lambda: vc.list_objects_v2(Bucket=WAREHOUSE_BUCKET, Prefix="s6-static/")),
                    ("put into another warehouse's prefix", lambda: vc.put_object(Bucket=WAREHOUSE_BUCKET, Key="s6-static/intruder", Body=b"x")),
                ):
                    try:
                        call()
                        allowed.append(desc)
                    except ClientError:
                        pass
                ch.status = "PASS" if not allowed else "FAIL"
                ch.detail = f"own table prefix lists {n_own} keys; outside the table: " + (f"ALLOWED {allowed}" if allowed else "3 of 3 refused")
        ok = all(x["status"] == "PASS" for x in checks if str(x["id"]).startswith(f"T11.{mode}."))
        modes[mode] = "works" if ok else "fails"
    modes["static"] = "works" if all(x["status"] == "PASS" for x in checks if x["id"] in ("T3", "T4", "T5")) else "fails"
    record("T11", "G10", "PASS" if "works" in modes.values() else "FAIL", f"modes {json.dumps(modes)}")

    # T12 DuckDB staging write and read-back.
    stg: dict[str, object] = {}
    with Check("T12", "G13") as ch:
        con = duck(secret=True)
        n = 2_500_000
        src = f"SELECT range AS id, hash(range) % 1000003 AS h, random() AS r FROM range({n})"
        want = con.execute(f"SELECT count(*), sum(h) FROM ({src})").fetchone()
        path = f"s3://{WAREHOUSE_BUCKET}/staging/run1/part-0.parquet"
        con.execute(f"COPY ({src}) TO '{path}' (FORMAT parquet)")
        got = con.execute(f"SELECT count(*), sum(h) FROM read_parquet('s3://{WAREHOUSE_BUCKET}/staging/run1/*.parquet')").fetchone()
        con.close()
        assert tuple(got) == tuple(want), f"read-back {got} != {want}"
        size = c.head_object(Bucket=WAREHOUSE_BUCKET, Key="staging/run1/part-0.parquet")["ContentLength"]
        assert size > 16 * MIB, f"staging file {size} bytes"
        fs = pafs.S3FileSystem(access_key=ACCESS, secret_key=SECRET, endpoint_override=HOSTPORT, scheme="http", region=REGION)
        rows = pq.read_metadata(f"{WAREHOUSE_BUCKET}/staging/run1/part-0.parquet", filesystem=fs).num_rows
        assert rows == n, f"PyArrow reads {rows} rows"
        stg = {"path": path, "rows": n, "sum_h": int(want[1])}
        ch.detail = f"{size / MIB:.1f} MiB written by DuckDB; glob read-back equal; PyArrow reads {rows} rows"
    state["staging"] = stg

    # T13 list and delete.
    with Check("T13", "G14 G15") as ch:
        from concurrent.futures import ThreadPoolExecutor

        keys = [f"fetch/2026/12/{i:05d}.json" for i in range(1050)]
        with ThreadPoolExecutor(16) as ex:
            list(ex.map(lambda k: c.put_object(Bucket="s6-list", Key=k, Body=b"{}"), keys + [f"fetch/2026/11/{i}.json" for i in range(5)]))
        pages, listed = 0, []
        for page in c.get_paginator("list_objects_v2").paginate(Bucket="s6-list", Prefix="fetch/2026/12/", PaginationConfig={"PageSize": 1000}):
            pages += 1
            listed += [o["Key"] for o in page.get("Contents", [])]
        assert sorted(listed) == keys, f"listed {len(listed)} keys, {len(set(listed) - set(keys))} outside the expected set"
        c.delete_object(Bucket="s6-list", Key=keys[0])
        r = c.delete_objects(Bucket="s6-list", Delete={"Objects": [{"Key": k} for k in keys[1:501]], "Quiet": False})
        assert len(r.get("Deleted", [])) == 500 and not r.get("Errors"), f"deleted {len(r.get('Deleted', []))}, errors {r.get('Errors', [])[:2]}"
        left = sum(len(p.get("Contents", [])) for p in c.get_paginator("list_objects_v2").paginate(Bucket="s6-list", Prefix="fetch/2026/12/"))
        assert left == 549, f"{left} keys left"
        ch.detail = f"1050 keys in {pages} pages; delete_object 1; delete_objects 500; 549 left"

    STATE.write_text(json.dumps(state, indent=1, default=str))
    return finish("run.json", versions)


def verify() -> int:
    """T16: after compose down and up, read back what the run wrote."""
    state = json.loads(STATE.read_text())
    c = s3client()
    with Check("T16.table", "G11") as ch:
        con = duck(secret=True)
        attach(con, "s6-static", "none")
        got = [[r[0], r[1].isoformat(), str(r[2]), r[3]] for r in small_rows(con, "lk.s6.obs")]
        n_big = con.execute("SELECT count(*) FROM lk.s6.obs WHERE series_key = 'BIG'").fetchone()[0]
        con.close()
        assert got == state["expected_small"], f"rows differ: {got}"
        assert n_big == BIG_ROWS, f"BIG rows {n_big}"
        ch.detail = f"{len(got)} small rows and {n_big} BIG rows read back"
    with Check("T16.objects", "G11") as ch:
        for v in state["conditional"].values():
            assert c.get_object(Bucket=v["bucket"], Key=v["key"])["Body"].read() == b"first", f"{v['bucket']} object changed"
        ch.detail = f"{len(state['conditional'])} conditional-put objects keep their first bytes"
    with Check("T16.versions", "G11" if state.get("versioning") else "INFO") as ch:
        v = state.get("versioning")
        if not v:
            raise RuntimeError("T9 did not pass, nothing to check")
        n = len(c.list_object_versions(Bucket="s6-versioned", Prefix=v["key"]).get("Versions", []))
        assert n == v["versions"], f"{n} versions listed"
        ch.detail = f"{n} versions still listed"
    with Check("T16.staging", "G11") as ch:
        s = state.get("staging")
        if not s:
            raise RuntimeError("T12 did not pass, nothing to check")
        con = duck(secret=True)
        got = con.execute(f"SELECT count(*), sum(h) FROM read_parquet('{s['path']}')").fetchone()
        con.close()
        assert (got[0], int(got[1])) == (s["rows"], s["sum_h"]), f"staging read-back {got}"
        ch.detail = "staging Parquet reads back"
    return finish("verify.json", {})


def finish(name: str, versions: dict[str, object]) -> int:
    sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    gate_fail = [x["id"] for x in checks if x["status"] == "FAIL" and str(x["gate"]).startswith("G")]
    (OUT / name).write_text(
        json.dumps({"candidate": CANDIDATE, "run_py_sha256": sha, "versions": versions, "checks": checks, "gate_failures": gate_fail}, indent=1)
    )
    print(f"run_py_sha256={sha}", flush=True)
    print(f"gate_failures={gate_fail}", flush=True)
    return 1 if gate_fail else 0


def probe() -> int:
    """T14 probe: signed ListBuckets every 0.2 s until one succeeds; prints `ok <unix time>`."""
    c = s3client(connect_timeout=0.5, read_timeout=2, retries={"max_attempts": 1})
    print("probing", flush=True)
    t_end = time.time() + 120
    while time.time() < t_end:
        try:
            c.list_buckets()
            print("ok", time.time(), flush=True)
            return 0
        except Exception as e:  # noqa: BLE001  not ready yet
            last = err(e)
            time.sleep(0.2)
    print("timeout", last, flush=True)
    return 1


if __name__ == "__main__":
    if "--probe" in sys.argv:
        sys.exit(probe())
    try:
        sys.exit(verify() if "--verify" in sys.argv else main_run())
    except Exception:  # noqa: BLE001  harness error, distinct from a failed check
        traceback.print_exc()
        sys.exit(2)
