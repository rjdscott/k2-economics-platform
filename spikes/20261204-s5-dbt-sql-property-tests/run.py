#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "dbt-core==1.11.17",
#     "dbt-duckdb==1.11.1",
#     "duckdb==2.0.1",
#     "hypothesis==6.170.28",
# ]
# ///
# ruff: noqa: E402
"""Spike S5: property-test a dbt-compiled temporal macro on DuckDB against a replay oracle.

Throwaway code; record in docs/spikes/20261204-s5-dbt-sql-property-tests/.
Exit codes: 0 the criterion passed, 1 it failed, 2 an error or a mutant patch that
did not apply, so a crash never counts as a kill.
Side effects: writes only to a temporary directory, removed before exit; no network.
"""

import time

SESSION_START = time.perf_counter()

import argparse
import json
import os
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import traceback
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from importlib.metadata import version
from pathlib import Path

os.environ["DBT_SEND_ANONYMOUS_USAGE_STATS"] = "false"
os.environ["DO_NOT_TRACK"] = "1"

import duckdb
from hypothesis import Phase, given, settings
from hypothesis import seed as hypothesis_seed
from hypothesis import strategies as st

IMPORT_SECONDS = time.perf_counter() - SESSION_START

HERE = Path(__file__).resolve().parent
PROJECT = HERE / "dbt_project"
MACRO = Path("macros/temporal/as_of.sql")
COMPILED = Path("target/compiled/s5/analyses/k2e_as_of.sql")
BUDGET_SECONDS = 60.0

# name: (exact text in the macro source, replacement). Each must match exactly once.
MUTANTS = {
    "sys-visible": ("system_from <= {{ s }}", "system_from < {{ s }}"),
    "vintage-from": ("vintage_from <= {{ t }}", "vintage_from < {{ t }}"),
    "system-to": ("system_to > {{ s }}", "system_to >= {{ s }}"),
    "no-retracted-filter": ("\n      and row_kind <> 'retracted'\n", "\n"),
    "value-before-vintage-to": ("and row_kind <> 'retracted'", "and row_kind = 'value'"),
}

# E4 suite model, weights in "as_of examples" (charter, "Suite model for E4").
SUITE_WEIGHT = 16
SUITE_MIN_EXAMPLES = 100


class OracleMismatch(AssertionError):
    """The compiled SQL and the replay oracle returned different rows."""


# ---------------------------------------------------------------- data model

B = datetime(2026, 1, 1, tzinfo=UTC)
US = timedelta(microseconds=1)
FAR_FUTURE = B + timedelta(days=3650)  # stands for "now"
SERIES = ("abs.cpi:1.10001", "abs.cpi:2.10001", "abs.cpi:3.10001", "rba.f1:FIRMMCRT")
PERIODS = (date(2025, 1, 1), date(2025, 4, 1), date(2025, 7, 1))
KEYS = tuple((s, p) for s in SERIES for p in PERIODS)
VALUES = (Decimal("4.1"), Decimal("4.2"), Decimal("-0.000000000001"), Decimal("123456789.123456789012"), None)


@dataclass(frozen=True)
class Row:
    series_key: str
    period_start: date
    vintage_from: datetime
    vintage_seq: int
    publish_id: str
    row_kind: str  # value, withdrawn, retracted
    value: Decimal | None

    @property
    def fact(self) -> tuple[str, date, datetime, int]:
        return (self.series_key, self.period_start, self.vintage_from, self.vintage_seq)

    def projected(self) -> tuple[object, ...]:
        return (*self.fact, self.publish_id, self.value)


@dataclass(frozen=True)
class Publish:
    publish_id: str
    published_at: datetime


@dataclass(frozen=True)
class History:
    rows: tuple[Row, ...]
    ledger: tuple[Publish, ...]  # strictly increasing published_at


# ---------------------------------------------------------------- generator

STEP = st.sampled_from([US, timedelta(seconds=1), timedelta(hours=1), timedelta(days=1)])
VINTAGE_STEP = st.sampled_from([timedelta(0), US, timedelta(seconds=1), timedelta(hours=1), timedelta(days=30)])
LAG = st.sampled_from([timedelta(0), US, timedelta(minutes=5), timedelta(days=2)])


