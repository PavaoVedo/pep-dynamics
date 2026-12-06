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

## 2026-12-05 — Step 3: Status history and decision dates from git

**What I did.** Wrote `history.py`. One `git log` over the history up to the pinned commit
lists every commit that adds or removes a `Status:` line in a PEP file, and from it I rebuild
each PEP's sequence of statuses. `uv run pepstudy extract` now also writes
`output/decisions.csv` (decision status, date, commit, days from `Created` to decision, era).

**Command at the core:**

```sh
git --git-dir data/peps.git log 11c90dd248b4d144a8ded297c40d14685087730f --reverse \
    --format='@@@ %H %aI' -p -U0 --no-renames -G'^Status:' \
    -- ':(glob)**/pep-[0-9][0-9][0-9][0-9].*'
```

The pinned commit is the end point, so newer commits are never read. The glob covers both
old locations (`pep-NNNN.txt` at the repository root) and the current one (`peps/`).
Transitions are keyed by PEP number, so file moves and `.txt`→`.rst` renames do not create
fake status changes.

**Decisions.**

- *Author date, not committer date:* `%aI` is when the change was written.
- *Status aliases:* the history contains statuses that PEP 1 no longer defines, and typos:
  `Incomplete`, `Draught`, `Approved`, `Acepted`, `Complete`, `Finished`, `Withdrawal`,
  `Replaced`, `Postponed`. Each is mapped to its current equivalent (table in `history.py`).
- *Decision date:* the first move into a status of the PEP's *current* outcome (accepted →
  Accepted/Provisional/Final; rejected → Rejected; withdrawn → Withdrawn).
  - First version used the first move into *any* decision status. Spot-checking PEP 289 showed
    this was wrong: it was rejected in 2002, revived, and accepted in 2003, so it is Final
    today. Fixed.
  - `Final` usually records that a change shipped, often much later. It is used only when the
    PEP never had `Accepted` (common before about 2005).
- *Time to decision:* days from the `Created` header to the decision date.
- *Housekeeping commits:* some commits change many statuses at once. I listed every commit
  that records a decision for 3+ PEPs and read each message. Nine of them are catch-up
  housekeeping, for example e31746e7 (2007): "Some are marked final years after the work was
  completed and released; others are rejected after sitting idly for years". Their dates are
  not decision dates, so those records are excluded from timing (hand-reviewed list in
  `history.py`). I did not use a "≥ N PEPs per commit" rule, because some batch commits are
  the decision itself, for example 5bd92c74 "Accept PEP 8016 and reject other governance
  proposals".
- *Born decided:* PEPs whose first recorded status is already the outcome (added to the
  repository after being decided) have no usable decision date; excluded.
- *Not timed:* open (Draft/Deferred), living (Active), April Fool and Superseded PEPs.

**Process change points** (found in the docs and history, dates read from git by the code):

- 2018-07-12: Guido van Rossum retires as BDFL (python-committers post, linked from PEP 8000).
- 2019-02-21: PEP 1 updated for the Steering Council (83687f6e).
- 2019-03-04: sponsors introduced (c58d32c3).
- 2022-02-22: PEP 1 recommends discuss.python.org (b1e81ac1).

Eras used: *BDFL* (before 2018-07-12), *transition* (until 2019-02-21), *steering-council*.

**Spot-check by hand** against `git log` of each file: PEP 289 (Accepted 2003-10-28), PEP 572
(Accepted 2018-07-11, the day before the BDFL retired), PEP 634 (Accepted 2021-02-08),
PEP 8016 (Accepted 2018-12-17) and PEP 8010 (Rejected the same day, same commit), PEP 3000
(only Final, in housekeeping commit 3cad6227 → excluded). All match.

**Result.** 552 PEPs have a usable decision date (counts per exclusion rule in
`output/cleaning_log.md`).

**What I trust least.** "Days to decision" measures when a status line was edited, not when
the decision was announced. Edits can lag announcements, and the `Created` date is set by the
author, sometimes before the first public post.

## 2026-12-06 — Step 4: Part 2 numbers, charts and a report check

**What I did.** Wrote `metrics.py` (every Part 2 number, as named Markdown tables),
`charts.py` (three PNG charts) and `report.py`. Added `matplotlib==3.11.2` (pinned in
`pyproject.toml` and `uv.lock`). Added the `delegates` field to `dataset.py` (reads
`PEP-Delegate`, or the older `BDFL-Delegate`; emails are stripped). Wrote Part 2 of the
report.

**Decisions.**

