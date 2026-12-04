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

import ipaddress
import re
from collections import Counter
from collections.abc import Mapping
from contextlib import suppress
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    AnyUrl,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    PlainSerializer,
    StrictBool,
    StrictInt,
    UrlConstraints,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError

# Shared field types. `Field(pattern=...)` runs on pydantic's Rust regex engine, which has
# no look-around; the validator functions below use Python's `re` with `fullmatch`.


def _not_reserved(value: str) -> str:
    if value == "product":
        raise ValueError("'product' is reserved for product ids, product.{name} (DESIGN 6.2)")
    return value


def _not_blank(value: str) -> str:
    """Refuse whitespace-only text, so blank `evidence` cannot pass the licence gate. The value
    is kept as written, not stripped."""
    if not value.strip():
        raise ValueError("must contain a non-space character")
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
    """Keep a positive ISO 8601 duration as written: `P1M` is a month, not a fixed number of
    days. A zero duration (`PT0S`, `P0D`) is refused: no timeout, overlap or cadence is zero."""
    if isinstance(value, str) and _DURATION.fullmatch(value) and re.search("[1-9]", value):
        return value
    raise ValueError(
        f"must be a positive ISO 8601 duration such as PT30S, PT24H or P1M, got {value!r}"
    )


_DECIMAL = re.compile(r"-?[0-9]{1,26}(?:\.[0-9]{1,12})?")


def _exact_decimal(value: object) -> object:
    """Take a string, an int or a Decimal that fits the storage type decimal(38,12): at most 26
    integer digits and 12 places, written without exponent, spaces or underscores. Refuse a
    float or a bool (ADR 0028)."""
    if isinstance(value, float | bool):
        # ValueError, not TypeError: pydantic reports only ValueError as a validation error.
        raise ValueError(  # noqa: TRY004
            f'must be an exact decimal written as a quoted string, such as "0.5", got {value!r}; '
            "an unquoted YAML decimal is a float and may already have lost digits (ADR 0028)"
        )
    # A Decimal is checked in fixed point, so a value this model dumped validates again.
    text = format(value, "f") if isinstance(value, Decimal) else str(value)
    if isinstance(value, Decimal | int | str) and _DECIMAL.fullmatch(text):
        return value
    raise ValueError(
        f'must be an exact decimal that fits decimal(38,12), such as "0.5", got {value!r}'
    )


def _is_day(text: str) -> bool:
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


# A year from 0001, then an ISO month or day, or an SDMX reporting period in its range.
_PERIOD = re.compile(
    r"(?!0000)[0-9]{4}(?:-(?:0[1-9]|1[0-2])(?:-[0-9]{2})?"
    r"|-A1|-S[12]|-T[1-3]|-Q[1-4]|-M(?:0[1-9]|1[0-2])|-W(?:0[1-9]|[1-4][0-9]|5[0-3])"
    r"|-D(?:00[1-9]|0[1-9][0-9]|[12][0-9]{2}|3[0-5][0-9]|36[0-6]))?"
)
_MONTHS_IN = {"A": 12, "S": 6, "T": 4, "Q": 3, "M": 1}


def _period_span(period: str) -> tuple[int, int]:
    """The days a period matching `_PERIOD` covers, as [start, end) in proleptic Gregorian
    ordinals. Ordinals, not dates, since a period of year 9999 may end after `date.max`
    (9999-W52 runs to 10000-01-02). Raises ValueError for a day, ISO week or day of the year
    that the year does not have, and nothing else."""
    year, rest = int(period[:4]), period[5:]
    if len(rest) == 5:  # YYYY-MM-DD
        start = date.fromisoformat(period).toordinal()
        return start, start + 1
    kind, number = ("M", rest) if rest[:1].isdigit() else (rest[:1] or "A", rest[1:] or "1")
    if kind == "W":
        start = date.fromisocalendar(year, int(number), 1).toordinal()
        return start, start + 7
    if kind == "D":
        start = date(year, 1, 1).toordinal() + int(number) - 1
        if start > date(year, 12, 31).toordinal():
            raise ValueError(f"{year} has no day {number}")
        return start, start + 1
    first = (int(number) - 1) * _MONTHS_IN[kind]  # months of the year before the period
    end = first + _MONTHS_IN[kind]
    after = date(year, 12, 31).toordinal() + 1 if end == 12 else date(year, end + 1, 1).toordinal()
    return date(year, first + 1, 1).toordinal(), after