@st.composite
def histories(draw: st.DrawFn) -> History:
    """Append-only history honouring DESIGN 6.3 and 6.4: strictly increasing
    published_at, monotonic (vintage_from, vintage_seq) with the whole-second
    seq rule, vintage_from <= published_at, unique facts per publish; some
    publishes never get a ledger row; corrections supersede or retract facts."""
    keys = draw(st.lists(st.sampled_from(KEYS), min_size=1, max_size=len(KEYS), unique=True))
    n_events = draw(st.integers(min_value=1, max_value=16))
    rows: list[Row] = []
    ledger: list[Publish] = []
    vintages: list[tuple[datetime, int]] = []
    clock = B
    for i in range(n_events):
        pid = f"p{i:02d}"
        kind = draw(st.sampled_from(["vintage", "vintage", "correction"])) if vintages else "vintage"
        published = draw(st.sampled_from([True, True, True, True, False]))
        if kind == "vintage":
            vf = vintages[-1][0] + draw(VINTAGE_STEP) if vintages else B
            same_second = [s for v, s in vintages if v.replace(microsecond=0) == vf.replace(microsecond=0)]
            seq = max(same_second) + 1 if same_second else 0
            vintages.append((vf, seq))
            at = max(clock + draw(STEP), vf + draw(LAG))
            full_payload = draw(st.booleans())  # a full payload carries every key
            chosen = keys if full_payload else draw(st.lists(st.sampled_from(keys), min_size=1, unique=True))
            for k in chosen:
                row_kind = draw(st.sampled_from(["value", "value", "value", "withdrawn"]))
                value = draw(st.sampled_from(VALUES)) if row_kind == "value" else None
                rows.append(Row(k[0], k[1], vf, seq, pid, row_kind, value))
        else:
            at = clock + draw(STEP)
            targets = draw(
                st.lists(
                    st.tuples(st.sampled_from(keys), st.sampled_from(vintages)), min_size=1, max_size=4, unique=True
                )
            )
            for k, (vf, seq) in targets:
                row_kind = draw(st.sampled_from(["value", "retracted", "withdrawn"]))
                value = draw(st.sampled_from(VALUES)) if row_kind == "value" else None
                rows.append(Row(k[0], k[1], vf, seq, pid, row_kind, value))
        if published:
            ledger.append(Publish(pid, at))
            clock = at
    return History(tuple(rows), tuple(ledger))


def instants(pool: list[datetime]) -> st.SearchStrategy[datetime]:
    """Random instants, plus recorded boundaries and their 1 microsecond neighbours (R-17)."""
    random_instant = st.datetimes(
        min_value=(B - timedelta(days=1)).replace(tzinfo=None),
        max_value=(B + timedelta(days=400)).replace(tzinfo=None),
        timezones=st.just(UTC),
    )
    options = [random_instant, st.just(FAR_FUTURE)]
    if pool:
        boundary = st.sampled_from(pool)
        options += [boundary, boundary, boundary.map(lambda x: x - US), boundary.map(lambda x: x + US)]
    return st.one_of(options)


@st.composite
def cases(draw: st.DrawFn) -> tuple[History, list[tuple[datetime, datetime]]]:
    h = draw(histories())
    vfs = sorted({r.vintage_from for r in h.rows})
    sys_ = sorted({p.published_at for p in h.ledger})
    queries = []
    for _ in range(draw(st.integers(min_value=1, max_value=6))):
        s = draw(instants(sys_ or vfs))
        t = draw(st.one_of(st.just(s), instants(vfs)))  # T = S is "latest at S"
        queries.append((t, s))
    return h, queries


# ---------------------------------------------------------------- oracle


def oracle_as_of(h: History, t: datetime, s: datetime) -> Counter[tuple[object, ...]]:
    """Naive full-snapshot replay, DESIGN 6.4 definitions 1 to 5, in the charter's order."""
    rows_by_publish: dict[str, list[Row]] = defaultdict(list)
    for r in h.rows:
        rows_by_publish[r.publish_id].append(r)
    snapshot: dict[tuple[str, date, datetime, int], Row] = {}
    for p in sorted(h.ledger, key=lambda p: p.published_at):
        if p.published_at > s:
            break
        for r in rows_by_publish[p.publish_id]:
            if r.row_kind == "retracted":
                snapshot.pop(r.fact, None)
            else:
                snapshot[r.fact] = r
    by_key: dict[tuple[str, date], list[Row]] = defaultdict(list)
    for r in snapshot.values():
        by_key[(r.series_key, r.period_start)].append(r)
    out: Counter[tuple[object, ...]] = Counter()
    for key_rows in by_key.values():
        key_rows.sort(key=lambda r: (r.vintage_from, r.vintage_seq))
        for r, nxt in zip(key_rows, [*key_rows[1:], None]):
            vintage_to = nxt.vintage_from if nxt else None
            if r.vintage_from <= t and (vintage_to is None or vintage_to > t) and r.row_kind == "value":
                out[r.projected()] += 1
    return out


