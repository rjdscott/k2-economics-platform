"""Record a golden fixture: fetch, trim, scrub headers, write payload plus sidecar (DESIGN 12.5).

The core (`record_fixture`) is pure apart from the writes it makes under the golden root; the
fetcher is injected, so tests never touch the network. Invariants:

- only `https` URLs without credentials are fetched and recorded (`checked_url`), and a
  redirect is followed only to `https` on the same host;
- only a 200 response is recorded, and the body read is capped;
- only allowlisted response headers reach disk, each with one single-line value;
- a trim copies whole records of the publisher's bytes, never re-serialises them;
- the payload and sidecar paths stay inside the golden root, through no symlink, at write time
  as well as before the fetch, and are created together and exclusively; no fixture name
  differs only by case from another file in its directory;
- a file over 1 MB (1,000,000 bytes) is written only with a stated reason.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator, Mapping
from contextlib import suppress
from dataclasses import dataclass
from datetime import UTC, datetime
from http.client import HTTPMessage
from importlib.metadata import version
from pathlib import Path
from typing import IO
from urllib.parse import SplitResult, parse_qsl, urlsplit

REPOSITORY_URL = "https://github.com/rjdscott/k2-economics-platform"  # O20: contact, no email
MAX_READ_BYTES = 5 * 1024 * 1024
MAX_FIXTURE_BYTES = 1_000_000  # rule 7's "1 MB", decimal: 1,000,000 bytes, not 1 MiB
MAX_NAME_LENGTH = 128  # the name plus SIDECAR_SUFFIX stays well under the 255-byte name limit
SIDECAR_SUFFIX = ".sidecar.json"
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
_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9_-])?")  # no trailing dot
# Query parameter names that may carry a credential; a substring match, so it fails closed.
_CREDENTIAL = re.compile(r"key|token|secret|sig|pass|auth|credential|session|cookie", re.IGNORECASE)


class RecordError(Exception):
    """A recording request that must be refused."""


@dataclass(frozen=True)
class FetchResult:
    """What a fetcher returns: status, raw response headers, body (at most the read cap + 1),
    and the URL the body came from after redirects, when the fetcher knows it."""

    status: int
    headers: Mapping[str, str]
    body: bytes
    final_url: str | None = None


Fetcher = Callable[[str, str], FetchResult]  # (url, user_agent) -> result


def user_agent() -> str:
    """The publisher-facing User-Agent: project, version and repository URL, never an email."""
    return f"k2e/{version('k2e-cli')} (+{REPOSITORY_URL})"


def scrub_headers(headers: Mapping[str, str]) -> dict[str, str]:
    """Keep only allowlisted headers (names lowercased); everything else is dropped.

    Invariant: each kept header has one single-line value. Case variants of a name with the
    same value merge; two values, or a value with a line break (a folded header can carry
    another header's text), raise RecordError.
    """
    kept: dict[str, str] = {}
    for name, value in headers.items():
        key = name.lower()
        if key in HEADER_ALLOWLIST:
            if "\r" in value or "\n" in value or kept.get(key, value) != value:
                raise RecordError(f"refusing a folded or multi-valued {key} header")
            kept[key] = value
    return kept


def checked_url(url: str) -> SplitResult:
    """Refuse a URL that must be neither fetched nor recorded: not `https`, no host, userinfo, or
    a query parameter whose name looks like a credential (`_CREDENTIAL`).

    Refused, not redacted: the sidecar records exactly the request that was sent, and a request
    that needs a credential is not one this public repository records (rule 12). The error
    names the parameter, never its value.
    """
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        raise RecordError("only https URLs are recorded")
    if "@" in parts.netloc:
        raise RecordError("refusing a URL with userinfo credentials")
    query = parse_qsl(parts.query, keep_blank_values=True)
    if names := sorted({name for name, _ in query if _CREDENTIAL.search(name)}):
        raise RecordError(f"refusing credential-like query parameters: {', '.join(names)}")
    return parts


def parse_row_filters(specs: list[str]) -> dict[str, str]:
    """Parse `COLUMN=VALUE` strings; raises RecordError on a malformed spec."""
    out: dict[str, str] = {}
    for spec in specs:
        col, sep, val = spec.partition("=")
        if not sep or not col:
            raise RecordError(f"row filter must be COLUMN=VALUE, got {spec!r}")
        out[col] = val
    return out


def trim_csv(data: bytes, filters: Mapping[str, str], header_row: int = 0) -> bytes:
    """Keep the records up to the header, then only the records matching every filter.

    Invariant: the output is whole records of `data`, byte for byte: line endings, quoting, a
    UTF-8 BOM and line breaks inside quoted fields are kept as the publisher wrote them. Parsing
    only decides which records to keep, with the BOM set aside for matching. Raises RecordError
    for a payload that is not UTF-8 CSV.
    """
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise RecordError("row filter needs a UTF-8 CSV payload") from exc
    bom = "﻿" if text.startswith("﻿") else ""
    taken: list[str] = []  # the physical lines the reader has read since its last record

    def lines() -> Iterator[str]:
        for line in io.StringIO(text[len(bom) :], newline=""):  # endings kept as written
            taken.append(line)
            yield line

    records: list[tuple[list[str], str]] = []  # (fields, original text)
    try:
        for fields in csv.reader(lines()):  # reads no line beyond the record it returns
            records.append((fields, "".join(taken)))
            taken.clear()
    except csv.Error as exc:
        raise RecordError(f"row filter cannot parse the CSV: {exc}") from exc
    if header_row >= len(records):
        raise RecordError("header row index is beyond the end of the CSV")
    header = records[header_row][0]
    missing = [c for c in filters if c not in header]
    if missing:
        raise RecordError(f"row filter column not in header: {', '.join(missing)}")
    idx = {c: header.index(c) for c in filters}
    kept = [raw for _, raw in records[: header_row + 1]] + [
        raw
        for fields, raw in records[header_row + 1 :]
        if all(len(fields) > i and fields[i] == filters[c] for c, i in idx.items())
    ]
    return (bom + "".join(kept)).encode("utf-8")


def _output_paths(root: Path, source: str, name: str) -> tuple[Path, Path]:
    """The payload and sidecar paths, checked before the fetch: under the resolved root,
    through no symlink, and not differing only by case from a file already there.

    `resolve()` follows every symlink on the way, a dangling one included, so a path equal to
    its own resolution has none and stays under the root. `_create_all` holds the same
    invariant at write time.
    """
    if not _SLUG.fullmatch(source):
        raise RecordError(f"invalid source {source!r}")
    if (
        not _NAME.fullmatch(name)
        or len(name) > MAX_NAME_LENGTH
        or name.casefold().endswith(SIDECAR_SUFFIX)
    ):
        raise RecordError(
            f"invalid name {name!r}: at most {MAX_NAME_LENGTH} characters, no path separators, "
            f"'..', absolute paths, trailing dot or {SIDECAR_SUFFIX!r} ending in any case"
        )
    base = root.resolve()
    paths = base / source / name, base / source / (name + SIDECAR_SUFFIX)
    if any(path.resolve() != path for path in paths):
        raise RecordError(
            "output path escapes the golden fixtures directory or goes through a symlink"
        )
    if paths[0].parent.is_dir():
        _refuse_case_variants(os.listdir(paths[0].parent), [p.name for p in paths])
    return paths


def _refuse_case_variants(entries: list[str], names: list[str]) -> None:
    """Refuse a name that differs only by case from an entry, since the two would collide on a
    case-insensitive checkout. An exact match is left to the exclusive creation."""
    folded = {name.casefold() for name in names}
    if clash := sorted(e for e in entries if e.casefold() in folded and e not in names):
        raise RecordError(f"{names[0]} differs only by case from existing {', '.join(clash)}")


def _create_all(root: Path, source: str, files: list[tuple[str, bytes]]) -> None:
    """Create every file in `<root>/<source>` exclusively, or none.

    Containment is held at write time, whatever changed during the fetch: the resolved root is
    opened once, and the source directory and each file are opened relative to it with
    O_NOFOLLOW, so no symlink below the root is followed; O_EXCL refuses an existing file.
    The window left is the root path and its ancestors, resolved once by the caller and then
    opened, which are repository directories, not ones the recorder writes. On any failure the
    files this call created are removed, by name in the directory it holds open.
    """
    root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        with suppress(FileExistsError):
            os.mkdir(source, dir_fd=root_fd)
        try:
            dir_fd = os.open(source, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root_fd)
        except OSError as exc:  # ELOOP or ENOTDIR: a symlink, or no directory, in its place
            raise RecordError(
                f"output directory {source} goes through a symlink or is not a directory"
            ) from exc
    finally:
        os.close(root_fd)
    created: list[str] = []
    try:
        _refuse_case_variants(os.listdir(dir_fd), [name for name, _ in files])
        for name, data in files:
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
            fd = os.open(name, flags, 0o666, dir_fd=dir_fd)
            created.append(name)
            with os.fdopen(fd, "wb") as out:
                out.write(data)
    except BaseException as exc:
        for name in created:
            with suppress(FileNotFoundError):
                os.unlink(name, dir_fd=dir_fd)
        if isinstance(exc, FileExistsError):
            raise RecordError(f"{exc.filename} already exists; refusing to overwrite") from exc
        raise
    finally:
        os.close(dir_fd)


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

    Side effects: creates the source directory and two files, both or neither, never
    overwriting. Returns the payload path. Raises RecordError on any refusal; the name and
    paths are checked before the fetch.
    """
    parts = checked_url(url)
    payload_path, sidecar_path = _output_paths(root, source, name)
    if payload_path.exists() or sidecar_path.exists():
        raise RecordError(f"{name} already exists; refusing to overwrite")

    agent = user_agent()
    result = fetch(url, agent)
    if result.status != 200:  # 204 has no body and 206 is part of one
        raise RecordError(f"unexpected HTTP status {result.status}")
    if len(result.body) > MAX_READ_BYTES:
        raise RecordError(f"response exceeds the {MAX_READ_BYTES} byte read cap")
    request = {"method": "GET", "url": url, "user_agent": agent}
    if result.final_url is not None and result.final_url != url:
        checked_url(result.final_url)
        request["final_url"] = result.final_url

    body = result.body
    response_headers = scrub_headers(result.headers)
    trim: dict[str, object] = {}
    params = dict(parse_qsl(parts.query))
    if params:
        trim["request_params"] = params
    if row_filters:
        body = trim_csv(body, row_filters, header_row)
        trim["csv_row_filter"] = {"equals": dict(row_filters), "header_row": header_row}
        response_headers.pop("content-length", None)  # it gives the untrimmed size
    if not trim:
        trim["method"] = "none"

    size_reason = (size_reason or "").strip() or None
    if len(body) > MAX_FIXTURE_BYTES and not size_reason:
        raise RecordError("fixture exceeds 1 MB; trim further or give --size-reason")

    sidecar: dict[str, object] = {
        "source": source,
        "synthetic": False,
        "request": request,
        "response_headers": response_headers,
        "trim": trim,
        "sha256": hashlib.sha256(body).hexdigest(),
        "size_bytes": len(body),
        "recorded_at": (now or datetime.now(UTC)).isoformat(),
    }
    if size_reason:
        sidecar["size_reason"] = size_reason

    base = payload_path.parent.parent
    base.mkdir(parents=True, exist_ok=True)
    sidecar_bytes = (json.dumps(sidecar, indent=2, sort_keys=True) + "\n").encode("utf-8")
    _create_all(base, source, [(payload_path.name, body), (sidecar_path.name, sidecar_bytes)])
    return payload_path


class _HttpsOnlyRedirects(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to `https` on the same host, so no request reaches a host whose
    access terms were not the ones checked. Each hop is compared with the one before it."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: HTTPMessage,
        newurl: str,
    ) -> urllib.request.Request | None:
        new = urlsplit(newurl)
        if new.scheme != "https":
            raise urllib.error.URLError("refusing redirect to a non-https URL")
        if new.hostname != urlsplit(req.full_url).hostname:
            raise urllib.error.URLError("refusing redirect to another host")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def urllib_fetcher(url: str, agent: str, timeout: float = 30.0) -> FetchResult:
    """Real fetcher (stdlib). Sends one GET; reads at most the cap plus one byte. Raises
    RecordError for an allowlisted header sent more than once, which a mapping would hide."""
    opener = urllib.request.build_opener(_HttpsOnlyRedirects)
    request = urllib.request.Request(url, headers={"User-Agent": agent}, method="GET")
    with opener.open(request, timeout=timeout) as resp:
        names = [name.lower() for name in resp.headers]  # every line, repeats included
        if repeated := sorted({n for n in names if names.count(n) > 1} & HEADER_ALLOWLIST):
            raise RecordError(f"refusing a multi-valued {', '.join(repeated)} header")
        body: bytes = resp.read(MAX_READ_BYTES + 1)
        return FetchResult(resp.status, dict(resp.headers.items()), body, resp.url)
