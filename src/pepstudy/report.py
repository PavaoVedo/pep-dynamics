"""Keep the result tables in docs/report.md identical to what the code produces.

The report marks every generated table like this:

    <!-- BEGIN outcomes -->
    ...table...
    <!-- END outcomes -->

`sync` replaces each marked block with the freshly computed one; `check` only compares.
"""

import re

from pepstudy.config import OUTPUT_DIR, REPO_ROOT

REPORT = REPO_ROOT / "docs" / "report.md"
README = REPO_ROOT / "README.md"
SYNCED = (REPORT, README)  # files whose marked blocks are generated
LINKS = REPO_ROOT / "docs" / "links.md"
URL = re.compile(r"https?://[^\s)>|`\]]+")
BLOCK = re.compile(
    r"(<!-- BEGIN (?P<name>[a-z_]+) -->\n)(?P<body>.*?)(<!-- END (?P=name) -->)", re.S
)


def write_results(blocks: dict[str, str]) -> None:
    """Write all blocks to output/results.md, for reading without the report."""
    parts = [f"## {name}\n\n{body}" for name, body in blocks.items()]
    (OUTPUT_DIR / "results.md").write_text("\n".join(parts), encoding="utf-8")


def sync(blocks: dict[str, str], *, check: bool) -> bool:
    """Update (or with check=True, only verify) the generated blocks in the report and README.

    Returns True if every block already matched. Unknown block names are an error, so a typo in
    a marker cannot silently leave numbers unchecked.
    """
    all_ok = True
    for path in SYNCED:
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(REPO_ROOT)
        found = [m["name"] for m in BLOCK.finditer(text)]
        unknown = [n for n in found if n not in blocks]
        if unknown:
            raise SystemExit(f"Unknown block(s) in {rel}: {', '.join(unknown)}")
        stale = [m["name"] for m in BLOCK.finditer(text) if m["body"] != blocks[m["name"]]]
        all_ok = all_ok and not stale
        if check:
            for name in stale:
                print(f"OUT OF DATE: block '{name}' in {rel} differs from the code's output")
            if not stale:
                print(f"OK: all {len(found)} generated blocks in {rel} match the code.")
            continue
        new = BLOCK.sub(lambda m: m[1] + blocks[m["name"]] + m[4], text)
        path.write_text(new, encoding="utf-8")
        print(f"Updated {len(stale)} of {len(found)} generated blocks in {rel}.")
    return all_ok


def missing_links() -> list[str]:
    """Return every URL in docs/report.md that is not listed in docs/links.md."""
    listed = set(URL.findall(LINKS.read_text(encoding="utf-8")))
    used = URL.findall(REPORT.read_text(encoding="utf-8"))
    return sorted({u for u in used if u not in listed})


def check_links() -> bool:
    """Print and return whether every link in the report appears in docs/links.md."""
    missing = missing_links()
    for url in missing:
        print(f"MISSING from docs/links.md: {url}")
    if not missing:
        print("OK: every link in docs/report.md is listed in docs/links.md.")
    return not missing
