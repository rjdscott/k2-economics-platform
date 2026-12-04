"""M0.4a: contract models for Source, Dataset and Calendar (DESIGN.md section 5).

The DESIGN.md section 5 examples are the test inputs. They are copied byte for byte into
`examples/` (`test_example_is_verbatim_from_design` keeps them in step with DESIGN.md) and
loaded with ruamel.yaml's default round-trip loader, the loader ADR 0028 chooses for
contracts, so the models are proven against what a contract file actually loads as.
"""

import contextlib
import copy
import re
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from k2e_contracts import models
from pydantic import ValidationError
from ruamel.yaml import YAML

EXAMPLES = Path(__file__).parent / "examples"
DESIGN = Path(__file__).resolve().parents[3] / "docs" / "DESIGN.md"

# Any: a parsed YAML document is heterogeneous by nature; the models under test type it.
Doc = dict[str, Any]
Loc = tuple[str | int, ...]
DROP = object()  # marks a key to delete in `mutated`


def load_text(text: str) -> Doc:
    doc: Doc = YAML().load(text)
    return doc


def load(name: str) -> Doc:
    return load_text((EXAMPLES / name).read_text())


MAX_ABS: Loc = ("quality", "warning", 1, "revision_magnitude", "max_abs")


def base(kind: str) -> Doc:
    """The DESIGN example of `kind`, as the valid starting point of every invalid case."""
    return load(
        {"Source": "source.yaml", "Dataset": "dataset.yaml", "Calendar": "calendar.yaml"}[kind]
    )


def validation_errors(kind: str, doc: Doc) -> list[tuple[Loc, str]]:
    with pytest.raises(ValidationError) as info:
        getattr(models, kind).model_validate(doc)
    return [(error["loc"], error["msg"]) for error in info.value.errors()]


def mutated(doc: Doc, path: Loc, value: object) -> Doc:
    """A deep copy of `doc` with the node at `path` set to `value`, or deleted for DROP."""
    new = copy.deepcopy(doc)
    *parents, last = path
    node: Any = new  # Any: walks dicts and lists alike
    for step in parents:
        node = node[step]
    if value is DROP:
        del node[last]
    else:
        node[last] = value
    return new


def design_yaml_blocks(heading: str) -> list[str]:
    """The fenced YAML blocks under DESIGN.md heading `### {heading}`, in order."""
    section = DESIGN.read_text().split(f"\n### {heading} ", 1)[1].split("\n### ", 1)[0]
    return re.findall(r"```yaml\n(.*?)```", section, re.DOTALL)


@pytest.mark.parametrize(
    ("heading", "index", "name"),
    [
        ("5.2", 0, "source.yaml"),
        ("5.3", 0, "dataset.yaml"),
        ("5.3", 1, "dataset_incremental.yaml"),
        ("5.5", 0, "calendar.yaml"),
    ],
)
def test_example_is_verbatim_from_design(heading: str, index: int, name: str) -> None:
    assert (EXAMPLES / name).read_text() == design_yaml_blocks(heading)[index]


@pytest.mark.parametrize("kind", ["Source", "Dataset", "Calendar"])
def test_valid_example(kind: str) -> None:
    contract = getattr(models, kind).model_validate(base(kind))
    assert contract.kind == kind


def test_source_example_values() -> None:
    source = models.Source.model_validate(load("source.yaml"))
    assert source.id == "abs"
    assert source.archetype == "sdmx"
    assert source.licence.redistribution == "permitted"
    assert source.licence.confirmed_on == date(2026, 12, 4)
    assert source.access_terms.automated_access == "permitted"
    assert source.access_terms.max_requests_per_hour is None
    assert source.politeness.timeout == "PT30S"


def test_dataset_example_values() -> None:
    dataset = models.Dataset.model_validate(base("Dataset"))
    key_order = [dimension.id for dimension in dataset.structure.dimensions]
    assert key_order == ["MEASURE", "INDEX", "TSEST", "REGION", "FREQ"]
    assert dataset.series_aliases["headline_yoy"] == "3.10001.10.50.M"
    assert dataset.ingest.flow_ref == "ABS,CPI,2.0.0"
    assert dataset.ingest.scope.periods.from_ is None
    assert dataset.ingest.incremental is None
    row_count, revision, _ = dataset.quality.warning
    assert row_count.row_count_change == models.RowCountChange(max_pct=Decimal(20))
    assert revision.revision_magnitude is not None
    max_abs = revision.revision_magnitude.max_abs
    assert {unit: str(value) for unit, value in max_abs.items()} == {
        "percent": "0.5",
        "index": "1.0",
    }
    assert dataset.serving.featured_series == ["headline_yoy", "trimmed_mean_yoy"]


def test_exact_decimal_keeps_every_digit_of_a_quoted_value() -> None:
    # The 18-digit case of ADR 0028.
    doc = mutated(base("Dataset"), (*MAX_ABS, "percent"), "123456789012.123456")
    revision = models.Dataset.model_validate(doc).quality.warning[1].revision_magnitude
    assert revision is not None
    assert str(revision.max_abs["percent"]) == "123456789012.123456"