# ---------------------------------------------------------------- dbt and DuckDB


def compile_macro(mutant: str | None) -> str:
    """Copy the dbt project to a temp dir, apply the mutant, run dbt compile in-process once."""
    from dbt.cli.main import dbtRunner

    tmp = Path(tempfile.mkdtemp(prefix="s5-"))
    try:
        project = tmp / "project"
        shutil.copytree(PROJECT, project)
        if mutant:
            find, replace = MUTANTS[mutant]
            source = (project / MACRO).read_text()
            if source.count(find) != 1:
                print(f"mutant {mutant}: pattern found {source.count(find)} times, expected 1")
                sys.exit(2)
            (project / MACRO).write_text(source.replace(find, replace))
        result = dbtRunner().invoke(
            [
                "--quiet",
                "compile",
                "--project-dir",
                str(project),
                "--profiles-dir",
                str(project),
                "--target-path",
                str(tmp / "target"),
                "--log-path",
                str(tmp / "logs"),
            ]
        )
        if not result.success:
            raise RuntimeError(f"dbt compile failed: {result.exception}")
        return (tmp / COMPILED).read_text()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def connect(compiled_sql: str, threads: int) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(":memory:", config={"threads": threads})
    con.execute("set TimeZone = 'UTC'")
    con.execute(
        "create table obs (series_key varchar, period_start date, vintage_from timestamptz,"
        " vintage_seq integer, publish_id varchar, row_kind varchar, value decimal(38, 12))"
    )
    con.execute("create table publishes (publish_id varchar, published_at timestamptz)")
    con.execute(compiled_sql)
    return con


def load(con: duckdb.DuckDBPyConnection, h: History) -> None:
    con.execute("delete from obs")
    con.execute("delete from publishes")
    if h.rows:
        params = [
            x
            for r in h.rows
            for x in (r.series_key, r.period_start, r.vintage_from, r.vintage_seq, r.publish_id, r.row_kind, r.value)
        ]
        con.execute("insert into obs values " + ", ".join(["(?, ?, ?, ?, ?, ?, ?)"] * len(h.rows)), params)
    if h.ledger:
        params = [x for p in h.ledger for x in (p.publish_id, p.published_at)]
        con.execute("insert into publishes values " + ", ".join(["(?, ?)"] * len(h.ledger)), params)


def sql_as_of(con: duckdb.DuckDBPyConnection, t: datetime, s: datetime) -> Counter[tuple[object, ...]]:
    rows = con.execute(
        "select series_key, period_start, vintage_from, vintage_seq, publish_id, value"
        " from k2e_as_of(?::timestamptz, ?::timestamptz)",
        [t, s],
    ).fetchall()
    return Counter(tuple(r) for r in rows)


def sql_as_of_batch(
    con: duckdb.DuckDBPyConnection, queries: list[tuple[datetime, datetime]]
) -> list[Counter[tuple[object, ...]]]:
    """All of an example's (T, S) pairs in one UNION ALL statement, one round trip."""
    sql = " union all ".join(
        f"select {i} as qi, series_key, period_start, vintage_from, vintage_seq, publish_id, value"
        " from k2e_as_of(?::timestamptz, ?::timestamptz)"
        for i in range(len(queries))
    )
    out: list[Counter[tuple[object, ...]]] = [Counter() for _ in queries]
    for qi, *row in con.execute(sql, [x for q in queries for x in q]).fetchall():
        out[qi][tuple(row)] += 1
    return out


def compare(got: Counter[tuple[object, ...]], h: History, t: datetime, s: datetime) -> None:
    want = oracle_as_of(h, t, s)
    if got != want:
        raise OracleMismatch(
            f"T={t.isoformat()} S={s.isoformat()}\n"
            f"  only in SQL:    {sorted(map(str, got - want))}\n"
            f"  only in oracle: {sorted(map(str, want - got))}"
        )


