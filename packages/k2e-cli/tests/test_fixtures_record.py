"""M0.8a: the fixture recorder, tested with a fake fetcher. No test touches the network."""

import io
import json
import os
import re
import urllib.error
import urllib.request
import urllib.response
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


def test_scrub_merges_case_variants_with_one_value() -> None:
    assert scrub_headers({"ETag": '"a"', "etag": '"a"'}) == {"etag": '"a"'}


@pytest.mark.parametrize(
    "raw",
    [
        {"ETag": '"a"', "etag": '"b"'},
        {"Content-Type": "text/csv\r\n Set-Cookie: s=1"},  # folded: another header's text
        {"Date": "Thu, 01 Jan 2026 00:00:00 GMT\n"},
    ],
    ids=["two values", "folded", "line break"],
)
def test_scrub_refuses_an_ambiguous_allowlisted_header(raw: dict[str, str]) -> None:
    """R-016: a kept header has exactly one single-line value, so no other header's text can
    ride into the sidecar."""
    with pytest.raises(RecordError, match="header"):
        scrub_headers(raw)


def test_scrub_ignores_a_folded_header_it_drops() -> None:
    assert scrub_headers({"X-Note": "a\r\n b", "ETag": '"a"'}) == {"etag": '"a"'}


@pytest.mark.parametrize(("filters", "kept"), [(None, True), ({"series": "A"}, False)])
def test_content_length_is_kept_only_for_untrimmed_bytes(
    tmp_path: Path, filters: dict[str, str] | None, kept: bool
) -> None:
    headers = {"Content-Type": "text/csv", "Content-Length": str(len(CSV))}
    rec(tmp_path, fetch=FakeFetcher(headers=headers), row_filters=filters)
    response_headers = sidecar_of(tmp_path)["response_headers"]
    assert isinstance(response_headers, dict)
    assert ("content-length" in response_headers) is kept


def test_golden_root_is_the_repository_directory() -> None:
    """R-016: not relative to the working directory."""
    repository = Path(__file__).resolve().parents[3]
    assert main_module.GOLDEN_ROOT == repository / "tests" / "fixtures" / "golden"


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
        # R-031: sidecar look-alikes in any case, and a trailing dot (dropped on Windows).
        "x.Sidecar.json",
        "x.csv.SIDECAR.JSON",
        "trail.",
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
    """R-006: any failure, such as a full disk, removes what this call created. The sidecar
    open fails whichever API the recorder uses, `Path.open` or `os.open`."""
    real_path_open, real_os_open = Path.open, os.open

    def full_disk(path: Path, *args: Any, **kwargs: Any) -> Any:  # Any: Path.open's own types
        if path.name.endswith(".sidecar.json"):
            raise OSError(28, "No space left on device")
        return real_path_open(path, *args, **kwargs)

    def full_disk_os(path: Any, *args: Any, **kwargs: Any) -> int:  # Any: os.open's path types
        if str(path).endswith(".sidecar.json"):
            raise OSError(28, "No space left on device")
        return real_os_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", full_disk)
    monkeypatch.setattr(os, "open", full_disk_os)
    with pytest.raises(OSError, match="No space"):
        rec(tmp_path)
    assert list((tmp_path / "abs").iterdir()) == []


@pytest.mark.parametrize("status", [204, 206, 299])
def test_only_200_is_recorded(tmp_path: Path, status: int) -> None:
    """R-016: 204 has no body and 206 is part of one; neither is a fixture."""
    with pytest.raises(RecordError, match=f"status {status}"):
        rec(tmp_path, fetch=FakeFetcher(status=status))
    assert not (tmp_path / "abs").exists()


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


def test_1_mb_is_1000000_bytes(tmp_path: Path) -> None:
    """R-016: rule 7's "1 MB" is decimal, 1,000,000 bytes, not 1 MiB."""
    rec(tmp_path, fetch=FakeFetcher(body=b"x" * 1_000_000))
    with pytest.raises(RecordError, match="1 MB"):
        rec(tmp_path, name="y.csv", fetch=FakeFetcher(body=b"x" * 1_000_001))


def test_blank_size_reason_is_no_reason(tmp_path: Path) -> None:
    with pytest.raises(RecordError, match="1 MB"):
        rec(tmp_path, fetch=FakeFetcher(body=b"x" * 1_000_001), size_reason=" \t")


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
    url = URL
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


