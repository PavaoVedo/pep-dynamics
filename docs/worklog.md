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

**Checks.** `pepstudy check` reports 767 PEP source files (`.rst`/`.txt` under `peps/`) at the
pinned commit.
Ruff format and lint pass with no warnings.