- *No typed-in numbers.* The assignment says every number in the report must come from the
  code. Each table in `docs/report.md` sits between `<!-- BEGIN name -->` / `<!-- END name -->`
  markers. `pepstudy report` fills them from the code's output, and `pepstudy report --check`
  compares them and exits with status 1 on any difference. I tested this by changing 748 to
  749 in the report: `--check` reported the `snapshot` block as out of date and exited 1.
- *Charts are not committed* (generated files). The report links to `output/*.png`, which
  exist after `uv run pepstudy analyse`.
- *Matplotlib cache.* By default matplotlib writes a font cache to `~/.cache/matplotlib`,
  which is outside the repository. `charts.py` sets `MPLCONFIGDIR` to `output/.matplotlib`
  before importing matplotlib. Checked: the cache file appears in `output/.matplotlib/`.
- *"Most active authors"* = the top 10 by number of PEPs. Individual names are not printed
  in the report (assignment section 8); only shares are.
- *Era of a PEP:* outcome shares and roles use the era in which the PEP was *created* (a
  cohort view); timing uses the era in which the *decision* was recorded.
- *"Not accepted"* = rejected + withdrawn, as a share of decided PEPs. They are also shown
  separately, because a rejection and a withdrawal are different outcomes.

**Commands.**

```sh
uv add matplotlib && uv lock     # then pinned to ==3.11.2 in pyproject.toml
uv run pepstudy analyse
uv run pepstudy report
uv run pepstudy report --check
uv run ruff format . && uv run ruff check .
```

**What went wrong.** Ruff flagged three unneeded `noqa: E402` comments in `charts.py`; removed.
My first `--check` test showed exit status 0 because I piped the output through `tail`, which
hides the exit status; running it without the pipe gave 1, as expected.

## 2026-12-06 — Step 5: Part 1 (stakeholder map) and Part 3 (trace of PEP 701)

**Part 1.** Read PEP 1 and PEP 13 *at the pinned commit*
(`git --git-dir data/peps.git show <commit>:peps/pep-0001.rst`) and the devguide page
"Changing Python". Every citation is a permalink to the pinned commit with a line range
(`...pep-0001.rst?plain=1#L331-L351`), so it points to the exact text I used, even if PEP 1
changes later. Line numbers were taken from the file at the pinned commit.

**Part 3: choice of PEP.** I chose PEP 701 (f-strings in the grammar, Python 3.12) because it
is a Standards Track PEP, accepted and released, decided in the steering-council era, and every
stage has public evidence.

**How I checked each link.**

- Python/peps commits: read from my bare clone (`git log`, `git show`); full hashes used.
- CPython commits: made a history-only clone (no file contents), outside this repository
  (in a scratch folder, not part of the project):
  `git clone --filter=tree:0 --no-checkout --single-branch --branch main https://github.com/python/cpython.git`.
  Then `git log --grep=gh-102856` found the implementation commits, and
  `git fetch --filter=tree:0 origin tag v3.12.0a7 v3.12.0b1 v3.12.0` plus
  `git merge-base --is-ancestor 1ef61cf7 <tag>` showed that the change is in 3.12.0b1 and
  3.12.0 but not in 3.12.0a7. So users first got it in beta 1 (2023-05-22, the feature freeze
  date in PEP 693).
- Discourse, mailing lists, the PSF blog, docs.python.org and python.org: opened each page and
  checked that it shows what the report says (date, author role, content).

**Findings worth noting.**

- The SC's own February 2023 notes say PEP 701 was accepted at the 2023-02-27 meeting, but
  the public post (and the PEP's `Resolution` date and status change) came on 2023-03-14.
- The decision post says one co-author, an SC member, did not vote (PEP 13: members with a
  conflict of interest must abstain).
- PEP 701 stayed "Accepted" until 2026-06-15, although it shipped in October 2023. It was set
  to Final by housekeeping commit f866e774, which is already on the Part 2 exclusion list.
  This confirms the decision to date decisions by the first *Accepted*, not by *Final*.

**Privacy (assignment section 8).** Parts 1 and 3 describe roles (author, SC member,
implementer, release manager) and link to public records; no personal information is added.

**New check.** `pepstudy report --check` now also fails if any URL in `docs/report.md` is
missing from `docs/links.md` (`report.missing_links()`). The first run listed 60 missing
links, which I then added with their access date and purpose.

**What went wrong.** The GitHub API (`gh api`) was not available in my environment, so I could
not query pull requests directly. I verified the CPython commits from git history instead, and
link to commits (permalinks) rather than pull-request pages.

## 2026-12-06 — Step 6: Part 4 (interpretation) and README findings

**What I did.** Wrote Part 4. Before writing, I listed the claims I wanted to make and
checked which ones Parts 1 to 3 could not yet support. Two needed new numbers, so I added
two generated tables to `metrics.py` instead of writing numbers by hand:

- `deciders`: per decision era, how many accept/reject decisions name a delegate, and how many
  have a `Resolution` link. Withdrawals are left out because the authors decide those.
- `eras_concentration`: per creation era, the share of authorships held by that era's top 10
  authors, and the share of PEPs with 2+ authors.

Both are in Part 2 ("Change over time") and are referenced from Part 4.

**README findings.** The README summary contains key numbers. So that they also come from the
code, the summary is a generated block (`summary` in `metrics.py`). `pepstudy report` now
fills marked blocks in both `docs/report.md` and `README.md`, and `report --check` verifies
both.

**Why the process changed: sources.** The BDFL's retirement email (python-committers,
2018-07-12) names the fight over PEP 572 as the reason. One reply in the same thread
predicted a committee would slow Python's evolution down; Part 4 compares this prediction
with the timing data. Both links are in `docs/links.md`.

