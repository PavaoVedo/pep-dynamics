"""Reconstruct each PEP's status history from git and date its decision."""

import csv
import re
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import date, datetime

from pepstudy import gitrepo
from pepstudy.cleaning import CleaningLog
from pepstudy.config import BDFL_RETIREMENT, CHANGE_COMMITS, OUTPUT_DIR, PINNED_COMMIT
from pepstudy.dataset import Pep

# Old spellings and retired statuses found in the history, mapped to PEP 1's current statuses.
STATUS_ALIASES = {
    "Acepted": "Accepted",  # typo
    "Approved": "Accepted",
    "Draught": "Draft",  # typo
    "Incomplete": "Draft",  # early status for unfinished drafts (2000)
    "Withdrawal": "Withdrawn",  # typo
    "Complete": "Final",
    "Finished": "Final",
    "Replaced": "Superseded",
    "Postponed": "Deferred",
}

# For each current outcome, the statuses that record that outcome. "Final" records that an
# accepted change shipped; it is used as the decision only when no earlier Accepted exists.
OUTCOME_STATUSES = {
    "accepted": {"Accepted", "Provisional", "Final"},
    "rejected": {"Rejected"},
    "withdrawn": {"Withdrawn"},
}

# Commits that changed many statuses at once *as catch-up housekeeping*, not as the decision
# itself. Reviewed by hand (see docs/worklog.md, Step 3); their own messages say so, e.g.
# "Some are marked final years after the work was completed". Decisions dated by one of these
# commits are excluded from the timing analysis. Batch commits that ARE the decision (e.g.
# "Accept PEP 8016 and reject other governance proposals") are deliberately not listed.
HOUSEKEEPING_COMMITS = {
    "e31746e7fc5689491e7ea0d4a1b9c915358b18db",  # 2007 "Change the status of a whole lotta PEPs"
    "9ec804df3f46031fd068abe71c4726fcfdd8b372",  # 2009 "a whole slew of peps that are implemented"
    "3cad6227078a319f80ec99c94bf2a48dbcb2df77",  # 2012 header tweaks for the historical index
    "5a8151b527d51d8f37ee1136270e71d8b3be423c",  # 2005 "PEPs ... can be marked as Final"
    "d8411b76d7cc70a46abdfab5826d1d5c235b061e",  # 2018 "Mark several PEPs as final"
    "307dda38d4e7a5760dd4979ae9978a4eb1e70589",  # 2018 new "Provisional" status introduced
    "4f8825e20aaebbb2d3e3f79f60e2175825f20590",  # 2022 packaging PEPs reclassified as Final
    "5bdec964dafe1f7d63f17822171eace92190d60f",  # 2023 "Add a governance topic"
    "f866e77409305866038471574f075cd8d83eee9e",  # 2026 "Mark various accepted PEPs as Final"
}

# A PEP file in any directory the repository has used: pep-NNNN.txt / .rst at the root (old)
# or under peps/ (since 2023). Matching on the number makes renames and moves irrelevant.
PEP_PATH = re.compile(r"pep-(?P<number>\d{4})\.(?:txt|rst)$")


@dataclass
class Decision:
    """When and how a PEP's current outcome was recorded in git."""

    number: int
    outcome: str
    first_status: str
    first_seen: date
    decision_status: str
    decision_date: date | None
    decision_commit: str
    days_to_decision: int | None
    era: str
    timing_excluded: str  # empty if the record is used for timing, else the reason


def status_transitions(log: CleaningLog) -> dict[int, list[tuple[date, str, str]]]:
    """Return, per PEP number, every (date, commit, status) where its Status line changed.

    One `git log` over the whole history up to the pinned commit, showing only the diff lines
    of commits that add or remove a `Status:` header line (-G). `--no-renames` makes a moved
    file appear as a plain addition; because we key by PEP number and skip "changes" to the
    same status, moves and renames do not create fake transitions.
    """
    out = gitrepo.git(
        "log",
        PINNED_COMMIT,  # never anything newer than the pinned commit
        "--reverse",  # oldest first
        "--format=@@@ %H %aI",  # author date: when the change was made, not when re-applied
        "-p",
        "-U0",
        "--no-renames",
        "-G^Status:",
        "--",
        ":(glob)**/pep-[0-9][0-9][0-9][0-9].*",
    )
    transitions: dict[int, list[tuple[date, str, str]]] = defaultdict(list)
    commit, when, number = "", date.min, None
    for line in out.splitlines():
        if line.startswith("@@@ "):
            _, commit, stamp = line.split()
            when = datetime.fromisoformat(stamp).date()
        elif line.startswith("+++ "):
            match = PEP_PATH.search(line)
            number = int(match["number"]) if match else None
        elif number is not None and line.startswith("+Status:"):
            raw = line.removeprefix("+Status:").strip()
            if raw in STATUS_ALIASES:
                log.hit("status-alias", f"PEP {number}: {raw} -> {STATUS_ALIASES[raw]}")
            status = STATUS_ALIASES.get(raw, raw)
            seq = transitions[number]
            if status and (not seq or seq[-1][2] != status):
                seq.append((when, commit, status))
    return transitions