def _period(value: object) -> object:
    """An SDMX period: ISO year, month or day, or a reporting period such as 2025-Q3, that
    exists (no 2025-Q5, 2025-02-30 or week 53 of a 52-week year).

    An unquoted ISO date loads as a date and is kept as its ISO string.
    """
    if isinstance(value, date) and not isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, str) and _PERIOD.fullmatch(value):
        with suppress(ValueError):
            _period_span(value)
            return value
    raise ValueError(
        f"must be a period such as 2025, 2025-09, 2025-Q3 or 2025-09-30, got {value!r}"
    )


_CRON_FIELDS: tuple[tuple[int, int, tuple[str, ...]], ...] = (
    (0, 59, ()),  # minute
    (0, 23, ()),  # hour
    (1, 31, ()),  # day of month
    (1, 12, ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")),
    (0, 7, ("SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT")),  # 0 and 7 are Sunday
)


def _cron_value(text: str, low: int, high: int, names: tuple[str, ...]) -> int | None:
    if re.fullmatch("[0-9]{1,2}", text):
        number = int(text)
    elif text.upper() in names:
        number = names.index(text.upper()) + low
    else:
        return None
    return number if low <= number <= high else None


def _cron_field(field: str, low: int, high: int, names: tuple[str, ...]) -> bool:
    for item in field.split(","):
        span, slash, step = item.partition("/")
        if slash and not re.fullmatch("[1-9][0-9]?", step):
            return False
        if span in ("*", "?"):
            continue
        first, _, last = span.partition("-")
        start = _cron_value(first, low, high, names)
        end = _cron_value(last or first, low, high, names)
        if start is None or end is None or start > end:
            return False
    return True


def _cron(value: object) -> object:
    """A five-field cron expression: minute, hour, day of month, month, day of week. Each field
    is `*`, `?` or a list of values and ranges within the field's bounds, each item with an
    optional `/step`; months and weekdays may be named. Presets such as `@daily` are refused."""
    fields = value.split(" ") if isinstance(value, str) else []
    if len(fields) == len(_CRON_FIELDS) and all(
        _cron_field(field, *bounds) for field, bounds in zip(fields, _CRON_FIELDS, strict=True)
    ):
        return value
    raise ValueError(f"must be a five-field cron expression such as '0 */6 * * *', got {value!r}")


def _month_day(value: object) -> object:
    """A month and day, MM-DD, that exists in every year (so not 02-29)."""
    if (
        isinstance(value, str)
        and re.fullmatch(r"[0-9]{2}-[0-9]{2}", value)
        and _is_day(f"2001-{value}")
    ):
        return value
    raise ValueError(f"must be a month and day written MM-DD, such as 07-01, got {value!r}")


_LOCAL_TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2})?")


def _local_time(value: object) -> object:
    """A local date and time with no offset; the entry's timezone places it (DESIGN 5.5)."""
    if isinstance(value, datetime) and value.tzinfo is None:
        return value
    if isinstance(value, str) and _LOCAL_TIME.fullmatch(value):
        with suppress(ValueError):
            return datetime.fromisoformat(value)
    raise ValueError(
        f"must be a local date and time with no offset, such as 2027-01-27T11:30, got {value!r}"
    )


def _key_length(codes: str) -> int:
    """Codes in a key; a `.` inside a code is percent-encoded, so every `.` separates."""
    return codes.count(".") + 1


def _repeated(items: list[str]) -> list[str]:
    return sorted(item for item, count in Counter(items).items() if count > 1)


def _unique(items: list[str]) -> list[str]:
    """For a list that is a set: each item at most once."""
    if repeated := _repeated(items):
        raise ValueError(f"listed more than once: {repeated}")
    return items