# ---------------------------------------------------------------- hand-computed cases


def worked_cases() -> list[tuple[str, History, list[tuple[datetime, datetime, set[tuple[object, ...]]]]]]:
    """DESIGN 6.3 example (V1, S1, V2, S2, S3), a retraction and a withdrawal, answers by hand."""
    k, p = "abs.lf:M13.3.1599.20.AUS.M", date(2026, 3, 1)
    v1, v2 = B + timedelta(days=1), B + timedelta(days=31)
    s1, s2 = v1 + timedelta(hours=1), v2 + timedelta(hours=1)
    s3 = s2 + timedelta(days=1)
    between_v = v1 + timedelta(days=1)
    between_s = s2 + timedelta(hours=1)
    r1 = Row(k, p, v1, 0, "p1", "value", Decimal("4.1"))
    r2 = Row(k, p, v2, 0, "p2", "value", Decimal("4.3"))
    r3 = Row(k, p, v2, 0, "p3", "value", Decimal("4.2"))
    ledger = (Publish("p1", s1), Publish("p2", s2), Publish("p3", s3))
    design = History((r1, r2, r3), ledger)
    retraction = History((r1, r2, Row(k, p, v2, 0, "p3", "retracted", None)), ledger)
    withdrawal = History((r1, Row(k, p, v2, 0, "p2", "withdrawn", None)), ledger[:2])
    return [
        (
            "design-6.3",
            design,
            [
                (between_v, s1, {r1.projected()}),  # as of T between V1 and V2, from S1: 4.1
                (between_v, FAR_FUTURE, {r1.projected()}),
                (between_v, s1 - US, set()),  # nothing visible before S1
                (s1, s1, {r1.projected()}),  # latest exactly at S1
                (between_s, between_s, {r2.projected()}),  # latest as served between S2 and S3: 4.3
                (FAR_FUTURE, FAR_FUTURE, {r3.projected()}),  # latest now: 4.2
            ],
        ),
        (
            "retraction",
            retraction,
            [
                (between_s, between_s, {r2.projected()}),
                (s3, s3, {r1.projected()}),  # the previous vintage applies again
                (FAR_FUTURE, FAR_FUTURE, {r1.projected()}),
            ],
        ),
        (
            "withdrawal",
            withdrawal,
            [
                (between_v, FAR_FUTURE, {r1.projected()}),
                (s1 + timedelta(hours=1), s1 + timedelta(hours=1), {r1.projected()}),
                (FAR_FUTURE, FAR_FUTURE, set()),  # the withdrawal ends r1
            ],
        ),
    ]


def run_worked_cases(con: duckdb.DuckDBPyConnection) -> int:
    passed = 0
    for name, h, queries in worked_cases():
        load(con, h)
        ok = True
        for t, s, expected in queries:
            want = Counter(expected)
            if sql_as_of(con, t, s) != want or oracle_as_of(h, t, s) != want:
                print(f"worked case {name} failed at T={t} S={s}")
                ok = False
        passed += ok
    return passed


# ---------------------------------------------------------------- measurement


class Stats:
    def __init__(self) -> None:
        self.durations: list[float] = []
        self.queries = 0
        self.rows: list[int] = []
        self.publishes: list[int] = []
        self.keys: list[int] = []
        self.cover = Counter[str]()
        self.first_failure_after: int | None = None  # passing examples before the first mismatch

    def record(self, h: History, queries: list[tuple[datetime, datetime]], seconds: float) -> None:
        self.durations.append(seconds)
        self.queries += len(queries)
        self.rows.append(len(h.rows))
        self.publishes.append(len(h.ledger))
        self.keys.append(len({(r.series_key, r.period_start) for r in h.rows}))
        ledgered = {p.publish_id for p in h.ledger}
        published_at = {p.published_at for p in h.ledger}
        vintage_from = {r.vintage_from for r in h.rows}
        live = [r for r in h.rows if r.publish_id in ledgered]
        self.cover["boundary_queries"] += sum(s in published_at and t in vintage_from for t, s in queries)
        self.cover["rows_without_ledger_row"] += len(h.rows) - len(live)
        self.cover["retracted_rows"] += sum(r.row_kind == "retracted" for r in live)
        self.cover["withdrawn_rows"] += sum(r.row_kind == "withdrawn" for r in live)
        self.cover["facts_published_more_than_once"] += sum(n > 1 for n in Counter(r.fact for r in live).values())
        seqs_per_vf: dict[datetime, set[int]] = defaultdict(set)
        for r in live:
            seqs_per_vf[r.vintage_from].add(r.vintage_seq)
        self.cover["vintage_from_ties"] += sum(len(v) > 1 for v in seqs_per_vf.values())


