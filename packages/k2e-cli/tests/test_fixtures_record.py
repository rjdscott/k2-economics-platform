"""M0.8a: the fixture recorder, tested with a fake fetcher. No test touches the network."""

import io
import json
import re
import urllib.error
import urllib.request
from datetime import UTC, datetime
from http.client import HTTPMessage
from pathlib import Path
from typing import Any, ClassVar, Self

import pytest
from k2e_cli import fixtures
from k2e_cli import main as main_module
from k2e_cli.fixtures import (
    HEADER_ALLOWLIST,
    MAX_READ_BYTES,
    FetchResult,
    RecordError,
    record_fixture,
    scrub_headers,
    user_agent,
)
from k2e_cli.main import main

URL = "https://example.test/data.csv?startPeriod=2024"
CSV = "series,value\nA,1\nB,2\nA,3\n"
NOW = datetime(2026, 1, 1, tzinfo=UTC)


class FakeFetcher:
    """Records calls; returns a canned response."""

    def __init__(
        self,
        body: bytes = CSV.encode(),
        status: int = 200,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.calls: list[tuple[str, str]] = []
        self._result = FetchResult(status, headers or {"Content-Type": "text/csv"}, body)

    def __call__(self, url: str, agent: str) -> FetchResult:
        self.calls.append((url, agent))
        return self._result


def rec(
    tmp_path: Path,
    *,
    source: str = "abs",
    url: str = URL,
    name: str = "x.csv",
    fetch: fixtures.Fetcher | None = None,
    **kw: object,
) -> Path:
    return record_fixture(
        root=tmp_path,
        source=source,
        url=url,
        name=name,
        fetch=fetch or FakeFetcher(),
        now=NOW,
        **kw,  # type: ignore[arg-type]  # forwards optional keyword args under test
    )


def sidecar_of(tmp_path: Path) -> dict[str, object]:
    data: dict[str, object] = json.loads((tmp_path / "abs" / "x.csv.sidecar.json").read_text())
    return data


def test_scrub_keeps_only_allowlisted_headers() -> None:
    raw = {
        "Content-Type": "text/csv",
        "ETag": "abc",
        "Set-Cookie": "s=1",
        "Cookie": "c=1",
        "Authorization": "Bearer t",
        "Proxy-Authorization": "x",
        "X-Api-Key": "k",
        "Server": "nginx",
    }
    assert scrub_headers(raw) == {"content-type": "text/csv", "etag": "abc"}
    assert not {"set-cookie", "cookie", "authorization"} & HEADER_ALLOWLIST


def test_sidecar_records_request_kept_headers_and_trim(tmp_path: Path) -> None:
    fetch = FakeFetcher(headers={"Content-Type": "text/csv", "Set-Cookie": "s=1"})
    path = rec(tmp_path, fetch=fetch)
    sidecar = sidecar_of(tmp_path)
    assert path.read_bytes() == CSV.encode()
    assert sidecar["request"] == {"method": "GET", "url": URL, "user_agent": user_agent()}
    assert sidecar["response_headers"] == {"content-type": "text/csv"}
    assert sidecar["trim"] == {"request_params": {"startPeriod": "2024"}}
    assert sidecar["synthetic"] is False
    on_disk = (tmp_path / "abs" / "x.csv.sidecar.json").read_text().lower()
    assert "cookie" not in on_disk


def test_csv_row_filter_trims(tmp_path: Path) -> None:
    path = rec(tmp_path, row_filters={"series": "A"})
    assert path.read_text() == "series,value\nA,1\nA,3\n"
    trim = sidecar_of(tmp_path)["trim"]
    assert isinstance(trim, dict)
    assert trim["csv_row_filter"] == {"equals": {"series": "A"}, "header_row": 0}


def test_row_filter_unknown_column_refused(tmp_path: Path) -> None:
    with pytest.raises(RecordError, match="not in header"):
        rec(tmp_path, row_filters={"nope": "A"})
    assert not (tmp_path / "abs").exists()


def test_row_filter_header_row_beyond_end(tmp_path: Path) -> None:
    with pytest.raises(RecordError, match="beyond"):
        rec(tmp_path, row_filters={"series": "A"}, header_row=99)


def test_row_filter_header_row_keeps_preamble(tmp_path: Path) -> None:
    body = b"Title\nseries,value\nA,1\nB,2\n"
    path = rec(tmp_path, fetch=FakeFetcher(body=body), row_filters={"series": "B"}, header_row=1)
    assert path.read_text() == "Title\nseries,value\nB,2\n"


@pytest.mark.parametrize(
    ("body", "kept"),
    [
        (b"series,value\r\nA,1\r\nB,2\r\nA,3\r\n", b"series,value\r\nA,1\r\nA,3\r\n"),
        (b'"series","value"\n"A","1"\n"B","2"\n', b'"series","value"\n"A","1"\n'),
        (b"\xef\xbb\xbfseries,value\nA,1\nB,2\n", b"\xef\xbb\xbfseries,value\nA,1\n"),
        (
            b'series,note\r\nA,"two\r\nlines"\r\nB,"x\ny"\r\nA,"a ""quote"""\r\n',
            b'series,note\r\nA,"two\r\nlines"\r\nA,"a ""quote"""\r\n',
        ),
        (b"series,value\nA,1\nB,2\nA,3", b"series,value\nA,1\nA,3"),
    ],
    ids=["CRLF", "quoted fields", "BOM", "embedded line breaks", "no final line break"],
)
def test_row_filter_keeps_the_publisher_bytes(tmp_path: Path, body: bytes, kept: bytes) -> None:
    """R-008: a trim selects whole records of the original bytes and copies them unchanged, so
    parsers are tested on the publisher's line endings, quoting and BOM (rule 7)."""
    path = rec(tmp_path, fetch=FakeFetcher(body=body), row_filters={"series": "A"})
    assert path.read_bytes() == kept
    assert sidecar_of(tmp_path)["size_bytes"] == len(kept)


def test_row_filter_refuses_csv_it_cannot_parse(tmp_path: Path) -> None:
    body = b"series,value\nA," + b"x" * 200_000 + b"\n"  # a field over the csv module's limit
    with pytest.raises(RecordError, match="CSV"):
        rec(tmp_path, fetch=FakeFetcher(body=body), row_filters={"series": "A"})


def test_parse_row_filters() -> None:
    assert fixtures.parse_row_filters(["a=1", "b=x=y"]) == {"a": "1", "b": "x=y"}
    with pytest.raises(RecordError):
        fixtures.parse_row_filters(["nonsense"])


def test_user_agent_has_repository_url_and_no_email() -> None:
    ua = user_agent()
    assert re.fullmatch(r"k2e/\S+ \(\+https://github\.com/\S+\)", ua)
    assert "@" not in ua


def test_user_agent_is_sent(tmp_path: Path) -> None:
    fetch = FakeFetcher()
    rec(tmp_path, fetch=fetch)
    assert fetch.calls == [(URL, user_agent())]


def test_non_https_refused_before_fetch(tmp_path: Path) -> None:
    fetch = FakeFetcher()
    for url in ("http://x.test/a", "file:///etc/passwd", "ftp://x.test/a", "https:///nohost"):
        with pytest.raises(RecordError, match="https"):
            rec(tmp_path, url=url, fetch=fetch)
    assert fetch.calls == []


@pytest.mark.parametrize(
    "url",
    [
        "https://user:SECRET@192.0.2.1/a.csv",
        "https://SECRET@192.0.2.1/a.csv",
        "https://example.test/a.csv?api_key=SECRET",
        "https://example.test/a.csv?startPeriod=2024&ACCESS_TOKEN=SECRET",
        "https://example.test/a.csv?X-Amz-Signature=SECRET",
        "https://example.test/a.csv?password=SECRET",
        "https://example.test/a.csv?auth=SECRET",
        "https://example.test/a.csv?client_secret=SECRET",
        "https://example.test/a.csv?Credential=SECRET",
    ],
)
def test_url_with_credentials_is_refused_before_fetch(tmp_path: Path, url: str) -> None:
    """R-007: sidecars are committed to a public repository, so a URL carrying userinfo or a
    credential-like query parameter is refused, not recorded, and the error does not echo it."""
    fetch = FakeFetcher()
    with pytest.raises(RecordError, match="credential") as info:
        rec(tmp_path, url=url, fetch=fetch)
    assert "SECRET" not in str(info.value)
    assert fetch.calls == []
    assert not (tmp_path / "abs").exists()


@pytest.mark.parametrize(
    "name",
    [
        "../x",
        "a/../../x",
        "/etc/passwd",
        "a/b",
        "..",
        ".hidden",
        # R-006: a name that is another fixture's sidecar, or too long for its sidecar.
        "x.csv.sidecar.json",
        "a" * 129,
        "a" * 250,
    ],
    ids=lambda name: name if len(name) < 20 else f"{len(name)} characters",
)
def test_name_cannot_escape(tmp_path: Path, name: str) -> None:
    fetch = FakeFetcher()
    with pytest.raises(RecordError, match="invalid name"):
        rec(tmp_path, name=name, fetch=fetch)
    assert fetch.calls == []


@pytest.mark.parametrize("source", ["..", "/abs", "a/b", "A", ""])
def test_source_cannot_escape(tmp_path: Path, source: str) -> None:
    with pytest.raises(RecordError, match="invalid source"):
        rec(tmp_path, source=source)


def test_symlinked_source_dir_cannot_escape(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    root = tmp_path / "golden"
    root.mkdir()
    (root / "abs").symlink_to(outside)
    with pytest.raises(RecordError, match="escapes"):
        rec(root)
    assert list(outside.iterdir()) == []


def test_longest_name_is_recorded(tmp_path: Path) -> None:
    rec(tmp_path, name="a" * 128)
    assert (tmp_path / "abs" / ("a" * 128 + ".sidecar.json")).exists()


@pytest.mark.parametrize("which", ["x.csv", "x.csv.sidecar.json"])
@pytest.mark.parametrize("target", ["outside", "inside"])
def test_symlink_at_either_output_path_is_refused(tmp_path: Path, which: str, target: str) -> None:
    """R-006: a dangling symlink at the payload or sidecar path is refused before the fetch,
    whether it points outside the golden root or at another file inside it."""
    root = tmp_path / "golden"
    (root / "abs").mkdir(parents=True)
    pointed = tmp_path / "outside.json" if target == "outside" else root / "abs" / "other.csv"
    (root / "abs" / which).symlink_to(pointed)
    fetch = FakeFetcher()
    with pytest.raises(RecordError, match="symlink"):
        rec(root, fetch=fetch)
    assert fetch.calls == []
    assert not pointed.exists()
    assert sorted(p.name for p in (root / "abs").iterdir()) == [which]


@pytest.mark.parametrize("which", ["x.csv", "x.csv.sidecar.json"])
def test_file_created_during_the_fetch_is_kept_and_nothing_partial_is_left(
    tmp_path: Path, which: str
) -> None:
    """R-006: creation is exclusive, so a file that appears after the early check is neither
    overwritten nor left beside half a fixture."""
    theirs = tmp_path / "abs" / which

    def fetch(url: str, agent: str) -> FetchResult:
        theirs.parent.mkdir(parents=True, exist_ok=True)
        theirs.write_bytes(b"theirs")
        return FetchResult(200, {"Content-Type": "text/csv"}, CSV.encode())

    with pytest.raises(RecordError, match="already exists"):
        rec(tmp_path, fetch=fetch)
    assert theirs.read_bytes() == b"theirs"
    assert [p.name for p in theirs.parent.iterdir()] == [which]


def test_no_payload_is_left_when_writing_the_sidecar_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R-006: any failure, such as a full disk, removes what this call created."""
    real_open = Path.open

    def full_disk(path: Path, *args: Any, **kwargs: Any) -> Any:  # Any: Path.open's own types
        if path.name.endswith(".sidecar.json"):
            raise OSError(28, "No space left on device")
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", full_disk)
    with pytest.raises(OSError, match="No space"):
        rec(tmp_path)
    assert list((tmp_path / "abs").iterdir()) == []


def test_read_cap_and_bad_status(tmp_path: Path) -> None:
    with pytest.raises(RecordError, match="read cap"):
        rec(tmp_path, fetch=FakeFetcher(body=b"x" * (MAX_READ_BYTES + 1)))
    with pytest.raises(RecordError, match="status 404"):
        rec(tmp_path, fetch=FakeFetcher(status=404))


def test_over_1mb_needs_reason(tmp_path: Path) -> None:
    big = b"x" * (1024 * 1024 + 1)
    with pytest.raises(RecordError, match="1 MB"):
        rec(tmp_path, fetch=FakeFetcher(body=big))
    assert not (tmp_path / "abs").exists()
    rec(tmp_path, fetch=FakeFetcher(body=big), size_reason="structure message is one file")
    assert sidecar_of(tmp_path)["size_reason"] == "structure message is one file"


def test_no_overwrite(tmp_path: Path) -> None:
    rec(tmp_path)
    with pytest.raises(RecordError, match="already exists"):
        rec(tmp_path)


def test_no_trim_is_recorded(tmp_path: Path) -> None:
    rec(tmp_path, url="https://example.test/a.csv")
    assert sidecar_of(tmp_path)["trim"] == {"method": "none"}


def test_non_utf8_with_row_filter_refused(tmp_path: Path) -> None:
    with pytest.raises(RecordError, match="UTF-8"):
        rec(tmp_path, fetch=FakeFetcher(body=b"\xff\xfe"), row_filters={"a": "b"})


def test_cli_fails_closed_and_sends_nothing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def boom(*a: object, **k: object) -> None:
        raise AssertionError("network used")

    monkeypatch.setattr(urllib.request.OpenerDirector, "open", boom)
    assert main(["fixtures", "record", "abs", URL, "--name", "x.csv"]) == 2
    assert "M0.8b" in capsys.readouterr().err


def test_cli_records_when_enabled(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(main_module, "RECORDING_ENABLED", True)
    monkeypatch.setattr(main_module, "GOLDEN_ROOT", tmp_path)
    monkeypatch.setattr(main_module, "urllib_fetcher", FakeFetcher())
    args = ["fixtures", "record", "abs", URL, "--name", "x.csv", "--row-filter", "series=B"]
    assert main(args) == 0
    assert (tmp_path / "abs" / "x.csv").read_text() == "series,value\nB,2\n"
    assert main(args) == 1
    assert "already exists" in capsys.readouterr().err
    assert main(["fixtures", "record", "abs", URL, "--name", "../x"]) == 1


def test_cli_without_subcommand_ok() -> None:
    assert main([]) == 0


class _Resp:
    status = 200
    headers: ClassVar[dict[str, str]] = {"Content-Type": "text/csv"}

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *a: object) -> None:
        return None

    def read(self, n: int) -> bytes:
        assert n == MAX_READ_BYTES + 1
        return b"ok"


def test_urllib_fetcher_sends_user_agent_and_caps(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[urllib.request.Request] = []

    def fake_open(self: object, req: urllib.request.Request, timeout: float) -> _Resp:
        seen.append(req)
        return _Resp()

    monkeypatch.setattr(urllib.request.OpenerDirector, "open", fake_open)
    out = fixtures.urllib_fetcher(URL, "k2e/test")
    assert out.body == b"ok"
    assert seen[0].get_header("User-agent") == "k2e/test"


def test_redirect_to_http_refused() -> None:
    req = urllib.request.Request(URL)
    with pytest.raises(urllib.error.URLError):
        fixtures._HttpsOnlyRedirects().redirect_request(
            req,
            io.BytesIO(),
            302,
            "Found",
            HTTPMessage(),
            "http://x.test/",
        )


def test_redirect_to_https_allowed() -> None:
    req = urllib.request.Request(URL)
    new = fixtures._HttpsOnlyRedirects().redirect_request(
        req, io.BytesIO(), 302, "Found", HTTPMessage(), "https://x.test/b"
    )
    assert new is not None
    assert new.full_url == "https://x.test/b"