def _named_host(url: AnyUrl) -> AnyUrl:
    """No userinfo, which could carry a credential, and a host name, not an IP address."""
    if url.username is not None or url.password is not None:
        raise ValueError("must not carry userinfo (a user name or password)")
    try:
        ipaddress.ip_address((url.host or "").strip("[]"))
    except ValueError:
        return url
    raise ValueError("must name a host, not an IP address")


# A source code in a series key, percent-encoded (DESIGN 6.2), and a dataset id.
_CODE = r"(?:[A-Za-z0-9_~-]|%[0-9A-F]{2})+"
_DATASET = r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*"
# An SDMX key filter: positions joined by `.`, each empty (any code) or SDMX ids joined by `+`.
_SDMX_CODES = r"(?:[A-Za-z0-9_@$-]+(?:\+[A-Za-z0-9_@$-]+)*)?"
_SDMX_KEY = re.compile(rf"{_SDMX_CODES}(?:\.{_SDMX_CODES})*")

Text = Annotated[str, Field(min_length=1), AfterValidator(_not_blank)]
SemVer = Annotated[str, Field(pattern=r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")]
SourceId = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*$"), AfterValidator(_not_reserved)]
LicenceId = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9.+-]*$")]
HttpsUrl = Annotated[
    AnyUrl,
    UrlConstraints(allowed_schemes=["https"], host_required=True),
    AfterValidator(_named_host),
]
Day = Annotated[date, BeforeValidator(_iso_date)]
Duration = Annotated[str, BeforeValidator(_iso_duration)]
PositiveInt = Annotated[StrictInt, Field(gt=0, le=2**31 - 1)]  # fits a 32-bit integer
Archetype = Literal["sdmx", "rba_table", "apra_xlsx"]  # ADR 0007; apra_xlsx captures from M1
DatasetId = Annotated[str, Field(pattern=rf"^{_DATASET}$")]
KeyCodes = Annotated[str, Field(pattern=rf"^{_CODE}(?:\.{_CODE})*$")]
SeriesKey = Annotated[str, Field(pattern=rf"^{_DATASET}:{_CODE}(?:\.{_CODE})*$")]
Alias = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*$")]
ComponentId = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]*$")]
CodelistRef = Annotated[str, Field(pattern=r"^k2e:[A-Z][A-Z0-9_]*$")]
UnitCode = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]*$")]
Tag = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")]
Owner = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")]
# SDMX agency (dotted), dataflow id and version: ABS,CPI,2.0.0
FlowRef = Annotated[
    str,
    Field(
        pattern=r"^[A-Za-z][A-Za-z0-9_-]*(?:\.[A-Za-z][A-Za-z0-9_-]*)*,[A-Za-z0-9_@$-]+,"
        r"[0-9]+(?:\.[0-9]+)*$"
    ),
]
ScopeKey = Annotated[str, Field(pattern=r"^\S+$")]
Cron = Annotated[str, BeforeValidator(_cron)]
Period = Annotated[str, BeforeValidator(_period)]
MonthDay = Annotated[str, BeforeValidator(_month_day)]
# Dumped in fixed point ("0.000000000001", not pydantic's "1E-12"), so a dump validates again.
ExactDecimal = Annotated[
    Decimal,
    BeforeValidator(_exact_decimal),
    PlainSerializer(lambda value: format(value, "f"), return_type=str, when_used="json"),
]
Threshold = Annotated[ExactDecimal, Field(ge=0)]
LocalTime = Annotated[datetime, BeforeValidator(_local_time)]
# The shape of an IANA zone name; whether the zone exists needs the zone database (lint).
TimeZoneName = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_+-]*(?:/[A-Za-z0-9_+-]+)*$")]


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
    max_retries: Annotated[StrictInt, Field(ge=0, le=10)]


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


# Dataset (DESIGN 5.3, 6.2, 6.6, 7.6, 8.1)


class Periods(_Model):
    """The period window of the scope; null bounds mean everything the publisher serves."""

    from_: Period | None = Field(default=None, alias="from")
    to: Period | None = None

    @model_validator(mode="after")
    def _from_not_after_to(self) -> Self:
        if (
            self.from_ is not None
            and self.to is not None
            and _period_span(self.from_)[0] >= _period_span(self.to)[1]
        ):
            raise ValueError(f"from {self.from_!r} starts after to {self.to!r} ends")
        return self


