"""Compute every number in Part 2 of the report, as named Markdown blocks."""

import statistics
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from datetime import date

from pepstudy.cleaning import CleaningLog
from pepstudy.config import PINNED_COMMIT
from pepstudy.dataset import Pep
from pepstudy.history import Decision, change_dates, era_of

ERAS = ("BDFL", "transition", "steering-council")
DECIDED = ("accepted", "rejected", "withdrawn", "superseded")
TOP_N = 10  # "most active authors" = the 10 authors with the most PEPs


def pct(part: int, whole: int) -> str:
    """Format a share as a percentage with one decimal ("-" if the whole is zero)."""
    return f"{100 * part / whole:.1f}%" if whole else "-"


def table(header: list[str], rows: Iterable[list[object]]) -> str:
    """Render a Markdown table; columns after the first are right-aligned."""
    lines = ["| " + " | ".join(header) + " |"]
    lines.append("|" + "|".join(["---"] + ["---:"] * (len(header) - 1)) + "|")
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def spread(days: list[int]) -> list[object]:
    """Return n, median and interquartile range of a list of durations in days."""
    if not days:
        return [0, "-", "-"]
    if len(days) == 1:
        return [1, days[0], "-"]
    q1, _, q3 = statistics.quantiles(days, n=4, method="inclusive")
    return [len(days), round(statistics.median(days)), f"{round(q1)}-{round(q3)}"]


def compute(peps: list[Pep], decisions: list[Decision], log: CleaningLog) -> dict[str, str]:
    """Return {block name: Markdown} for every result used in the report."""
    sc_start = change_dates()["steering_council"]
    by_number = {d.number: d for d in decisions}
    timed = [d for d in decisions if d.days_to_decision is not None and not d.timing_excluded]

    def created_era(pep: Pep) -> str:
        return era_of(pep.created, sc_start)

    blocks = {
        "snapshot": _snapshot(peps, timed),
        "statuses": _statuses(peps),
        "outcomes": _outcomes(peps),
        "timing": _timing(timed),
        "participation": _participation(peps),
        "eras_outcomes": _eras_outcomes(peps, created_era),
        "eras_timing": _eras_timing(timed),
        "eras_participation": _eras_participation(peps, created_era, sc_start),
        "eras_roles": _eras_roles(peps, created_era),
        "delegates": _delegates(peps, by_number),
        "deciders": _deciders(peps, by_number),
        "eras_concentration": _eras_concentration(peps, created_era),
        "cleaning": log.to_markdown(),
    }
    blocks["summary"] = _summary(peps, decisions, timed)
    return blocks


def _summary(peps: list[Pep], decisions: list[Decision], timed: list[Decision]) -> str:
    """Key findings for the README, every number computed here."""
    decided = [p for p in peps if p.outcome in DECIDED]
    c = Counter(p.outcome for p in decided)
    authors = Counter(a for p in peps for a in p.authors)
    one = sum(1 for n in authors.values() if n == 1)

    def median_days(outcome: str, era: str) -> int:
        days = [
            d.days_to_decision
            for d in timed
            if d.outcome == outcome and d.era == era and d.days_to_decision is not None
        ]
        return round(statistics.median(days))

    def delegated_share(era: str) -> str:
        by_number = {d.number: d for d in decisions}
        ar = [
            p
            for p in peps
            if p.outcome in {"accepted", "rejected"}
            and p.number in by_number
            and by_number[p.number].era == era
        ]
        return pct(sum(1 for p in ar if p.delegates), len(ar))

    return (
        f"- Of {len(decided)} decided PEPs, {pct(c['accepted'], len(decided))} were accepted, "
        f"{pct(c['rejected'], len(decided))} rejected by the decision-makers and "
        f"{pct(c['withdrawn'], len(decided))} withdrawn by their own authors.\n"
        f"- {len(authors)} people have written a PEP; {pct(one, len(authors))} of them wrote "
        "only one.\n"
        "- After the BDFL era ended (2018) and the Steering Council took over (2019), the median "
        f"time to accept a PEP rose from {median_days('accepted', 'BDFL')} to "
        f"{median_days('accepted', 'steering-council')} days, while rejections got faster "
        f"({median_days('rejected', 'BDFL')} to {median_days('rejected', 'steering-council')} "
        "days).\n"
        "- Delegated accept/reject decisions rose from "
        f"{delegated_share('BDFL')} to {delegated_share('steering-council')}, but power stays "
        "with a small, self-renewing group: the council still decides most PEPs itself.\n"
    )


def _snapshot(peps: list[Pep], timed: list[Decision]) -> str:
    authors = {a for p in peps for a in p.authors}
    return table(
        ["Measure", "Value"],
        [
            ["Pinned commit of python/peps", f"`{PINNED_COMMIT}`"],
            ["PEP documents", len(peps)],
            ["Distinct authors (after merging spellings)", len(authors)],
            ["PEPs with a usable decision date", len(timed)],
            ["Oldest `Created` date", min(p.created for p in peps)],
            ["Newest `Created` date", max(p.created for p in peps)],
        ],
    )