def test_exact_decimal_rejects_an_unquoted_value_that_lost_digits() -> None:
    """An unquoted decimal reaches the model as a float and fails with "quote it"."""
    loaded = load_text("percent: 123456789012.123456\n")["percent"]
    assert repr(float(loaded)) == "123456789012.12346"  # rounded by the loader (ADR 0028)
    errors = validation_errors("Dataset", mutated(base("Dataset"), (*MAX_ABS, "percent"), loaded))
    assert [loc for loc, _ in errors] == [(*MAX_ABS, "percent")]
    assert "quoted" in errors[0][1]


def test_incremental_example() -> None:
    doc = mutated(base("Dataset"), ("ingest", "completeness"), "partial")
    doc["ingest"]["incremental"] = load("dataset_incremental.yaml")["incremental"]
    incremental = models.Dataset.model_validate(doc).ingest.incremental
    assert incremental == models.Incremental(
        mode="updated_after", overlap="PT24H", full_fetch_every="P7D"
    )


def test_incremental_defaults() -> None:
    # DESIGN 7.6: overlap defaults to PT24H and the periodic full fetch to P7D.
    doc = mutated(base("Dataset"), ("ingest", "incremental"), {"mode": "updated_after"})
    incremental = models.Dataset.model_validate(doc).ingest.incremental
    assert incremental is not None
    assert (incremental.overlap, incremental.full_fetch_every) == ("PT24H", "P7D")


def test_flow_ref_belongs_to_sdmx_only() -> None:
    doc = mutated(base("Dataset"), ("ingest", "flow_ref"), DROP)
    doc["archetype"] = "rba_table"
    assert models.Dataset.model_validate(doc).ingest.flow_ref is None


@pytest.mark.parametrize(
    ("written", "kept"),
    [
        ("2025", "2025"),
        ("2025-09", "2025-09"),
        ("2025-Q3", "2025-Q3"),
        ("2025-09-30", "2025-09-30"),
        (date(2025, 9, 30), "2025-09-30"),  # an unquoted ISO date loads as a date
    ],
)
def test_scope_period_bounds(written: object, kept: str) -> None:
    doc = mutated(base("Dataset"), ("ingest", "scope", "periods", "from"), written)
    assert models.Dataset.model_validate(doc).ingest.scope.periods.from_ == kept


@pytest.mark.parametrize(
    "period", ["2025-A1", "2025-S2", "2025-T3", "2025-Q4", "2025-M12", "2020-W53", "2024-D366"]
)
def test_scope_reporting_periods(period: str) -> None:
    """SDMX reporting periods, each within its range for that year (R-015)."""
    doc = mutated(base("Dataset"), ("ingest", "scope", "periods", "from"), period)
    assert models.Dataset.model_validate(doc).ingest.scope.periods.from_ == period


@pytest.mark.parametrize(
    ("start", "end"),
    [
        ("2025-Q3", "2025"),
        ("2025-09", "2025-09"),
        ("2025-09-30", "2025-Q3"),
        ("2025-W40", "2025-10"),
    ],
)
def test_scope_window_may_mix_period_kinds(start: str, end: str) -> None:
    """`from` must not start after `to` ends; the bounds may be periods of different kinds."""
    doc = mutated(base("Dataset"), ("ingest", "scope", "periods"), {"from": start, "to": end})
    periods = models.Dataset.model_validate(doc).ingest.scope.periods
    assert (periods.from_, periods.to) == (start, end)


@pytest.mark.parametrize(
    "period",
    ["9999", "9999-12", "9999-Q4", "9999-M12", "9999-12-31", "9999-W52", "9999-D365", "0001-W01"],
)
def test_periods_at_the_ends_of_the_calendar(period: str) -> None:
    """R-032: a period of year 9999 is a period, even one that ends after 9999-12-31 (its
    week 52 runs into year 10000); validation must not overflow on it."""
    window = {"from": period, "to": "9999-12-31"}
    doc = mutated(base("Dataset"), ("ingest", "scope", "periods"), window)
    periods = models.Dataset.model_validate(doc).ingest.scope.periods
    assert (periods.from_, periods.to) == (period, "9999-12-31")
    doc = mutated(base("Dataset"), ("ingest", "scope", "periods"), {"from": "0001", "to": period})
    assert models.Dataset.model_validate(doc).ingest.scope.periods.to == period


SWEEP_YEARS = ["0000", "0001", "1900", "2000", "2024", "2025", "9998", "9999"]
SWEEP_SUFFIXES = [
    *("", "-00", "-01", "-02", "-12", "-13"),
    *("-01-01", "-02-28", "-02-29", "-02-30", "-12-31", "-12-32"),
    *("-A1", "-A2", "-S1", "-S2", "-S3", "-T1", "-T3", "-T4", "-Q1", "-Q4", "-Q5"),
    *("-M01", "-M12", "-M13", "-W00", "-W01", "-W52", "-W53", "-W54"),
    *("-D000", "-D001", "-D365", "-D366", "-D367"),
]


