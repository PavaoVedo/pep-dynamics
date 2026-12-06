"""Build one clean record per PEP from the files at the pinned commit."""

import csv
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from datetime import date

from pepstudy import gitrepo
from pepstudy.cleaning import CleaningLog
from pepstudy.config import OUTPUT_DIR
from pepstudy.headers import parse_headers, parse_pep_date, split_authors

# PEP documents are exactly peps/pep-NNNN.rst (or the older .txt). Everything else under peps/
# (images, example scripts, the PEP 12 template, Sphinx files) is not a proposal.
PEP_FILE = re.compile(r"^peps/pep-(?P<number>\d{4})\.(?:rst|txt)$")

# How each documented status is grouped for the outcome analysis (statuses defined in PEP 1).
OUTCOME = {
    "Accepted": "accepted",
    "Final": "accepted",
    "Provisional": "accepted",
    "Rejected": "rejected",
    "Withdrawn": "withdrawn",
    "Superseded": "superseded",
    "Deferred": "open",
    "Draft": "open",
    "Active": "living",
    "April Fool!": "joke",
}

# Author entries that name a group rather than a person; excluded from participation counts.
NON_PERSON_AUTHORS = {"The Python core team and community"}


@dataclass
class Pep:
    """One proposal as recorded in its header at the pinned commit."""

    number: int
    path: str
    title: str
    status: str
    outcome: str
    type: str
    topic: str
    created: date
    python_version: str
    authors: list[str] = field(default_factory=list)
    has_delegate: bool = False
    delegates: list[str] = field(default_factory=list)
    has_sponsor: bool = False
    discussions_to: str = ""
    resolution: str = ""


def fold(name: str) -> str:
    """Compare names without accents, case or extra spaces ("Marc-André" == "Marc-Andre")."""
    decomposed = unicodedata.normalize("NFKD", name)
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(ascii_only.casefold().split())


def canonical_authors(
    raw: dict[int, list[tuple[str, str | None]]], log: CleaningLog
) -> dict[int, list[str]]:
    """Merge spellings of the same person, so each person is counted once.

    Two rules: names that differ only in accents/case are the same person; and names that are
    listed with the same email address are the same person. The canonical spelling is the one
    used most often (ties broken alphabetically, for reproducibility).
    """
    spelling_count: Counter[str] = Counter(name for pairs in raw.values() for name, _ in pairs)

    # Union-find over folded names: link every name to the names that share its email.
    parent: dict[str, str] = {}

    def find(key: str) -> str:
        parent.setdefault(key, key)
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    by_email: dict[str, set[str]] = defaultdict(set)
    for pairs in raw.values():
        for name, email in pairs:
            find(fold(name))
            if email:
                by_email[email].add(fold(name))
    for names in by_email.values():
        first, *rest = sorted(names)
        for other in rest:
            parent[find(other)] = find(first)

    # Choose the display spelling for each group of folded names.
    group_spellings: dict[str, list[str]] = defaultdict(list)
    for spelling in spelling_count:
        group_spellings[find(fold(spelling))].append(spelling)
    display = {
        group: min(spellings, key=lambda s: (-spelling_count[s], s))
        for group, spellings in group_spellings.items()
    }

    result: dict[int, list[str]] = {}
    for number, pairs in raw.items():
        names: list[str] = []
        for name, _ in pairs:
            canonical = display[find(fold(name))]
            if canonical != name:
                log.hit("author-merge", f"PEP {number}: {name} -> {canonical}")
            if canonical not in names:
                names.append(canonical)
        result[number] = names
    return result


def build(log: CleaningLog) -> list[Pep]:
    """Read every PEP at the pinned commit and return clean records, logging each decision."""
    log.rule("non-pep-file", "File under `peps/` is not a PEP document (image, script, template)")
    log.rule("number-mismatch", "`PEP:` header differs from file name; file name is used")
    log.rule("unknown-status", "Status not defined in PEP 1; record excluded")
    log.rule("author-merge", "Author spelling merged into canonical name (accents or same email)")
    log.rule("non-person-author", "Author entry is a group, not a person; ignored for authorship")
    log.rule("joke-pep", "April Fool PEP; kept in status counts, excluded from outcome analysis")

    raw_authors: dict[int, list[tuple[str, str | None]]] = {}
    peps: list[Pep] = []
    for path in gitrepo.list_files("peps"):
        match = PEP_FILE.match(path)
        if match is None:
            log.hit("non-pep-file", path)
            continue
        number = int(match["number"])
        headers = parse_headers(gitrepo.read_file(path))

        if int(headers["PEP"]) != number:
            log.hit("number-mismatch", path)

        status = headers["Status"]
        if status not in OUTCOME:
            log.hit("unknown-status", f"PEP {number}: {status}")
            continue
        if OUTCOME[status] == "joke":
            log.hit("joke-pep", f"PEP {number}")

        authors = []
        for name, email in split_authors(headers["Author"]):
            if name in NON_PERSON_AUTHORS:
                log.hit("non-person-author", f"PEP {number}: {name}")
                continue
            authors.append((name, email))
        raw_authors[number] = authors

        peps.append(
            Pep(
                number=number,
                path=path,
                title=headers["Title"],
                status=status,
                outcome=OUTCOME[status],
                type=headers["Type"],
                topic=headers.get("Topic", ""),
                created=parse_pep_date(headers["Created"]),
                python_version=headers.get("Python-Version", ""),
                has_delegate="BDFL-Delegate" in headers or "PEP-Delegate" in headers,
                # Header renamed from BDFL-Delegate to PEP-Delegate in 2020; read either.
                delegates=[
                    name
                    for name, _ in split_authors(
                        headers.get("PEP-Delegate", headers.get("BDFL-Delegate", ""))
                    )
                ],
                has_sponsor="Sponsor" in headers,
                discussions_to=headers.get("Discussions-To", ""),
                resolution=headers.get("Resolution", ""),
            )
        )

    authors_by_pep = canonical_authors(raw_authors, log)
    for pep in peps:
        pep.authors = authors_by_pep[pep.number]
    return sorted(peps, key=lambda p: p.number)


def write_csv(peps: list[Pep]) -> None:
    """Write output/peps.csv with one row per PEP (authors joined with "; ")."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = [
        asdict(p) | {"authors": "; ".join(p.authors), "delegates": "; ".join(p.delegates)}
        for p in peps
    ]
    with (OUTPUT_DIR / "peps.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