class Scope(_Model):
    key: ScopeKey  # one token; for archetype sdmx an SDMX key filter, checked by Dataset
    periods: Periods


class Incremental(_Model):
    mode: Literal["updated_after"]
    overlap: Duration = "PT24H"
    full_fetch_every: Duration = "P7D"


class Schedule(_Model):
    calendar: SourceId | None = None
    fallback_poll: Cron


class Ingest(_Model):
    """How the dataset is fetched. Lint (M4.4), not this model, ties `incremental` to
    `completeness: partial`."""

    flow_ref: FlowRef | None = None
    completeness: Literal["full", "partial"]
    scope: Scope
    incremental: Incremental | None = None
    schedule: Schedule


class Dimension(_Model):
    """A key dimension. Invariant: its codes either map to a conformed codelist (`maps_to`)
    or stay source codes (`codelist: source`), never both or neither."""

    id: ComponentId
    role: Literal["measure_type", "concept", "adjustment", "geography", "frequency"]
    maps_to: CodelistRef | None = None
    codelist: Literal["source"] | None = None

    @model_validator(mode="after")
    def _one_code_source(self) -> Self:
        if (self.maps_to is None) == (self.codelist is None):
            raise ValueError("set exactly one of maps_to or codelist: source")
        return self


class Attribute(_Model):
    id: ComponentId
    role: Literal["unit", "unit_multiplier", "status", "base_period"]
    maps_to: CodelistRef | None = None


class ValueBounds(_Model):
    """A validation bound on values, not the storage type. Invariant: it fits the storage
    type decimal(38,12) (DESIGN 6.3)."""

    precision: Annotated[StrictInt, Field(ge=1, le=38)]
    scale: Annotated[StrictInt, Field(ge=0, le=12)]

    @model_validator(mode="after")
    def _fits_storage(self) -> Self:
        if self.scale > self.precision or self.precision - self.scale > 38 - 12:
            raise ValueError(
                "must fit decimal(38,12): scale at most precision, at most 26 integer digits"
            )
        return self


class Structure(_Model):
    """The series key and its components. The order of `dimensions` is the key order.

    Invariants: component ids are unique across dimensions and attributes; at most one
    dimension has role `frequency`, and each attribute role appears at most once.
    """

    dimensions: list[Dimension] = Field(min_length=1)
    attributes: list[Attribute] = []
    period_anchor: Literal["start", "end"]
    fiscal_year_start: MonthDay | None = None
    value: ValueBounds

    @model_validator(mode="after")
    def _components_distinct(self) -> Self:
        ids = _repeated([d.id for d in self.dimensions] + [a.id for a in self.attributes])
        if ids:
            raise ValueError(
                f"component ids must be unique across dimensions and attributes: {ids}"
            )
        frequency = [d.role for d in self.dimensions if d.role == "frequency"]
        roles = _repeated([*frequency, *(a.role for a in self.attributes)])
        if roles:
            raise ValueError(f"roles used more than once: {roles}")
        return self


class RowCountChange(_Model):
    max_pct: Threshold


class RevisionMagnitude(_Model):
    max_abs: dict[UnitCode, Threshold] = Field(min_length=1)  # absolute, per conformed unit


class SeriesDiscontinued(_Model):
    """No parameters; evaluated on full payloads only."""


class BlockingCheck(_Model):
    codes_in_codelist: Annotated[list[ComponentId], Field(min_length=1), AfterValidator(_unique)]


class WarningCheck(_Model):
    """One warning check with its parameters. Invariant: exactly one check per entry."""

    row_count_change: RowCountChange | None = None
    revision_magnitude: RevisionMagnitude | None = None
    series_discontinued: SeriesDiscontinued | None = None

    @property
    def check(self) -> str:
        return next(name for name in type(self).model_fields if getattr(self, name) is not None)

    @model_validator(mode="after")
    def _one_check(self) -> Self:
        if sum(getattr(self, name) is not None for name in type(self).model_fields) != 1:
            raise ValueError("each warning entry names exactly one check")
        return self