@pytest.mark.parametrize("period", [y + s for y in SWEEP_YEARS for s in SWEEP_SUFFIXES])
def test_a_period_validates_or_gives_a_validation_error(period: str) -> None:
    """R-032, a boundary sweep: every period string at the edges of each part, as either bound,
    validates or gives a ValidationError; any other exception fails this test."""
    for window in (
        {"to": period},
        {"from": period, "to": "9999-12-31"},
        {"from": "0001", "to": period},
    ):
        doc = mutated(base("Dataset"), ("ingest", "scope", "periods"), window)
        with contextlib.suppress(ValidationError):
            models.Dataset.model_validate(doc)


@pytest.mark.parametrize("key", ["all", "1.10001.10.50.M", "1..10.50.M+Q", "...."])
def test_sdmx_scope_key(key: str) -> None:
    """An SDMX key filter: `all`, or one position per dimension, each empty (any code) or
    codes joined by `+`."""
    doc = mutated(base("Dataset"), ("ingest", "scope", "key"), key)
    assert models.Dataset.model_validate(doc).ingest.scope.key == key


def test_scope_key_of_another_archetype_is_one_token() -> None:
    doc = mutated(base("Dataset"), ("ingest", "flow_ref"), DROP)
    doc["archetype"] = "rba_table"
    doc["ingest"]["scope"]["key"] = "F1"
    assert models.Dataset.model_validate(doc).ingest.scope.key == "F1"


@pytest.mark.parametrize(
    "cron",
    ["0 */6 * * *", "*/15 0-23 1,15 JAN-DEC MON-FRI", "30 2 * * 0", "0 0 1 1 7", "5 4 ? * sun"],
)
def test_fallback_poll_cron(cron: str) -> None:
    doc = mutated(base("Dataset"), ("ingest", "schedule", "fallback_poll"), cron)
    assert models.Dataset.model_validate(doc).ingest.schedule.fallback_poll == cron


def test_exact_decimal_round_trips_its_smallest_step() -> None:
    """decimal(38,12) keeps 12 places; such a value dumps without an exponent and validates."""
    doc = mutated(base("Dataset"), (*MAX_ABS, "percent"), "0.000000000001")
    dataset = models.Dataset.model_validate(doc)
    assert models.Dataset.model_validate_json(dataset.model_dump_json(by_alias=True)) == dataset


def test_fiscal_year_start() -> None:
    doc = mutated(base("Dataset"), ("structure", "fiscal_year_start"), "07-01")
    assert models.Dataset.model_validate(doc).structure.fiscal_year_start == "07-01"


def test_key_mapping_maps_old_keys_to_keys_of_this_version() -> None:
    mapping = {"abs.cpi:3.10001.10.50": "abs.cpi:3.10001.10.50.M"}
    doc = mutated(base("Dataset"), ("key_mapping",), mapping)
    assert models.Dataset.model_validate(doc).key_mapping == mapping


def test_calendar_example_values() -> None:
    first, second = models.Calendar.model_validate(base("Calendar")).entries
    assert first.dataset_id == "abs.cpi"
    assert first.scheduled_at == datetime(2027, 1, 27, 11, 30)  # local, no offset
    assert first.timezone == "Australia/Sydney"
    assert first.note == "December 2026 reference month"
    assert second.note is None


def test_calendar_takes_an_unquoted_local_timestamp() -> None:
    doc = load_text("at: 2027-01-27T11:30:00\n")  # loads as a naive datetime
    doc = mutated(base("Calendar"), ("entries", 0, "scheduled_at"), doc["at"])
    entry = models.Calendar.model_validate(doc).entries[0]
    assert entry.scheduled_at == datetime(2027, 1, 27, 11, 30)


@pytest.mark.parametrize("kind", ["Source", "Dataset", "Calendar"])
def test_kind_registry_dispatches(kind: str) -> None:
    contract = models.validate_contract(base(kind))
    assert type(contract) is models.KINDS[kind]


@pytest.mark.parametrize(
    ("doc", "loc"),
    [({"kind": "Product"}, ("kind",)), ({"id": "abs"}, ("kind",)), (["Source"], ())],
    ids=["unknown kind", "no kind", "not a mapping"],
)
def test_kind_registry_rejects(doc: object, loc: Loc) -> None:
    with pytest.raises(ValidationError) as info:
        models.validate_contract(doc)
    errors = info.value.errors()
    assert [error["loc"] for error in errors] == [loc]
    assert "Source, Dataset, Calendar" in errors[0]["msg"]


@pytest.mark.parametrize("kind", ["Source", "Dataset", "Calendar"])
def test_json_round_trip(kind: str) -> None:
    """A validated contract dumps to JSON that validates back to an equal contract."""
    model = getattr(models, kind)
    contract = model.model_validate(base(kind))
    assert model.model_validate_json(contract.model_dump_json(by_alias=True)) == contract