def era_of(day: date, sc_start: date) -> str:
    """Name the governance era a date falls in."""
    if day < date.fromisoformat(BDFL_RETIREMENT):
        return "BDFL"
    if day < sc_start:
        return "transition"
    return "steering-council"


def change_dates() -> dict[str, date]:
    """Read the author date of each process-change commit from git."""
    return {
        name: datetime.fromisoformat(gitrepo.git("log", "-1", "--format=%aI", sha).strip()).date()
        for name, sha in CHANGE_COMMITS.items()
    }


def build(peps: list[Pep], log: CleaningLog) -> list[Decision]:
    """Date each PEP's decision and log every exclusion from the timing analysis."""
    log.rule(
        "status-alias", "Status line in history with an old or misspelled status; mapped to PEP 1"
    )
    log.rule("no-history", "PEP has no Status line in git history; excluded from timing")
    log.rule("no-decision", "PEP has no decision yet (open, living or joke); not timed")
    log.rule("superseded", "Superseded PEP; not timed (was decided, then replaced)")
    log.rule("born-decided", "First recorded status is already a decision; excluded from timing")
    log.rule("housekeeping", "Decision recorded by a hand-reviewed catch-up commit; not timed")
    log.rule("before-created", "Decision dated before the Created header; excluded from timing")

    transitions = status_transitions(log)

    sc_start = change_dates()["steering_council"]
    decisions = []
    for pep in peps:
        seq = transitions.get(pep.number, [])
        if not seq:
            log.hit("no-history", f"PEP {pep.number}")
            continue
        first_day, _, first_status = seq[0]
        record = Decision(
            number=pep.number,
            outcome=pep.outcome,
            first_status=first_status,
            first_seen=first_day,
            decision_status="",
            decision_date=None,
            decision_commit="",
            days_to_decision=None,
            era="",
            timing_excluded="",
        )
        decisions.append(record)

        if pep.outcome in {"open", "living", "joke"}:
            record.timing_excluded = "no-decision"
            log.hit("no-decision", f"PEP {pep.number} ({pep.status})")
            continue
        if pep.outcome == "superseded":
            record.timing_excluded = "superseded"
            log.hit("superseded", f"PEP {pep.number}")
            continue

        # The decision is the first move into a status of the PEP's *current* outcome. Matching
        # the current outcome matters: e.g. PEP 289 was rejected in 2002, then revived and
        # accepted, so its decision is the later acceptance, not the first rejection.
        targets = OUTCOME_STATUSES[pep.outcome]
        index, (day, commit, status) = next((i, t) for i, t in enumerate(seq) if t[2] in targets)
        record.decision_status = status
        record.decision_date = day
        record.decision_commit = commit
        record.days_to_decision = (day - pep.created).days
        record.era = era_of(day, sc_start)

        if index == 0:
            record.timing_excluded = "born-decided"
            log.hit("born-decided", f"PEP {pep.number} ({status})")
        elif commit in HOUSEKEEPING_COMMITS:
            record.timing_excluded = "housekeeping"
            log.hit("housekeeping", f"PEP {pep.number} ({commit[:8]})")
        elif record.days_to_decision < 0:
            record.timing_excluded = "before-created"
            log.hit("before-created", f"PEP {pep.number} ({record.days_to_decision} days)")
    return decisions


def write_csv(decisions: list[Decision]) -> None:
    """Write output/decisions.csv with one row per PEP."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = [asdict(d) for d in decisions]
    with (OUTPUT_DIR / "decisions.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
