"""Command-line entry point: `uv run pepstudy <command>`."""

import argparse
from collections import Counter

from pepstudy import dataset, gitrepo, history
from pepstudy.cleaning import CleaningLog
from pepstudy.config import OUTPUT_DIR, PINNED_COMMIT


def cmd_fetch() -> None:
    """Obtain the studied repository and verify the pinned commit."""
    gitrepo.fetch()


def cmd_check() -> None:
    """Print a quick sanity summary of the pinned snapshot."""
    peps = [p for p in gitrepo.list_files("peps") if dataset.PEP_FILE.match(p)]
    print(f"Pinned commit: {PINNED_COMMIT}")
    print(f"PEP documents at the pinned commit: {len(peps)}")


def cmd_extract() -> None:
    """Parse headers and git history into output/ CSVs and log every cleaning decision."""
    log = CleaningLog()
    peps = dataset.build(log)
    dataset.write_csv(peps)
    decisions = history.build(peps, log)
    history.write_csv(decisions)
    (OUTPUT_DIR / "cleaning_log.md").write_text(log.to_markdown(), encoding="utf-8")

    authors = {a for p in peps for a in p.authors}
    print(f"PEPs extracted: {len(peps)}")
    print(f"Distinct authors (after merging spellings): {len(authors)}")
    print("Status counts:")
    for status, count in Counter(p.status for p in peps).most_common():
        print(f"  {status:<12} {count:>4}")
    timed = [d for d in decisions if d.days_to_decision is not None and not d.timing_excluded]
    print(f"PEPs with a usable decision date: {len(timed)}")
    print("Wrote peps.csv, decisions.csv and cleaning_log.md in output/")


COMMANDS = {"fetch": cmd_fetch, "check": cmd_check, "extract": cmd_extract}


def main() -> None:
    """Parse the command line and run the chosen command."""
    parser = argparse.ArgumentParser(prog="pepstudy", description=__doc__)
    parser.add_argument("command", choices=sorted(COMMANDS))
    args = parser.parse_args()
    COMMANDS[args.command]()