**Decisions.**

- Every Part 4 claim refers to a named Part 2 table or a Part 1/Part 3 row, as the assignment
  requires. Course vocabulary (quality gates, cadence, definition of done) is used only to
  describe what was observed, not to map the project onto a framework.
- The "who decided" numbers read the delegate headers. Delegation before about 2012 was not
  recorded in headers, so the BDFL-era "decided by the top authority" share is an upper
  bound. This is added to the "What these numbers do and do not measure" list.

**Checks.**

```sh
uv run pepstudy report
uv run pepstudy report --check   # 13 report blocks + 1 README block match; links OK
uv run ruff format --check . && uv run ruff check .
```

The first `report` run listed 4 links missing from `docs/links.md` (three new PEP 13 line
ranges and the python-committers reply); added them.

## 2026-12-06 — Step 7: Clean-environment test and Definition of Done

**Exact Python version.** The README said "Python 3.13.x", but the assignment needs exact
versions. Ubuntu 24.04 ships Python 3.12, so `uv sync` downloads uv 0.11.32's newest 3.13
release, which is 3.13.14 (`uv python list 3.13 --only-downloads`). I pinned
`.python-version` to `3.13.14` and rewrote the README toolchain table with exact versions
(uv 0.11.32, Python 3.13.14, git 2.43.0, Ubuntu 24.04).

**Clean test.** Pulling a Docker image was not possible in my environment, so I did the
closest equivalent:

- a new Linux user without root rights and with an empty home directory, and an environment
  reduced to `HOME` and `PATH=~/.local/bin:/usr/bin:/bin` (plus network proxy settings);
- `git clone https://github.com/PavaoVedo/pep-dynamics.git`, then the README commands word
  for word: `uv sync`, `uv run pepstudy fetch`, `uv run pepstudy analyse`,
  `uv run pepstudy report --check`, `uv run ruff format --check .`, `uv run ruff check .`.

**Results.**

- uv downloaded CPython 3.13.14 by itself, and the project installed and ran.
- `report --check`: all 13 report blocks and the README block match the code; every report
  link is in `docs/links.md`.
- Ruff format and lint pass.
- `git status` showed no generated files (`data/`, `output/`, `.venv/` are ignored).
- Writes outside the repository: I created a marker file before the run and listed every
  file newer than it with `find / -xdev -newer <marker>`. The only paths outside the
  repository were `~/.cache/uv` and `~/.local/share/uv` (uv's cache and its Python), which
  the assignment allows. Nothing in `~/.cache/matplotlib`, no `~/.gitconfig`.

**Definition of Done, checked item by item.**

- [x] README.md, LICENSE, .gitignore, .gitattributes, .editorconfig, docs/report.md,
  docs/worklog.md, docs/links.md present.
- [x] README: project, findings with key numbers, pinned commit, toolchain with exact
  versions, how to run, code-quality checks, what is where.
- [x] One pinned commit, recorded in README and report and hard-coded in `config.py`. Files
  are read with `git show <commit>:<path>` from a bare clone; history stops at the commit.
  Every link to a python/peps file uses the pinned commit (checked with grep: no `blob/main`).
- [x] Dependencies pinned in `uv.lock` (and `==` versions in `pyproject.toml`).
- [x] Clean run regenerates every number (see above).
- [x] Nothing written outside the repository except uv's own cache; no root rights needed.
- [x] No generated files committed (`git ls-files` checked).
- [x] Ruff configured in `pyproject.toml` with a non-default rule set, pinned, passing.
- [x] Report has Parts 1 to 4; numbers come from generated blocks verified by `--check`.
- [x] Every report link is in `docs/links.md` with access date (verified by `--check`).
- [x] Worklog kept step by step; commit history shows the project being built over time.
