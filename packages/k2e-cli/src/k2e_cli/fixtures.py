"""Record a golden fixture: fetch, trim, scrub headers, write payload plus sidecar (DESIGN 12.5).

The core (`record_fixture`) is pure apart from the writes it makes under the golden root; the
fetcher is injected, so tests never touch the network. Invariants: only `https` URLs are
fetched; the body read is capped; only allowlisted response headers reach disk; the output path
stays inside the golden root; a file over 1 MB is written only with a stated reason.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from http.client import HTTPMessage
from importlib.metadata import version
from pathlib import Path
from typing import IO
from urllib.parse import parse_qsl, urlsplit

REPOSITORY_URL = "https://github.com/rjdscott/k2-economics-platform"  # O20: contact, no email
MAX_READ_BYTES = 5 * 1024 * 1024
MAX_FIXTURE_BYTES = 1024 * 1024
HEADER_ALLOWLIST = frozenset(
    {
        "cache-control",
        "content-encoding",
        "content-language",
        "content-length",
        "content-type",
        "date",
        "etag",
        "expires",
        "last-modified",
    }
)
_SLUG = re.compile(r"[a-z0-9][a-z0-9_-]*")
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


class RecordError(Exception):
    """A recording request that must be refused."""


@dataclass(frozen=True)
class FetchResult:
    """What a fetcher returns: status, raw response headers, body (at most the read cap + 1)."""

    status: int
    headers: Mapping[str, str]
    body: bytes


Fetcher = Callable[[str, str], FetchResult]  # (url, user_agent) -> result


def user_agent() -> str:
    """The publisher-facing User-Agent: project, version and repository URL, never an email."""
    return f"k2e/{version('k2e-cli')} (+{REPOSITORY_URL})"


def scrub_headers(headers: Mapping[str, str]) -> dict[str, str]:
    """Keep only allowlisted headers (names lowercased); everything else is dropped."""
    return {k.lower(): v for k, v in headers.items() if k.lower() in HEADER_ALLOWLIST}


def parse_row_filters(specs: list[str]) -> dict[str, str]:
    """Parse `COLUMN=VALUE` strings; raises RecordError on a malformed spec."""
    out: dict[str, str] = {}
    for spec in specs:
        col, sep, val = spec.partition("=")
        if not sep or not col:
            raise RecordError(f"row filter must be COLUMN=VALUE, got {spec!r}")
        out[col] = val
    return out


def trim_csv(text: str, filters: Mapping[str, str], header_row: int = 0) -> str:
    """Keep rows up to the header, then only rows matching every filter. Output uses LF."""
    rows = list(csv.reader(io.StringIO(text)))
    if header_row >= len(rows):
        raise RecordError("header row index is beyond the end of the CSV")
    header = rows[header_row]
    missing = [c for c in filters if c not in header]
    if missing:
        raise RecordError(f"row filter column not in header: {', '.join(missing)}")
    idx = {c: header.index(c) for c in filters}
    kept = rows[: header_row + 1] + [
        r
        for r in rows[header_row + 1 :]
        if all(len(r) > i and r[i] == filters[c] for c, i in idx.items())
    ]
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(kept)
    return buf.getvalue()


def _output_paths(root: Path, source: str, name: str) -> tuple[Path, Path]:
    if not _SLUG.fullmatch(source):
        raise RecordError(f"invalid source {source!r}")
    if not _NAME.fullmatch(name):
        raise RecordError(f"invalid name {name!r}: no path separators, '..' or absolute paths")
    base = root.resolve()
    payload = (base / source / name).resolve()
    if not payload.is_relative_to(base):
        raise RecordError("output path escapes the golden fixtures directory")
    return payload, payload.with_name(name + ".sidecar.json")


def record_fixture(
    *,
    root: Path,
    source: str,
    url: str,
    name: str,
    fetch: Fetcher,
    row_filters: Mapping[str, str] | None = None,
    header_row: int = 0,
    size_reason: str | None = None,
    now: datetime | None = None,
) -> Path:
    """Fetch `url` via `fetch`, trim, scrub, and write `<root>/<source>/<name>` plus a sidecar.

    Side effects: creates the source directory and two files; refuses to overwrite. Returns the
    payload path. Raises RecordError on any refusal, before anything is written.
    """
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        raise RecordError("only https URLs are recorded")
    payload_path, sidecar_path = _output_paths(root, source, name)
    if payload_path.exists() or sidecar_path.exists():
        raise RecordError(f"{name} already exists; refusing to overwrite")

    agent = user_agent()
    result = fetch(url, agent)
    if not 200 <= result.status < 300:
        raise RecordError(f"unexpected HTTP status {result.status}")
    if len(result.body) > MAX_READ_BYTES:
        raise RecordError(f"response exceeds the {MAX_READ_BYTES} byte read cap")

    body = result.body
    trim: dict[str, object] = {}
    params = dict(parse_qsl(parts.query))
    if params:
        trim["request_params"] = params
    if row_filters:
        try:
            body = trim_csv(body.decode("utf-8"), row_filters, header_row).encode("utf-8")
        except UnicodeDecodeError as exc:
            raise RecordError("row filter needs a UTF-8 CSV payload") from exc
        trim["csv_row_filter"] = {"equals": dict(row_filters), "header_row": header_row}
    if not trim:
        trim["method"] = "none"

    if len(body) > MAX_FIXTURE_BYTES and not size_reason:
        raise RecordError("fixture exceeds 1 MB; trim further or give --size-reason")

    sidecar: dict[str, object] = {
        "source": source,
        "synthetic": False,
        "request": {"method": "GET", "url": url, "user_agent": agent},
        "response_headers": scrub_headers(result.headers),
        "trim": trim,
        "sha256": hashlib.sha256(body).hexdigest(),
        "size_bytes": len(body),
        "recorded_at": (now or datetime.now(UTC)).isoformat(),
    }
    if size_reason:
        sidecar["size_reason"] = size_reason

    payload_path.parent.mkdir(parents=True, exist_ok=True)
    payload_path.write_bytes(body)
    sidecar_path.write_text(json.dumps(sidecar, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload_path


class _HttpsOnlyRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: HTTPMessage,
        newurl: str,
    ) -> urllib.request.Request | None:
        if urlsplit(newurl).scheme != "https":
            raise urllib.error.URLError("refusing redirect to a non-https URL")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def urllib_fetcher(url: str, agent: str, timeout: float = 30.0) -> FetchResult:
    """Real fetcher (stdlib). Sends one GET; reads at most the cap plus one byte."""
    opener = urllib.request.build_opener(_HttpsOnlyRedirects)
    request = urllib.request.Request(url, headers={"User-Agent": agent}, method="GET")
    with opener.open(request, timeout=timeout) as resp:
        body: bytes = resp.read(MAX_READ_BYTES + 1)
        return FetchResult(resp.status, dict(resp.headers.items()), body)