def serve(
    monkeypatch: pytest.MonkeyPatch, routes: dict[str, tuple[int, list[tuple[str, str]], bytes]]
) -> list[str]:
    """Stand in for the network under the real opener (`urllib_fetcher`): each https URL gets
    its canned (status, header lines, body); a plain http request fails the test. Returns the
    URLs requested, in order."""
    sent: list[str] = []

    def https_open(self: object, req: urllib.request.Request) -> urllib.response.addinfourl:
        sent.append(req.full_url)
        status, lines, body = routes[req.full_url]
        headers = HTTPMessage()
        for name, value in lines:
            headers[name] = value  # appends, so a name may repeat as on the wire
        response = urllib.response.addinfourl(io.BytesIO(body), headers, req.full_url, status)
        response.msg = "canned"  # type: ignore[attr-defined]  # read by HTTPErrorProcessor
        return response

    def http_open(self: object, req: urllib.request.Request) -> None:
        raise AssertionError(f"a plain http request was sent to {req.full_url}")

    monkeypatch.setattr(urllib.request.HTTPSHandler, "https_open", https_open)
    monkeypatch.setattr(urllib.request.HTTPHandler, "http_open", http_open)
    return sent


@pytest.mark.parametrize(
    ("location", "refusal"),
    [("http://example.test/data.csv", "non-https"), ("https://cdn.example.test/d.csv", "host")],
    ids=["to http", "to another host"],
)
def test_real_opener_refuses_redirect(
    monkeypatch: pytest.MonkeyPatch, location: str, refusal: str
) -> None:
    """R-016: through the real opener, so removing `_HttpsOnlyRedirects` fails this test."""
    sent = serve(
        monkeypatch,
        {URL: (302, [("Location", location)], b""), location: (200, [], CSV.encode())},
    )
    with pytest.raises(urllib.error.URLError, match=refusal):
        fixtures.urllib_fetcher(URL, "k2e/test")
    assert sent == [URL]


def test_same_host_redirect_is_followed_and_the_final_url_recorded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    final = "https://example.test/v2/data.csv"
    serve(
        monkeypatch,
        {
            URL: (302, [("Location", "/v2/data.csv")], b""),
            final: (200, [("Content-Type", "text/csv")], CSV.encode()),
        },
    )
    path = rec(tmp_path, fetch=fixtures.urllib_fetcher)
    assert path.read_bytes() == CSV.encode()
    request = sidecar_of(tmp_path)["request"]
    assert isinstance(request, dict)
    assert (request["url"], request["final_url"]) == (URL, final)


def test_redirect_to_a_url_with_credentials_is_not_recorded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    final = "https://example.test/data.csv?token=SECRET"
    serve(
        monkeypatch,
        {URL: (302, [("Location", final)], b""), final: (200, [], CSV.encode())},
    )
    with pytest.raises(RecordError, match="credential"):
        rec(tmp_path, fetch=fixtures.urllib_fetcher)
    assert not (tmp_path / "abs").exists()


def test_real_opener_refuses_a_repeated_allowlisted_header(monkeypatch: pytest.MonkeyPatch) -> None:
    serve(monkeypatch, {URL: (200, [("ETag", '"a"'), ("ETag", '"b"')], CSV.encode())})
    with pytest.raises(RecordError, match="etag"):
        fixtures.urllib_fetcher(URL, "k2e/test")


@pytest.mark.parametrize("existed", [True, False], ids=["replaced", "appeared"])
def test_source_directory_swapped_for_a_symlink_during_the_fetch(
    tmp_path: Path, existed: bool
) -> None:
    """R-031: containment holds at write time, not only when checked before the fetch."""
    root, outside = tmp_path / "golden", tmp_path / "outside"
    outside.mkdir()
    (root / "abs").mkdir(parents=True) if existed else root.mkdir()

    def fetch(url: str, agent: str) -> FetchResult:
        if existed:
            (root / "abs").rmdir()
        (root / "abs").symlink_to(outside, target_is_directory=True)
        return FetchResult(200, {"Content-Type": "text/csv"}, CSV.encode())

    with pytest.raises(RecordError, match="symlink"):
        rec(root, fetch=fetch)
    assert list(outside.iterdir()) == []


@pytest.mark.parametrize("existing", ["Data.CSV", "DATA.csv.sidecar.json"])
def test_name_differing_only_by_case_is_refused_before_the_fetch(
    tmp_path: Path, existing: str
) -> None:
    """R-031: `data.csv` beside `Data.CSV` collide on a case-insensitive checkout."""
    (tmp_path / "abs").mkdir()
    (tmp_path / "abs" / existing).write_bytes(b"theirs")
    fetch = FakeFetcher()
    with pytest.raises(RecordError, match="case"):
        rec(tmp_path, name="data.csv", fetch=fetch)
    assert fetch.calls == []
    assert [p.name for p in (tmp_path / "abs").iterdir()] == [existing]


def test_name_differing_only_by_case_from_a_file_made_during_the_fetch(tmp_path: Path) -> None:
    theirs = tmp_path / "abs" / "DATA.CSV"

    def fetch(url: str, agent: str) -> FetchResult:
        theirs.parent.mkdir(parents=True, exist_ok=True)
        theirs.write_bytes(b"theirs")
        return FetchResult(200, {"Content-Type": "text/csv"}, CSV.encode())

    with pytest.raises(RecordError, match="case"):
        rec(tmp_path, name="data.csv", fetch=fetch)
    assert [p.name for p in theirs.parent.iterdir()] == ["DATA.CSV"]