def pct(values: list[float], q: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(q * len(ordered)))]


def run_property(
    con: duckdb.DuckDBPyConnection, examples: int, seed: int, stats: Stats, batched: bool
) -> OracleMismatch | None:
    @hypothesis_seed(seed)
    @settings(
        max_examples=examples,
        deadline=None,
        database=None,
        phases=[Phase.generate, Phase.shrink],
        report_multiple_bugs=False,
        print_blob=True,
    )
    @given(cases())
    def as_of_matches_oracle(case: tuple[History, list[tuple[datetime, datetime]]]) -> None:
        h, drawn = case
        # Sweep: latest as served at every publish instant, so each system-time
        # boundary is hit exactly (added after system-to survived 2 of 4 E5 runs).
        queries = drawn + [(p.published_at, p.published_at) for p in h.ledger]
        started = time.perf_counter()
        load(con, h)
        try:
            results = sql_as_of_batch(con, queries) if batched else [sql_as_of(con, t, s) for t, s in queries]
            for (t, s), got in zip(queries, results, strict=True):
                compare(got, h, t, s)
        except OracleMismatch:
            if stats.first_failure_after is None:
                stats.first_failure_after = len(stats.durations)
            raise
        stats.record(h, queries, time.perf_counter() - started)

    try:
        as_of_matches_oracle()
    except OracleMismatch as e:
        return e
    return None


# ---------------------------------------------------------------- main


def machine() -> dict[str, object]:
    model = ""
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    usable = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count()
    return {"cpu_model": model, "cpu_count": os.cpu_count(), "cpus_usable": usable}