INVALID: list[tuple[str, str, Loc, object, Loc, str]] = [
    # (case, kind, path to change, new value or DROP, expected error location, message part)
    ("unknown field", "Source", ("homepage",), "https://abs.gov.au", ("homepage",), "Extra"),
    ("unknown nested field", "Source", ("licence", "spdx"), "x", ("licence", "spdx"), "Extra"),
    ("api version", "Source", ("apiVersion",), "k2e/v2", ("apiVersion",), "'k2e/v1'"),
    ("wrong kind", "Source", ("kind",), "Dataset", ("kind",), "'Source'"),
    ("id upper case", "Source", ("id",), "ABS", ("id",), "pattern"),
    ("id reserved", "Source", ("id",), "product", ("id",), "reserved"),
    ("version not semver", "Source", ("version",), "1.0", ("version",), "pattern"),
    ("archetype closed", "Source", ("archetype",), "ckan", ("archetype",), "'sdmx'"),
    ("base_url http", "Source", ("base_url",), "http://abs.gov.au/", ("base_url",), "https"),
    ("title empty", "Source", ("title",), "", ("title",), "at least 1 character"),
    # R-004: blank text is no text, so blank evidence cannot satisfy the licence and
    # access-terms gate (CLAUDE.md rule 11).
    ("title blank", "Source", ("title",), " ", ("title",), "non-space"),
    ("attribution blank", "Source", ("attribution",), " ", ("attribution",), "non-space"),
    (
        "licence evidence blank",
        "Source",
        ("licence", "evidence"),
        " ",
        ("licence", "evidence"),
        "non-space",
    ),
    (
        "licence evidence tab",
        "Source",
        ("licence", "evidence"),
        "\t",
        ("licence", "evidence"),
        "non-space",
    ),
    (
        "access terms evidence blank",
        "Source",
        ("access_terms", "evidence"),
        " ",
        ("access_terms", "evidence"),
        "non-space",
    ),
    (
        "access terms evidence tab",
        "Source",
        ("access_terms", "evidence"),
        "\t",
        ("access_terms", "evidence"),
        "non-space",
    ),
    ("attribution missing", "Source", ("attribution",), DROP, ("attribution",), "required"),
    (
        "redistribution closed",
        "Source",
        ("licence", "redistribution"),
        "yes",
        ("licence", "redistribution"),
        "'not_permitted'",
    ),
    (
        "confirmed as string",
        "Source",
        ("licence", "confirmed"),
        "true",
        ("licence", "confirmed"),
        "valid boolean",
    ),
    ("confirmed, no evidence", "Source", ("licence", "evidence"), DROP, ("licence",), "evidence"),
    (
        "confirmed_on not a date",
        "Source",
        ("licence", "confirmed_on"),
        "4 December 2026",
        ("licence", "confirmed_on"),
        "date",
    ),
    (
        "automated_access closed",
        "Source",
        ("access_terms", "automated_access"),
        "allowed",
        ("access_terms", "automated_access"),
        "'permission_required'",
    ),
    (
        "request limit missing",
        "Source",
        ("access_terms", "max_requests_per_hour"),
        DROP,
        ("access_terms", "max_requests_per_hour"),
        "required",
    ),
    (
        "request limit zero",
        "Source",
        ("access_terms", "max_requests_per_hour"),
        0,
        ("access_terms", "max_requests_per_hour"),
        "greater than 0",
    ),
    (
        "request limit as string",
        "Source",
        ("access_terms", "max_requests_per_hour"),
        "100",
        ("access_terms", "max_requests_per_hour"),
        "valid integer",
    ),
    (
        "timeout as number",
        "Source",
        ("politeness", "timeout"),
        30,
        ("politeness", "timeout"),
        "ISO 8601",
    ),
    (
        "timeout not ISO 8601",
        "Source",
        ("politeness", "timeout"),
        "30s",
        ("politeness", "timeout"),
        "ISO 8601",
    ),
    (
        "retries negative",
        "Source",
        ("politeness", "max_retries"),
        -1,
        ("politeness", "max_retries"),
        "greater than or equal to 0",
    ),
    ("unknown field", "Dataset", ("ingest", "full"), True, ("ingest", "full"), "Extra"),
    ("id without dataset part", "Dataset", ("id",), "abs", ("id",), "pattern"),
    ("id of another source", "Dataset", ("source",), "rba", ("source",), "first part"),
    ("description blank", "Dataset", ("description",), " \n", ("description",), "non-space"),
    ("owner with space", "Dataset", ("owner",), "data team", ("owner",), "pattern"),
    ("tag upper case", "Dataset", ("tags", 0), "Prices", ("tags", 0), "pattern"),
    (
        "third party missing",
        "Dataset",
        ("third_party_content",),
        DROP,
        ("third_party_content",),
        "required",
    ),
    (
        "third party as string",
        "Dataset",
        ("third_party_content",),
        "false",
        ("third_party_content",),
        "valid boolean",
    ),
    (
        "licence_override invalid",
        "Dataset",
        ("licence_override",),
        {"id": "CC-BY-4.0", "url": "https://x.org/", "confirmed": False, "redistribution": "maybe"},
        ("licence_override", "redistribution"),
        "'permitted'",
    ),
    (
        "completeness closed",
        "Dataset",
        ("ingest", "completeness"),
        "some",
        ("ingest", "completeness"),
        "'full'",
    ),
    (
        "flow_ref shape",
        "Dataset",
        ("ingest", "flow_ref"),
        "ABS/CPI/2.0.0",
        ("ingest", "flow_ref"),
        "pattern",
    ),
    ("flow_ref missing for sdmx", "Dataset", ("ingest", "flow_ref"), DROP, ("ingest",), "flow_ref"),
    ("flow_ref outside sdmx", "Dataset", ("archetype",), "rba_table", ("ingest",), "flow_ref"),
    (
        "scope key with space",
        "Dataset",
        ("ingest", "scope", "key"),
        "M1 M2",
        ("ingest", "scope", "key"),
        "pattern",
    ),
    (
        "period bound not a period",
        "Dataset",
        ("ingest", "scope", "periods", "to"),
        "October 2025",
        ("ingest", "scope", "periods", "to"),
        "period",
    ),
    (
        "period bound not a day",
        "Dataset",
        ("ingest", "scope", "periods", "to"),
        "2025-02-30",
        ("ingest", "scope", "periods", "to"),
        "period",
    ),
    (
        "period bound with time",
        "Dataset",
        ("ingest", "scope", "periods", "to"),
        datetime(2025, 9, 30, 12, 0),
        ("ingest", "scope", "periods", "to"),
        "period",
    ),
    (
        "incremental mode closed",
        "Dataset",
        ("ingest", "incremental"),
        {"mode": "since"},
        ("ingest", "incremental", "mode"),
        "'updated_after'",
    ),
    (
        "incremental overlap",
        "Dataset",
        ("ingest", "incremental"),
        {"mode": "updated_after", "overlap": "24h"},
        ("ingest", "incremental", "overlap"),
        "ISO 8601",
    ),
    (
        "calendar of another source",
        "Dataset",
        ("ingest", "schedule", "calendar"),
        "rba",
        ("ingest",),
        "calendar",
    ),
    (
        "fallback poll not cron",
        "Dataset",
        ("ingest", "schedule", "fallback_poll"),
        "every 6 hours",
        ("ingest", "schedule", "fallback_poll"),
        "cron",
    ),
    (
        "dimension role closed",
        "Dataset",
        ("structure", "dimensions", 0, "role"),
        "measure",
        ("structure", "dimensions", 0, "role"),
        "'measure_type'",
    ),
    (
        "dimension mapped and source-coded",
        "Dataset",
        ("structure", "dimensions", 1, "maps_to"),
        "k2e:INDEX",
        ("structure", "dimensions", 1),
        "exactly one",
    ),
    (
        "dimension neither mapped nor source-coded",
        "Dataset",
        ("structure", "dimensions", 0, "maps_to"),
        DROP,
        ("structure", "dimensions", 0),
        "exactly one",
    ),
    (
        "maps_to without k2e prefix",
        "Dataset",
        ("structure", "dimensions", 0, "maps_to"),
        "MEASURE_TYPE",
        ("structure", "dimensions", 0, "maps_to"),
        "pattern",
    ),
    (
        "codelist closed",
        "Dataset",
        ("structure", "dimensions", 1, "codelist"),
        "abs",
        ("structure", "dimensions", 1, "codelist"),
        "'source'",
    ),
    (
        "no dimensions",
        "Dataset",
        ("structure", "dimensions"),
        [],
        ("structure", "dimensions"),
        "at least 1",
    ),
    (
        "component id twice",
        "Dataset",
        ("structure", "attributes", 0, "id"),
        "FREQ",
        ("structure",),
        "FREQ",
    ),
    (
        "two frequency dimensions",
        "Dataset",
        ("structure", "dimensions", 0, "role"),
        "frequency",
        ("structure",),
        "frequency",
    ),
    (
        "attribute role twice",
        "Dataset",
        ("structure", "attributes", 1, "role"),
        "unit",
        ("structure",),
        "unit",
    ),
    (
        "period_anchor closed",
        "Dataset",
        ("structure", "period_anchor"),
        "middle",
        ("structure", "period_anchor"),
        "'start'",
    ),
    (
        "fiscal_year_start not a day",
        "Dataset",
        ("structure", "fiscal_year_start"),
        "02-29",
        ("structure", "fiscal_year_start"),
        "MM-DD",
    ),
    (
        "precision as string",
        "Dataset",
        ("structure", "value", "precision"),
        "18",
        ("structure", "value", "precision"),
        "valid integer",
    ),
    (
        "scale above precision",
        "Dataset",
        ("structure", "value"),
        {"precision": 4, "scale": 6},
        ("structure", "value"),
        "decimal(38,12)",
    ),
    (
        "bound wider than storage",
        "Dataset",
        ("structure", "value"),
        {"precision": 38, "scale": 6},
        ("structure", "value"),
        "decimal(38,12)",
    ),
    (
        "alias name upper case",
        "Dataset",
        ("series_aliases", "Headline"),
        "3.10001.10.50.M",
        ("series_aliases", "Headline", "[key]"),
        "pattern",
    ),
    (
        "alias with a code missing",
        "Dataset",
        ("series_aliases", "headline_yoy"),
        "3.10001.10.50",
        ("series_aliases",),
        "5 dimensions",
    ),
    (
        "alias code not percent-encoded",
        "Dataset",
        ("series_aliases", "headline_yoy"),
        "3.10001.10.50.M/S",
        ("series_aliases", "headline_yoy"),
        "pattern",
    ),
    (
        "warning check under blocking",
        "Dataset",
        ("quality", "blocking", 0, "row_count_change"),
        {"max_pct": 20},
        ("quality", "blocking", 0, "row_count_change"),
        "Extra",
    ),
    (
        "warning entry with two checks",
        "Dataset",
        ("quality", "warning", 2, "row_count_change"),
        {"max_pct": 5},
        ("quality", "warning", 2),
        "exactly one",
    ),
    (
        "warning entry with no check",
        "Dataset",
        ("quality", "warning", 2, "series_discontinued"),
        None,
        ("quality", "warning", 2),
        "exactly one",
    ),
    (
        "check listed twice",
        "Dataset",
        ("quality", "warning", 2),
        {"row_count_change": {"max_pct": 5}},
        ("quality",),
        "row_count_change",
    ),
    (
        "checked component undeclared",
        "Dataset",
        ("quality", "blocking", 0, "codes_in_codelist", 0),
        "TSES",
        ("quality",),
        "TSES",
    ),
    (
        "checked component not mapped",
        "Dataset",
        ("quality", "blocking", 0, "codes_in_codelist", 0),
        "INDEX",
        ("quality",),
        "INDEX",
    ),
    (
        "max_pct negative",
        "Dataset",
        ("quality", "warning", 0, "row_count_change", "max_pct"),
        "-1",
        ("quality", "warning", 0, "row_count_change", "max_pct"),
        "greater than or equal to 0",
    ),
    (
        "max_pct float",
        "Dataset",
        ("quality", "warning", 0, "row_count_change", "max_pct"),
        12.5,
        ("quality", "warning", 0, "row_count_change", "max_pct"),
        "quoted",
    ),
    (
        "max_pct boolean",
        "Dataset",
        ("quality", "warning", 0, "row_count_change", "max_pct"),
        True,
        ("quality", "warning", 0, "row_count_change", "max_pct"),
        "quoted",
    ),
    (
        "max_pct not a number",
        "Dataset",
        ("quality", "warning", 0, "row_count_change", "max_pct"),
        "twenty",
        ("quality", "warning", 0, "row_count_change", "max_pct"),
        "decimal",
    ),
    (
        "max_abs unit code",
        "Dataset",
        (*MAX_ABS, "per cent"),
        "1",
        (*MAX_ABS, "per cent", "[key]"),
        "pattern",
    ),
    ("max_abs empty", "Dataset", MAX_ABS, {}, MAX_ABS, "at least 1"),
    (
        "cadence not ISO 8601",
        "Dataset",
        ("sla", "expected_cadence"),
        "monthly",
        ("sla", "expected_cadence"),
        "ISO 8601",
    ),
    (
        "public as string",
        "Dataset",
        ("serving", "public"),
        "true",
        ("serving", "public"),
        "valid boolean",
    ),
    ("public missing", "Dataset", ("serving", "public"), DROP, ("serving", "public"), "required"),
    (
        "featured series undeclared",
        "Dataset",
        ("serving", "featured_series", 0),
        "headline",
        ("serving",),
        "headline",
    ),
    (
        "key_mapping key malformed",
        "Dataset",
        ("key_mapping",),
        {"not a key": "abs.cpi:3.10001.10.50.M"},
        ("key_mapping", "not a key", "[key]"),
        "pattern",
    ),
    (
        "key_mapping from another dataset",
        "Dataset",
        ("key_mapping",),
        {"abs.cpi_m:3.10001.10.50.M": "abs.cpi:3.10001.10.50.M"},
        ("key_mapping",),
        "abs.cpi:",
    ),
    (
        "key_mapping to a key of the wrong length",
        "Dataset",
        ("key_mapping",),
        {"abs.cpi:3.10001.10.50": "abs.cpi:3.10001.10.50.M.X"},
        ("key_mapping",),
        "5 dimensions",
    ),
    ("unknown field", "Calendar", ("entries", 0, "time"), "11:30", ("entries", 0, "time"), "Extra"),
    ("title not a calendar field", "Calendar", ("title",), "ABS", ("title",), "Extra"),
    ("id upper case", "Calendar", ("id",), "ABS", ("id",), "pattern"),
    ("version missing", "Calendar", ("version",), DROP, ("version",), "required"),
    ("entries missing", "Calendar", ("entries",), DROP, ("entries",), "required"),
    (
        "dataset id malformed",
        "Calendar",
        ("entries", 0, "dataset_id"),
        "cpi",
        ("entries", 0, "dataset_id"),
        "pattern",
    ),
    (
        "dataset of another source",
        "Calendar",
        ("entries", 0, "dataset_id"),
        "rba.f1",
        ("entries",),
        "abs.",
    ),
    (
        "entry listed twice",
        "Calendar",
        ("entries", 1, "scheduled_at"),
        "2027-01-27T11:30",
        ("entries",),
        "twice",
    ),
    (
        "scheduled_at with offset",
        "Calendar",
        ("entries", 0, "scheduled_at"),
        "2027-01-27T11:30+11:00",
        ("entries", 0, "scheduled_at"),
        "no offset",
    ),
    (
        "scheduled_at aware",
        "Calendar",
        ("entries", 0, "scheduled_at"),
        datetime(2027, 1, 27, 0, 30, tzinfo=UTC),
        ("entries", 0, "scheduled_at"),
        "no offset",
    ),
    (
        "scheduled_at date only",
        "Calendar",
        ("entries", 0, "scheduled_at"),
        "2027-01-27",
        ("entries", 0, "scheduled_at"),
        "no offset",
    ),
    (
        "scheduled_at not a day",
        "Calendar",
        ("entries", 0, "scheduled_at"),
        "2027-02-30T11:30",
        ("entries", 0, "scheduled_at"),
        "no offset",
    ),
    (
        "scheduled_at as number",
        "Calendar",
        ("entries", 0, "scheduled_at"),
        1800000000,
        ("entries", 0, "scheduled_at"),
        "no offset",
    ),
    (
        "timezone not a zone name",
        "Calendar",
        ("entries", 0, "timezone"),
        "Sydney time",
        ("entries", 0, "timezone"),
        "pattern",
    ),
    ("note empty", "Calendar", ("entries", 0, "note"), "", ("entries", 0, "note"), "at least 1"),
    ("note blank", "Calendar", ("entries", 0, "note"), "\n", ("entries", 0, "note"), "non-space"),
]

