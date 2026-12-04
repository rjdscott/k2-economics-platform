"""Contract models: the typed, validated shape of each contract kind (DESIGN.md section 5).

Invariants every model keeps:

- Pure: validation reads its input and nothing else. No IO, no YAML loading (the loader is
  M0.5's), no clock and no time zone database, so a contract validates the same anywhere.
- Closed: an unknown field is an error and every enumeration is closed, so a misspelt key or
  value fails instead of being ignored.
- Located: every error carries the path of the field that broke the rule (pydantic `loc`),
  which the linter maps to a line and column (ADR 0028).
- Exact: a field holding an exact decimal never takes a float, because a float may already
  have lost digits in the YAML loader (ADR 0028). Booleans and integers are strict, so
  `"yes"` is not true and `"20"` is not 20.
- Frozen: a validated contract is a value.

Rules that need more than one contract (references, the licence gate, calendar ids that
must be source ids) belong to `k2e contracts lint` (M0.5), not here.
"""

import re
from datetime import date
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    AnyUrl,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    UrlConstraints,
    model_validator,
)

# Shared field types. Patterns use the default Rust regex engine, so no look-around.


def _not_reserved(value: str) -> str:
    if value == "product":
        raise ValueError("'product' is reserved for product ids, product.{name} (DESIGN 6.2)")
    return value


def _iso_date(value: object) -> object:
    """Take a date, or a YYYY-MM-DD string; refuse numbers, which pydantic reads as Unix time."""
    if isinstance(value, date) or (
        isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)
    ):
        return value
    raise ValueError(f"must be a date written YYYY-MM-DD, got {value!r}")


_DURATION = re.compile(
    r"P(?=[0-9]|T[0-9])(?:[0-9]+Y)?(?:[0-9]+M)?(?:[0-9]+W)?(?:[0-9]+D)?"
    r"(?:T(?=[0-9])(?:[0-9]+H)?(?:[0-9]+M)?(?:[0-9]+(?:\.[0-9]+)?S)?)?"
)


def _iso_duration(value: object) -> object:
    """Keep an ISO 8601 duration as written: `P1M` is a month, not a fixed number of days."""
    if isinstance(value, str) and _DURATION.fullmatch(value):
        return value
    raise ValueError(f"must be an ISO 8601 duration such as PT30S, PT24H or P1M, got {value!r}")


Text = Annotated[str, Field(min_length=1)]
SemVer = Annotated[str, Field(pattern=r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")]
SourceId = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*$"), AfterValidator(_not_reserved)]
LicenceId = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9.+-]*$")]
HttpsUrl = Annotated[AnyUrl, UrlConstraints(allowed_schemes=["https"], host_required=True)]
Day = Annotated[date, BeforeValidator(_iso_date)]
Duration = Annotated[str, BeforeValidator(_iso_duration)]
PositiveInt = Annotated[StrictInt, Field(gt=0)]
Archetype = Literal["sdmx", "rba_table", "apra_xlsx"]  # ADR 0007; apra_xlsx captures from M1


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Header(_Model):
    """The fields every contract starts with. Each kind narrows `kind` and `id`."""

    api_version: Literal["k2e/v1"] = Field(alias="apiVersion")
    kind: str
    id: str
    version: SemVer


# Source (DESIGN 5.2, 15)


class Licence(_Model):
    """A publisher's licence. Invariant: a confirmed licence records when and how."""

    id: LicenceId
    url: HttpsUrl
    confirmed: StrictBool
    confirmed_on: Day | None = None
    evidence: Text | None = None
    redistribution: Literal["permitted", "not_permitted"]

    @model_validator(mode="after")
    def _confirmation_recorded(self) -> Self:
        if self.confirmed and (self.confirmed_on is None or self.evidence is None):
            raise ValueError("a confirmed licence needs confirmed_on and evidence")
        return self


class AccessTerms(_Model):
    """Whether the publisher permits automated access, separate from the licence.

    `max_requests_per_hour` must be written, as null when the publisher states no limit.
    Lint, not this model, requires `permitted` with evidence and a date (M0.5).
    """

    automated_access: Literal["permitted", "permission_required", "forbidden"]
    max_requests_per_hour: PositiveInt | None
    evidence: Text | None = None
    confirmed_on: Day | None = None


class Politeness(_Model):
    max_requests_per_minute: PositiveInt
    timeout: Duration
    max_retries: Annotated[StrictInt, Field(ge=0)]


class Source(Header):
    """A publisher: archetype, base URL, licence, access terms, attribution, politeness."""

    kind: Literal["Source"]
    id: SourceId
    title: Text
    archetype: Archetype
    base_url: HttpsUrl
    licence: Licence
    access_terms: AccessTerms
    attribution: Text
    politeness: Politeness
