"""Parse the RFC 822-style header block at the top of a PEP source file."""

import re
from datetime import date

# A header line is "Name: value"; a line starting with whitespace continues the previous one.
HEADER_LINE = re.compile(r"^(?P<key>[A-Za-z][A-Za-z-]*):\s*(?P<value>.*)$")

# Split the Author header on commas that are not inside an <email address>.
AUTHOR_SPLIT = re.compile(r",\s*(?![^<]*>)")
EMAIL = re.compile(r"<(?P<email>[^>]*)>")


def parse_headers(text: str) -> dict[str, str]:
    """Return the header fields of a PEP; the header block ends at the first blank line."""
    headers: dict[str, str] = {}
    key: str | None = None
    for line in text.splitlines():
        if not line.strip():
            break
        if line[0] in " \t" and key is not None:
            headers[key] += " " + line.strip()
            continue
        match = HEADER_LINE.match(line)
        if match is None:
            raise ValueError(f"Not a header line: {line!r}")
        key = match["key"]
        headers[key] = match["value"].strip()
    return headers


# English month abbreviations, so parsing does not depend on the machine's locale.
MONTH_NAMES = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MONTHS = {name: number for number, name in enumerate(MONTH_NAMES, start=1)}


def parse_pep_date(value: str) -> date:
    """Parse the PEP date format, for example `28-Feb-2018`."""
    day, month, year = value.strip().split("-")
    return date(int(year), MONTHS[month], int(day))


def split_authors(value: str) -> list[tuple[str, str | None]]:
    """Split an Author header into (name, email or None) pairs."""
    authors = []
    for part in AUTHOR_SPLIT.split(value):
        email_match = EMAIL.search(part)
        email = email_match["email"].strip().lower() if email_match else None
        name = EMAIL.sub("", part).strip()
        if name:
            authors.append((name, email))
    return authors
