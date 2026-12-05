"""Command-line entry point: `uv run pepstudy <command>`."""

import argparse

from pepstudy import gitrepo
from pepstudy.config import PINNED_COMMIT


def cmd_fetch() -> None:
    """Obtain the studied repository and verify the pinned commit."""
    gitrepo.fetch()


def cmd_check() -> None:
    """Print a quick sanity summary of the pinned snapshot."""
    peps = [p for p in gitrepo.list_files("peps") if p.endswith((".rst", ".txt"))]
    print(f"Pinned commit: {PINNED_COMMIT}")
    print(f"PEP source files at the pinned commit: {len(peps)}")


COMMANDS = {"fetch": cmd_fetch, "check": cmd_check}


def main() -> None:
    """Parse the command line and run the chosen command."""
    parser = argparse.ArgumentParser(prog="pepstudy", description=__doc__)
    parser.add_argument("command", choices=sorted(COMMANDS))
    args = parser.parse_args()
    COMMANDS[args.command]()