class Quality(_Model):
    """Parameters for the standard checks (DESIGN 8.1), which run whether listed or not.

    Each check sits under the severity DESIGN 8.1 gives it and is listed at most once.
    """

    blocking: list[BlockingCheck] = []
    warning: list[WarningCheck] = []

    @model_validator(mode="after")
    def _listed_once(self) -> Self:
        names = [*("codes_in_codelist" for _ in self.blocking), *(w.check for w in self.warning)]
        if repeated := _repeated(names):
            raise ValueError(f"checks listed more than once: {repeated}")
        return self


class Sla(_Model):
    freshness_after_release: Duration
    expected_cadence: Duration


class Serving(_Model):
    """Lint's licence gate (M0.5), which reads the Source, decides whether `public` may be
    true; this model only types it."""

    public: StrictBool
    featured_series: Annotated[list[Alias], AfterValidator(_unique)] = []


class Dataset(Header):
    """One publisher dataset (DESIGN 5.3).

    Invariants within the contract: the id is `{source}.{name}`; the schedule names the
    source's own calendar; `flow_ref` is set exactly when the archetype is `sdmx`, and then the
    scope key is `all` or an SDMX key with one position per dimension; every alias and every
    mapped-to key has one code per dimension, and no key maps to itself; `codes_in_codelist` lists only
    components with `maps_to`; featured series are declared aliases; `key_mapping` maps keys
    of this dataset. Each check runs once the fields it reads have validated, so one broken
    field gives one error.
    """

    kind: Literal["Dataset"]
    id: DatasetId
    title: Text
    description: Text
    owner: Owner
    source: SourceId
    third_party_content: StrictBool
    licence_override: Licence | None = None  # may only narrow the Source licence (lint)
    archetype: Archetype
    tags: Annotated[list[Tag], AfterValidator(_unique)] = []
    structure: Structure  # before ingest, so the scope key is checked against it
    ingest: Ingest
    series_aliases: dict[Alias, KeyCodes] = {}
    quality: Quality = Field(default_factory=Quality)
    sla: Sla
    serving: Serving
    key_mapping: dict[SeriesKey, SeriesKey] = {}  # old key to new key (DESIGN 5.7)

    @field_validator("source")
    @classmethod
    def _source_owns_id(cls, source: str, info: ValidationInfo) -> str:
        dataset_id = info.data.get("id")
        if dataset_id is not None and dataset_id.split(".")[0] != source:
            raise ValueError(f"must be the first part of the dataset id {dataset_id!r}")
        return source

    @field_validator("ingest")
    @classmethod
    def _ingest_fits(cls, ingest: Ingest, info: ValidationInfo) -> Ingest:
        source, calendar = info.data.get("source"), ingest.schedule.calendar
        if source is not None and calendar not in (None, source):
            raise ValueError(f"schedule.calendar must be the source's own calendar, {source!r}")
        archetype = info.data.get("archetype")
        if archetype is not None and (archetype == "sdmx") != (ingest.flow_ref is not None):
            raise ValueError("flow_ref is required for archetype sdmx and allowed for no other")
        key, structure = ingest.scope.key, info.data.get("structure")
        if archetype == "sdmx" and key != "all":
            if not _SDMX_KEY.fullmatch(key):
                raise ValueError(
                    f"scope key {key!r} is not an SDMX key: positions joined by '.', each empty "
                    "or codes joined by '+'"
                )
            if structure is not None and _key_length(key) != len(structure.dimensions):
                raise ValueError(
                    f"scope key {key!r} has {_key_length(key)} positions, "
                    f"but the key has {len(structure.dimensions)} dimensions"
                )
        return ingest

    @field_validator("series_aliases")
    @classmethod
    def _aliases_fit_key(cls, aliases: dict[str, str], info: ValidationInfo) -> dict[str, str]:
        structure = info.data.get("structure")
        for alias, codes in aliases.items():
            if structure is not None and _key_length(codes) != len(structure.dimensions):
                raise ValueError(
                    f"{alias}: {codes!r} has {_key_length(codes)} codes, "
                    f"but the key has {len(structure.dimensions)} dimensions"
                )
        return aliases

    @field_validator("quality")
    @classmethod
    def _checked_components_mapped(cls, quality: Quality, info: ValidationInfo) -> Quality:
        structure = info.data.get("structure")
        if structure is not None:
            components = (*structure.dimensions, *structure.attributes)
            mapped = {c.id for c in components if c.maps_to is not None}
            for check in quality.blocking:
                for component in check.codes_in_codelist:
                    if component not in mapped:
                        raise ValueError(
                            f"codes_in_codelist names {component!r}, which is not a dimension "
                            "or attribute with maps_to"
                        )
        return quality

    @field_validator("serving")
    @classmethod
    def _featured_series_declared(cls, serving: Serving, info: ValidationInfo) -> Serving:
        aliases = info.data.get("series_aliases")
        if aliases is not None:
            undeclared = [alias for alias in serving.featured_series if alias not in aliases]
            if undeclared:
                raise ValueError(f"featured_series not in series_aliases: {undeclared}")
        return serving

    @field_validator("key_mapping")
    @classmethod
    def _keys_of_this_dataset(cls, mapping: dict[str, str], info: ValidationInfo) -> dict[str, str]:
        dataset_id, structure = info.data.get("id"), info.data.get("structure")
        for old, new in mapping.items():
            if old == new:
                raise ValueError(f"{old!r} maps to itself")
            if dataset_id is not None and not (
                old.startswith(f"{dataset_id}:") and new.startswith(f"{dataset_id}:")
            ):
                raise ValueError(f"{old!r} to {new!r}: both keys must start with '{dataset_id}:'")
            codes = new.split(":", 1)[1]
            if structure is not None and _key_length(codes) != len(structure.dimensions):
                raise ValueError(
                    f"{new!r} has {_key_length(codes)} codes, "
                    f"but the key has {len(structure.dimensions)} dimensions"
                )
        return mapping


