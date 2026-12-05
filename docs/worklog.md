# Worklog

## 2026-12-04 — Step 1: Project setup and pinned snapshot

**What I did.** Created the repository skeleton: `pyproject.toml` (uv project, Ruff as formatter
and linter), `.gitignore`, `.gitattributes`, `.editorconfig`, `LICENSE` (MIT), `README.md` and
the three files in `docs/`.

**Decisions.**

- *Language and tools:* Python 3.13 with uv and Ruff. The assignment names this stack, and it
  needs no extra programs except `git`.
- *Pinned commit:* `11c90dd248b4d144a8ded297c40d14685087730f`, the tip of `main` on the day I
  started (committed 2026-12-01). It is hard-coded in `src/pepstudy/config.py`.
- *Bare clone:* `uv run pepstudy fetch` makes a bare clone (`git clone --bare`) in `data/peps.git`.
  A bare clone has no working tree, so the code cannot accidentally read "whatever is checked
  out". Every file is read with `git show <commit>:<path>`, and every history command will be
  given the pinned commit as its end point.
- *Paths:* resolved from `config.py`'s own location, so the code works from any directory and
  writes only inside the repository (`data/`, `output/`, both git-ignored).

**Commands.**

```sh
uv sync
uv run pepstudy fetch
uv run pepstudy check
uv run ruff format --check .
uv run ruff check .
```

**Checks.** `pepstudy check` counted 767 `.rst`/`.txt` files under `peps/` at the pinned commit.
(Corrected in Step 2: only 748 of them are PEP documents.)
Ruff format and lint pass with no warnings.

## 2026-12-05 — Step 2: Extract and clean the PEP headers

**What I did.** Wrote `headers.py` (parses the `Name: value` header block of each PEP),
`dataset.py` (builds one record per PEP) and `cleaning.py` (counts how many records each
cleaning rule touches). New command `uv run pepstudy extract` writes `output/peps.csv` and
`output/cleaning_log.md`.

**Survey first.** Before writing cleaning rules I listed every header field and value at the
pinned commit. The headers are more consistent than expected (the PEP repository has its own
header linter, `check-peps.py`): all 748 PEPs have `PEP`, `Title`, `Author`, `Status`, `Type`
and `Created`; every `Created` date uses the `DD-Mon-YYYY` format; every `PEP:` number matches
its file name. The messy part is author names.

**Cleaning decisions** (counts are produced by the code in `output/cleaning_log.md`):

- *Which files are PEPs:* only `peps/pep-NNNN.rst` / `.txt`. 77 other files under `peps/`
  (images, example scripts, the PEP 12 template `peps/pep-0012/pep-NNNN.rst`, Sphinx files) are
  excluded. My Step 1 check counted all `.rst`/`.txt` files (767), which wrongly included the
  template and Sphinx pages; `check` now uses the same rule as `extract` and reports 748.
- *Author spellings:* the same person sometimes appears under two spellings. Rule: names that
  differ only in accents or case are merged, and names listed with the same email address are
  merged. The most frequent spelling is kept. 3 author entries were merged (two people).
  Emails are used only for matching and are not written to any output.
- *Group authors:* PEP 13 lists "The Python core team and community" as author. It is not a
  person, so it is left out of authorship counts (1 entry).
- *April Fool PEP:* PEP 401 has status `April Fool!`. It stays in the status counts but will be
  excluded from outcome and timing analysis.
- *Outcome groups:* `Accepted`, `Final`, `Provisional` → accepted; `Rejected` → rejected;
  `Withdrawn` → withdrawn (kept separate from rejected, as the assignment asks); `Superseded`
  → superseded; `Draft`, `Deferred` → open (no decision yet); `Active` → living document
  (Process/Informational PEPs that are never "decided").
- *Locale:* dates are parsed with a fixed English month table instead of `strptime("%b")`, so
  the result does not depend on the reviewer's locale.

**Spot-check by hand** (`git --git-dir data/peps.git show <commit>:peps/pep-0572.rst | head`
compared with the CSV row): PEP 1 (Active, Process, 2000-06-13, 4 authors), PEP 13 (Active,
author is the group), PEP 572 (Final, created 2018-02-28, 3 authors), PEP 634 (Final, has a
delegate), PEP 8016 (Accepted, Informational). All match.

**Commands.**

```sh
uv run pepstudy extract
uv run pepstudy check
uv run ruff format . && uv run ruff check .
```

**What went wrong.** Ruff flagged an unused `noqa` and a `str.split()` month list; fixed. I first
used `datetime.strptime(..., "%b")`, then replaced it because `%b` depends on the locale.