def run_all_mutants(args: argparse.Namespace) -> int:
    """E5: each mutant in its own process, so each is a fresh session with one compile."""
    survived = []
    for name in MUTANTS:
        cmd = [sys.executable, __file__, "--mutant", name, "--examples", str(args.examples)]
        if args.seed is not None:
            cmd += ["--seed", str(args.seed)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        code = proc.returncode
        verdict = {0: "killed", 1: "SURVIVED"}.get(code, f"ERROR exit {code}")
        detail = [line for line in proc.stdout.splitlines() if line.startswith(f"mutant {name}:")]
        print(f"E5 mutant {name}: {verdict}" + (f" ({detail[0].split(': ', 1)[1]})" if detail else ""))
        if code != 0:
            survived.append(name)
    print("E5 pass: all mutants killed" if not survived else f"E5 fail: {survived}")
    return 0 if not survived else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mutant", nargs="?", const="sys-visible", choices=[*MUTANTS, "all"])
    parser.add_argument("--examples", type=int, default=200)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--duckdb-threads", type=int, default=None)
    parser.add_argument("--unbatched", action="store_true", help="one query per (T, S) instead of one per example")
    args = parser.parse_args()
    if args.mutant == "all":
        return run_all_mutants(args)

    info = machine()
    seed = args.seed if args.seed is not None else random.getrandbits(32)
    threads = args.duckdb_threads or int(info["cpus_usable"] or 1)
    versions = {p: version(p) for p in ("dbt-core", "dbt-duckdb", "duckdb", "hypothesis")}
    versions["python"] = sys.version.split()[0]
    print(f"versions {json.dumps(versions)}")
    print(f"machine {json.dumps(info)} duckdb_threads={threads} batched={not args.unbatched}")
    print(f"hypothesis seed {seed} (reproduce with --seed {seed})")

    started = time.perf_counter()
    compiled = compile_macro(args.mutant)
    compile_seconds = time.perf_counter() - started
    compile_calls = 1
    print(f"dbt compile: in-process dbtRunner, {compile_calls} call, {compile_seconds:.2f} s")

    started = time.perf_counter()
    con = connect(compiled, threads)
    setup_seconds = time.perf_counter() - started

    worked_passed = 0
    if not args.mutant:  # mutants are judged by the oracle alone
        worked_passed = run_worked_cases(con)

    stats = Stats()
    started = time.perf_counter()
    mismatch = run_property(con, args.examples, seed, stats, batched=not args.unbatched)
    hypothesis_seconds = time.perf_counter() - started

    if args.mutant:
        if mismatch is None:
            print(f"E2 fail: mutant {args.mutant} survived {len(stats.durations)} examples")
            return 1
        print("".join(traceback.format_exception_only(mismatch)).rstrip())
        print(
            f"mutant {args.mutant}: first mismatch after {stats.first_failure_after} passing examples;"
            f" session {time.perf_counter() - SESSION_START:.1f} s including shrinking"
        )
        print(f"E2 pass: mutant {args.mutant} killed")
        return 0

    n = len(stats.durations)
    per_example = hypothesis_seconds / n if n else float("inf")
    fixed = IMPORT_SECONDS + 2 * compile_seconds
    projected = fixed + SUITE_WEIGHT * SUITE_MIN_EXAMPLES * per_example
    max_pr = int((BUDGET_SECONDS - fixed) / (SUITE_WEIGHT * per_example)) if n else 0
    session_seconds = time.perf_counter() - SESSION_START

    e1_checks = {
        "dbt_compile_calls_is_1": compile_calls == 1,
        "examples_at_least_200": n >= 200,
        "no_mismatch": mismatch is None,
        "worked_cases_3_of_3": worked_passed == 3,
        "coverage_all_nonzero": all(stats.cover[c] > 0 for c in stats.cover) and len(stats.cover) == 6,
        "max_rows_at_least_40": bool(stats.rows) and max(stats.rows) >= 40,
        "session_under_60s": session_seconds < BUDGET_SECONDS,
    }
    e4_pass = projected < BUDGET_SECONDS
    summary = {
        "mode": "E1",
        "seed": seed,
        "examples": n,
        "queries": stats.queries,
        "queries_per_example": round(stats.queries / n, 2) if n else 0,
        "failures": 0 if mismatch is None else 1,
        "dbt_compile_calls": compile_calls,
        "import_seconds": round(IMPORT_SECONDS, 3),
        "dbt_compile_seconds": round(compile_seconds, 3),
        "duckdb_setup_seconds": round(setup_seconds, 3),
        "hypothesis_seconds": round(hypothesis_seconds, 3),
        "examples_per_second": round(n / hypothesis_seconds, 1) if n else 0,
        "seconds_per_example_wall": round(per_example, 5),
        "body_ms": {
            "mean": round(1000 * statistics.fmean(stats.durations), 3) if n else None,
            "median": round(1000 * statistics.median(stats.durations), 3) if n else None,
            "p95": round(1000 * pct(stats.durations, 0.95), 3) if n else None,
            "max": round(1000 * max(stats.durations), 3) if n else None,
        },
        "rows_per_example": {"median": statistics.median(stats.rows), "max": max(stats.rows)} if n else None,
        "publishes_per_example": {"median": statistics.median(stats.publishes), "max": max(stats.publishes)}
        if n
        else None,
        "keys_per_example": {"median": statistics.median(stats.keys), "max": max(stats.keys)} if n else None,
        "coverage": dict(stats.cover),
        "worked_cases_passed": worked_passed,
        "projected_suite_seconds": round(projected, 2),
        "max_pr_examples_per_property": max_pr,
        "session_seconds": round(session_seconds, 3),
        "e1_checks": e1_checks,
        "e4_pass": e4_pass,
        "versions": versions,
        "machine": info,
        "duckdb_threads": threads,
        "batched": not args.unbatched,
    }
    if mismatch is not None:
        print("".join(traceback.format_exception_only(mismatch)).rstrip())
    print(f"session_seconds={session_seconds:.3f}")
    print("E1 " + ("pass" if all(e1_checks.values()) else f"fail: {[k for k, v in e1_checks.items() if not v]}"))
    print(
        f"E4 {'pass' if e4_pass else 'fail'}: projected suite {projected:.1f} s at {SUITE_MIN_EXAMPLES} examples per property"
    )
    print("SUMMARY " + json.dumps(summary, default=str))
    return 0 if all(e1_checks.values()) and e4_pass else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:
        traceback.print_exc()
        sys.exit(2)