MAX_PCT: Loc = ("quality", "warning", 0, "row_count_change", "max_pct")
TO: Loc = ("ingest", "scope", "periods", "to")
POLL: Loc = ("ingest", "schedule", "fallback_poll")
WITHIN: list[tuple[str, str, Loc, object, Loc, str]] = [
    # R-015: formats and bounds as tight as DESIGN and the storage types.
    ("decimal with exponent", "Dataset", MAX_PCT, "1e400", MAX_PCT, "decimal(38,12)"),
    ("decimal with spaces", "Dataset", MAX_PCT, " 0.5 ", MAX_PCT, "decimal(38,12)"),
    ("decimal with underscore", "Dataset", MAX_PCT, "1_000", MAX_PCT, "decimal(38,12)"),
    ("decimal of 40 digits", "Dataset", MAX_PCT, "1" * 40, MAX_PCT, "decimal(38,12)"),
    ("decimal of 13 places", "Dataset", MAX_PCT, "0." + "0" * 12 + "1", MAX_PCT, "decimal(38,12)"),
    ("integer beyond storage", "Dataset", MAX_PCT, 10**100, MAX_PCT, "decimal(38,12)"),
    ("quarter 5", "Dataset", TO, "2025-Q5", TO, "period"),
    ("month 13", "Dataset", TO, "2025-M13", TO, "period"),
    ("month of one digit", "Dataset", TO, "2025-M1", TO, "period"),
    ("week 99", "Dataset", TO, "2025-W99", TO, "period"),
    ("week 53 of a 52-week year", "Dataset", TO, "2021-W53", TO, "period"),
    ("day 366 of a common year", "Dataset", TO, "2025-D366", TO, "period"),
    ("semester 3", "Dataset", TO, "2025-S3", TO, "period"),
    ("year 0000", "Dataset", TO, "0000", TO, "period"),
    ("day 366 of 9999", "Dataset", TO, "9999-D366", TO, "period"),
    ("week 53 of 9999", "Dataset", TO, "9999-W53", TO, "period"),
    ("day after 9999-12-31", "Dataset", TO, "9999-12-32", TO, "period"),
    (
        "window reversed at the end of the calendar",
        "Dataset",
        ("ingest", "scope", "periods"),
        {"from": "9999-12-31", "to": "9999-12-30"},
        ("ingest", "scope", "periods"),
        "after",
    ),
    (
        "window reversed",
        "Dataset",
        ("ingest", "scope", "periods"),
        {"from": "2025-10", "to": "2025-09"},
        ("ingest", "scope", "periods"),
        "after",
    ),
    ("sdmx key ALL", "Dataset", ("ingest", "scope", "key"), "ALL", ("ingest",), "5 dimensions"),
    (
        "sdmx key too short",
        "Dataset",
        ("ingest", "scope", "key"),
        "1.10001.10",
        ("ingest",),
        "5 dimensions",
    ),
    (
        "sdmx key bad code",
        "Dataset",
        ("ingest", "scope", "key"),
        "1.10001.10.50.M/S",
        ("ingest",),
        "SDMX key",
    ),
    ("cron of letters", "Dataset", POLL, "a b c d e", POLL, "cron"),
    ("cron out of range", "Dataset", POLL, "99 99 99 99 99", POLL, "cron"),
    ("cron minute 60", "Dataset", POLL, "60 * * * *", POLL, "cron"),
    ("cron hour 24", "Dataset", POLL, "0 24 * * *", POLL, "cron"),
    ("cron day 0", "Dataset", POLL, "0 0 0 * *", POLL, "cron"),
    ("cron month 13", "Dataset", POLL, "0 0 1 13 *", POLL, "cron"),
    ("cron weekday 8", "Dataset", POLL, "0 0 * * 8", POLL, "cron"),
    ("cron step 0", "Dataset", POLL, "*/0 * * * *", POLL, "cron"),
    ("cron range reversed", "Dataset", POLL, "5-1 * * * *", POLL, "cron"),
    ("cron of six fields", "Dataset", POLL, "0 0 * * * *", POLL, "cron"),
    (
        "timeout zero",
        "Source",
        ("politeness", "timeout"),
        "PT0S",
        ("politeness", "timeout"),
        "positive",
    ),
    (
        "overlap zero",
        "Dataset",
        ("ingest", "incremental"),
        {"mode": "updated_after", "overlap": "P0D"},
        ("ingest", "incremental", "overlap"),
        "positive",
    ),
    (
        "cadence zero",
        "Dataset",
        ("sla", "expected_cadence"),
        "P0M",
        ("sla", "expected_cadence"),
        "positive",
    ),
    (
        "retries unbounded",
        "Source",
        ("politeness", "max_retries"),
        10**9,
        ("politeness", "max_retries"),
        "less than or equal to 10",
    ),
    (
        "requests per minute unbounded",
        "Source",
        ("politeness", "max_requests_per_minute"),
        2**70,
        ("politeness", "max_requests_per_minute"),
        "less than or equal to 2147483647",
    ),
    (
        "requests per hour unbounded",
        "Source",
        ("access_terms", "max_requests_per_hour"),
        2**31,
        ("access_terms", "max_requests_per_hour"),
        "less than or equal to 2147483647",
    ),
    (
        "base_url with userinfo",
        "Source",
        ("base_url",),
        "https://user:pw@localhost/rest/",
        ("base_url",),
        "userinfo",
    ),
    ("base_url IPv4", "Source", ("base_url",), "https://203.0.113.5/rest/", ("base_url",), "IP"),
    ("base_url IPv6", "Source", ("base_url",), "https://[2001:db8::1]/rest/", ("base_url",), "IP"),
    (
        "licence url with userinfo",
        "Source",
        ("licence", "url"),
        "https://u@localhost/",
        ("licence", "url"),
        "userinfo",
    ),
    ("tag twice", "Dataset", ("tags",), ["prices", "prices"], ("tags",), "more than once"),
    (
        "featured series twice",
        "Dataset",
        ("serving", "featured_series"),
        ["headline_yoy", "headline_yoy"],
        ("serving", "featured_series"),
        "more than once",
    ),
    (
        "checked component twice",
        "Dataset",
        ("quality", "blocking", 0, "codes_in_codelist"),
        ["TSEST", "TSEST"],
        ("quality", "blocking", 0, "codes_in_codelist"),
        "more than once",
    ),
    (
        "key mapped to itself",
        "Dataset",
        ("key_mapping",),
        {"abs.cpi:3.10001.10.50.M": "abs.cpi:3.10001.10.50.M"},
        ("key_mapping",),
        "itself",
    ),
    ("no calendar entries", "Calendar", ("entries",), [], ("entries",), "at least 1"),
]
INVALID += WITHIN


@pytest.mark.parametrize(
    ("kind", "path", "value", "loc", "message"),
    [case[1:] for case in INVALID],
    ids=[f"{case[1]}: {case[0]}" for case in INVALID],
)
def test_invalid_example(kind: str, path: Loc, value: object, loc: Loc, message: str) -> None:
    """Each case breaks one rule and gets exactly one error, at the field that broke it."""
    with pytest.raises(ValidationError) as info:
        getattr(models, kind).model_validate(mutated(base(kind), path, value))
    errors = [(error["loc"], error["msg"]) for error in info.value.errors()]
    assert len(errors) == 1, errors
    assert errors[0][0] == loc
    assert message in errors[0][1]