def _statuses(peps: list[Pep]) -> str:
    counts = Counter(p.status for p in peps)
    return table(
        ["Status", "PEPs", "Share"],
        [[s, n, pct(n, len(peps))] for s, n in counts.most_common()] + [["Total", len(peps), ""]],
    )


def _outcomes(peps: list[Pep]) -> str:
    """Outcomes among PEPs that have one, for all PEPs and for Standards Track only."""
    rows = []
    for label, subset in (
        ("All types", peps),
        ("Standards Track", [p for p in peps if p.type == "Standards Track"]),
    ):
        decided = [p for p in subset if p.outcome in DECIDED]
        counts = Counter(p.outcome for p in decided)
        no = counts["rejected"] + counts["withdrawn"]
        rows.append(
            [
                label,
                len(decided),
                f"{counts['accepted']} ({pct(counts['accepted'], len(decided))})",
                f"{counts['rejected']} ({pct(counts['rejected'], len(decided))})",
                f"{counts['withdrawn']} ({pct(counts['withdrawn'], len(decided))})",
                f"{counts['superseded']} ({pct(counts['superseded'], len(decided))})",
                pct(no, len(decided)),
            ]
        )
    return table(
        ["PEPs", "Decided", "Accepted", "Rejected", "Withdrawn", "Superseded", "Not accepted"],
        rows,
    )


def _timing(timed: list[Decision]) -> str:
    rows = []
    for outcome in ("accepted", "rejected", "withdrawn"):
        days = [d.days_to_decision for d in timed if d.outcome == outcome]
        rows.append([outcome, *spread([x for x in days if x is not None])])
    every = [d.days_to_decision for d in timed if d.days_to_decision is not None]
    rows.append(["all", *spread(every)])
    return table(["Outcome", "PEPs", "Median days", "Middle 50% (days)"], rows)


def _participation(peps: list[Pep]) -> str:
    per_author = Counter(a for p in peps for a in p.authors)
    slots = sum(per_author.values())
    top = [name for name, _ in per_author.most_common(TOP_N)]
    with_top = sum(1 for p in peps if any(a in top for a in p.authors))
    top_slots = sum(per_author[a] for a in top)
    one_pep = sum(1 for n in per_author.values() if n == 1)
    solo = sum(1 for p in peps if len(p.authors) == 1)
    return table(
        ["Measure", "Value"],
        [
            ["Distinct authors", len(per_author)],
            ["Authorships (author-PEP pairs)", slots],
            ["Authors with exactly one PEP", f"{one_pep} ({pct(one_pep, len(per_author))})"],
            ["PEPs written by the single most active author", per_author.most_common(1)[0][1]],
            [
                f"Authorships held by the top {TOP_N} authors",
                f"{top_slots} ({pct(top_slots, slots)})",
            ],
            [
                f"PEPs with at least one top-{TOP_N} author",
                f"{with_top} ({pct(with_top, len(peps))})",
            ],
            ["PEPs with a single author", f"{solo} ({pct(solo, len(peps))})"],
        ],
    )


def _eras_outcomes(peps: list[Pep], era: Callable[[Pep], str]) -> str:
    """Outcome shares by the era in which the PEP was created (a cohort view)."""
    rows = []
    for name in ERAS:
        cohort = [p for p in peps if era(p) == name and p.outcome != "joke"]
        c = Counter(p.outcome for p in cohort)
        decided = sum(c[o] for o in DECIDED)
        rows.append(
            [
                name,
                len(cohort),
                decided,
                pct(c["accepted"], decided),
                pct(c["rejected"], decided),
                pct(c["withdrawn"], decided),
                pct(c["superseded"], decided),
                f"{c['open']} ({pct(c['open'], len(cohort))})",
            ]
        )
    return table(
        [
            "Created in era",
            "PEPs",
            "Decided",
            "Accepted",
            "Rejected",
            "Withdrawn",
            "Superseded",
            "Still open",
        ],
        rows,
    )


def _eras_timing(timed: list[Decision]) -> str:
    """Median days to decision by the era in which the decision was recorded."""
    rows = []
    for name in ERAS:
        row: list[object] = [name]
        for outcome in ("accepted", "rejected", "withdrawn"):
            days = [
                d.days_to_decision
                for d in timed
                if d.era == name and d.outcome == outcome and d.days_to_decision is not None
            ]
            n, median, _ = spread(days)
            row.append(f"{median} (n={n})")
        rows.append(row)
    return table(
        ["Decided in era", "Accepted: median days", "Rejected: median days", "Withdrawn"], rows
    )


