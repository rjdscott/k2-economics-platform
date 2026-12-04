"""Entry point for the `k2e` command. Pure argument parsing; no side effects beyond stdout."""

import argparse
from importlib.metadata import version


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="k2e", description="K2 Economics Platform CLI")
    parser.add_argument("--version", action="version", version=version("k2e-cli"))
    parser.parse_args(argv)
    return 0
