"""M0.4a: contract models for Source, Dataset and Calendar (DESIGN.md section 5).

The DESIGN.md section 5 examples are the test inputs. They are copied byte for byte into
`examples/` (`test_example_is_verbatim_from_design` keeps them in step with DESIGN.md) and
loaded with ruamel.yaml's default round-trip loader, the loader ADR 0028 chooses for
contracts, so the models are proven against what a contract file actually loads as.
"""

import copy
import re
from datetime import date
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


def base(kind: str) -> Doc:
    """The DESIGN example of `kind`, as the valid starting point of every invalid case."""
    return load({"Source": "source.yaml"}[kind])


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


@pytest.mark.parametrize("kind", ["Source"])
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
]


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
