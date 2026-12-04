"""Entry point for the `k2e` command. Argument parsing only; logic lives in sibling modules."""

import argparse
import sys
from importlib.metadata import version
from pathlib import Path

from k2e_cli.fixtures import RecordError, parse_row_filters, record_fixture, urllib_fetcher

# The repository's own directory, whatever the working directory: workspace packages are
# installed editable, so this file sits at packages/k2e-cli/src/k2e_cli/ in the repository.
GOLDEN_ROOT = Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "golden"
# Fail closed: M0.8b adds the contract precondition (confirmed licence and access terms) and
# replaces this constant with that check. No publisher is contacted before then.
RECORDING_ENABLED = False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="k2e", description="K2 Economics Platform CLI")
    parser.add_argument("--version", action="version", version=version("k2e-cli"))
    sub = parser.add_subparsers(dest="group")
    fixtures = sub.add_parser("fixtures", help="golden fixtures").add_subparsers(
        dest="action", required=True
    )
    rec = fixtures.add_parser("record", help="record a real golden fixture")
    rec.add_argument("source")
    rec.add_argument("url")
    rec.add_argument("--name", required=True)
    rec.add_argument("--row-filter", action="append", default=[], metavar="COLUMN=VALUE")
    rec.add_argument("--header-row", type=int, default=0)
    rec.add_argument("--size-reason")
    args = parser.parse_args(argv)
    if args.group != "fixtures":
        return 0
    if not RECORDING_ENABLED:
        print(
            "error: recording is disabled until M0.8b adds the Source contract precondition "
            "(confirmed licence and access terms); no request was sent",
            file=sys.stderr,
        )
        return 2
    try:
        path = record_fixture(
            root=GOLDEN_ROOT,
            source=args.source,
            url=args.url,
            name=args.name,
            fetch=urllib_fetcher,
            row_filters=parse_row_filters(args.row_filter),
            header_row=args.header_row,
            size_reason=args.size_reason,
        )
    except (RecordError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(path)
    return 0