# Calendar (DESIGN 5.5, 7.4)


class CalendarEntry(_Model):
    dataset_id: DatasetId
    scheduled_at: LocalTime
    timezone: TimeZoneName
    note: Text | None = None


class Calendar(Header):
    """Scheduled release times for one source's datasets; one file per source.

    Invariants: every entry names a dataset of this source (`{id}.{name}`) and no entry is
    listed twice. Lint (M0.5) checks what needs other contracts or the zone database: the id
    is a source id, each dataset is declared, each timezone is a real IANA zone.
    """

    kind: Literal["Calendar"]
    id: SourceId
    entries: list[CalendarEntry] = Field(min_length=1)

    @field_validator("entries")
    @classmethod
    def _entries_of_this_source(
        cls, entries: list[CalendarEntry], info: ValidationInfo
    ) -> list[CalendarEntry]:
        source = info.data.get("id")
        for entry in entries:
            if source is not None and not entry.dataset_id.startswith(f"{source}."):
                raise ValueError(
                    f"{entry.dataset_id!r} must be a dataset of {source!r}, '{source}.*'"
                )
        listed = [(entry.dataset_id, entry.scheduled_at, entry.timezone) for entry in entries]
        if len(set(listed)) != len(listed):
            raise ValueError("an entry is listed twice")
        return entries


# Kind registry. M0.4b adds Product and Codelist.

Contract = Source | Dataset | Calendar
KINDS: dict[str, type[Contract]] = {"Source": Source, "Dataset": Dataset, "Calendar": Calendar}


def validate_contract(data: object) -> Contract:
    """Validate loaded contract data as the model its `kind` names. Pure.

    Raises `ValidationError`, located at `kind` when the kind is missing or unknown.
    """
    kind = data.get("kind") if isinstance(data, Mapping) else None
    model = KINDS.get(kind) if isinstance(kind, str) else None
    if model is None:
        mapping = isinstance(data, Mapping)
        message = (
            "must be one of {kinds}" if mapping else "must be a mapping with a kind, one of {kinds}"
        )
        error = PydanticCustomError("contract_kind", message, {"kinds": ", ".join(KINDS)})
        loc: tuple[str, ...] = ("kind",) if mapping else ()
        raise ValidationError.from_exception_data(
            "Contract", [{"type": error, "loc": loc, "input": data}]
        )
    return model.model_validate(data)
