"""Command-line entry point: `uv run pepstudy <command>`."""

import argparse
from collections import Counter

from pepstudy import charts, dataset, gitrepo, history, metrics, report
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


def extract() -> tuple[list[dataset.Pep], list[history.Decision], CleaningLog]:
    """Parse headers and git history, write the CSVs and the cleaning log."""
    log = CleaningLog()
    peps = dataset.build(log)
    dataset.write_csv(peps)
    decisions = history.build(peps, log)
    history.write_csv(decisions)
    (OUTPUT_DIR / "cleaning_log.md").write_text(log.to_markdown(), encoding="utf-8")
    return peps, decisions, log


def cmd_extract() -> None:
    """Parse headers and git history into output/ CSVs and log every cleaning decision."""
    peps, decisions, _ = extract()
    authors = {a for p in peps for a in p.authors}
    print(f"PEPs extracted: {len(peps)}")
    print(f"Distinct authors (after merging spellings): {len(authors)}")
    print("Status counts:")
    for status, count in Counter(p.status for p in peps).most_common():
        print(f"  {status:<12} {count:>4}")
    timed = [d for d in decisions if d.days_to_decision is not None and not d.timing_excluded]
    print(f"PEPs with a usable decision date: {len(timed)}")
    print("Wrote peps.csv, decisions.csv and cleaning_log.md in output/")


def analyse() -> dict[str, str]:
    """Extract, compute every result block, draw the charts; return the blocks."""
    peps, decisions, log = extract()
    blocks = metrics.compute(peps, decisions, log)
    report.write_results(blocks)
    timed = [d for d in decisions if d.days_to_decision is not None and not d.timing_excluded]
    yearly = metrics.yearly(peps)
    charts.peps_per_year(yearly)
    charts.new_authors_per_year(yearly)
    charts.days_to_decision(timed)
    print("Wrote results.md and charts (peps_per_year, new_authors_per_year,")
    print("days_to_decision .png) in output/")
    return blocks


def cmd_analyse() -> None:
    """Compute all results into output/."""
    analyse()


def cmd_report(*, check: bool) -> None:
    """Copy the computed tables into docs/report.md (--check: only verify) and check links."""
    blocks_ok = report.sync(analyse(), check=check)
    links_ok = report.check_links()
    if check and not (blocks_ok and links_ok):
        raise SystemExit(1)


def cmd_all() -> None:
    """Run everything from a fresh clone and verify the report against the output."""
    cmd_fetch()
    cmd_report(check=True)


def main() -> None:
    """Parse the command line and run the chosen command."""
    parser = argparse.ArgumentParser(prog="pepstudy", description=__doc__)
    parser.add_argument(
        "command", choices=["all", "analyse", "check", "extract", "fetch", "report"]
    )
    parser.add_argument(
        "--check", action="store_true", help="report: verify docs/report.md, do not change it"
    )
    args = parser.parse_args()
    match args.command:
        case "fetch":
            cmd_fetch()
        case "check":
            cmd_check()
        case "extract":
            cmd_extract()
        case "analyse":
            cmd_analyse()
        case "report":
            cmd_report(check=args.check)
        case "all":
            cmd_all()