def _eras_participation(peps: list[Pep], era: Callable[[Pep], str], sc_start: date) -> str:
    """PEPs, active authors and first-time authors per era, normalised per year."""
    first_pep: dict[str, date] = {}
    for p in sorted(peps, key=lambda p: (p.created, p.number)):
        for a in p.authors:
            first_pep.setdefault(a, p.created)
    rows = []
    for name in ERAS:
        cohort = [p for p in peps if era(p) == name]
        start = min(p.created for p in cohort)
        end = max(p.created for p in cohort)
        years = max((end - start).days / 365.25, 1 / 12)
        active = {a for p in cohort for a in p.authors}
        new = {a for a in active if era_of(first_pep[a], sc_start) == name}
        rows.append(
            [
                name,
                f"{start} to {end}",
                len(cohort),
                f"{len(cohort) / years:.1f}",
                len(active),
                len(new),
                f"{len(new) / years:.1f}",
            ]
        )
    return table(
        [
            "Era",
            "Created between",
            "PEPs",
            "PEPs per year",
            "Active authors",
            "First-time authors",
            "First-time authors per year",
        ],
        rows,
    )


def _eras_roles(peps: list[Pep], era: Callable[[Pep], str]) -> str:
    """How often the newer process roles and venues appear, by creation era."""
    rows = []
    for name in ERAS:
        cohort = [p for p in peps if era(p) == name]
        n = len(cohort)
        delegate = sum(p.has_delegate for p in cohort)
        sponsor = sum(p.has_sponsor for p in cohort)
        discourse = sum("discuss.python.org" in p.discussions_to for p in cohort)
        rows.append(
            [
                name,
                n,
                f"{delegate} ({pct(delegate, n)})",
                f"{sponsor} ({pct(sponsor, n)})",
                f"{discourse} ({pct(discourse, n)})",
            ]
        )
    return table(
        ["Created in era", "PEPs", "Has delegate", "Has sponsor", "Discussed on Discourse"], rows
    )


def _delegates(peps: list[Pep], decisions: dict[int, Decision]) -> str:
    """How concentrated delegated decisions are, by the era of the decision."""
    rows = []
    for name in ERAS:
        delegated = [
            p
            for p in peps
            if p.delegates and p.number in decisions and decisions[p.number].era == name
        ]
        per = Counter(d for p in delegated for d in p.delegates)
        top3 = sum(n for _, n in per.most_common(3))
        rows.append(
            [
                name,
                len(delegated),
                len(per),
                f"{top3} ({pct(top3, sum(per.values()))})",
            ]
        )
    return table(
        [
            "Decided in era",
            "Decided PEPs with a delegate",
            "Distinct delegates",
            "Delegations held by the top 3",
        ],
        rows,
    )


def _deciders(peps: list[Pep], decisions: dict[int, Decision]) -> str:
    """Who decided: a named delegate, or the top authority (BDFL / Steering Council) directly.

    Only accepted and rejected PEPs are counted: a withdrawal is the authors' own decision.
    A PEP with no delegate header is counted as decided by the top authority.
    """
    rows = []
    for name in ERAS:
        decided = [
            p
            for p in peps
            if p.outcome in {"accepted", "rejected"}
            and p.number in decisions
            and decisions[p.number].era == name
        ]
        delegated = sum(1 for p in decided if p.delegates)
        resolution = sum(1 for p in decided if p.resolution)
        top = len(decided) - delegated
        rows.append(
            [
                name,
                len(decided),
                f"{top} ({pct(top, len(decided))})",
                f"{delegated} ({pct(delegated, len(decided))})",
                f"{resolution} ({pct(resolution, len(decided))})",
            ]
        )
    return table(
        [
            "Decided in era",
            "Accepted or rejected",
            "No delegate (top authority)",
            "Named delegate",
            "Has Resolution link",
        ],
        rows,
    )


def _eras_concentration(peps: list[Pep], era: Callable[[Pep], str]) -> str:
    """How concentrated authorship is within each era (top 10 authors of that era)."""
    rows = []
    for name in ERAS:
        cohort = [p for p in peps if era(p) == name]
        per_author = Counter(a for p in cohort for a in p.authors)
        slots = sum(per_author.values())
        top = [a for a, _ in per_author.most_common(TOP_N)]
        top_slots = sum(per_author[a] for a in top)
        with_top = sum(1 for p in cohort if any(a in top for a in p.authors))
        multi = sum(1 for p in cohort if len(p.authors) > 1)
        rows.append(
            [
                name,
                len(cohort),
                len(per_author),
                f"{top_slots} ({pct(top_slots, slots)})",
                f"{with_top} ({pct(with_top, len(cohort))})",
                f"{multi} ({pct(multi, len(cohort))})",
            ]
        )
    return table(
        [
            "Created in era",
            "PEPs",
            "Authors",
            f"Authorships held by the era's top {TOP_N}",
            f"PEPs with an era top-{TOP_N} author",
            "PEPs with 2+ authors",
        ],
        rows,
    )


def yearly(peps: list[Pep]) -> dict[int, dict[str, int]]:
    """PEPs created per year by outcome, and first-time authors per year (for charts)."""
    result: dict[int, dict[str, int]] = defaultdict(Counter)
    seen: set[str] = set()
    for p in sorted(peps, key=lambda p: (p.created, p.number)):
        result[p.created.year][p.outcome] += 1
        new = [a for a in p.authors if a not in seen]
        result[p.created.year]["new_authors"] += len(new)
        seen.update(new)
    return dict(sorted(result.items()))
