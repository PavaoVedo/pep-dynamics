# Who Decides? The dynamics of the Python PEP process

An observational analysis of how changes to the Python language are proposed and decided,
based on the Python Enhancement Proposals repository
([python/peps](https://github.com/python/peps)) at one fixed commit.

## Findings

Based on all 748 PEPs and their git history up to the pinned commit
(full analysis: [docs/report.md](docs/report.md)):

<!-- BEGIN summary -->
- Of 619 decided PEPs, 62.7% were accepted, 21.2% rejected by the decision-makers and 12.1% withdrawn by their own authors.
- 370 people have written a PEP; 54.3% of them wrote only one.
- After the BDFL era ended (2018) and the Steering Council took over (2019), the median time to accept a PEP rose from 106 to 179 days, while rejections got faster (374 to 238 days).
- Delegated accept/reject decisions rose from 13.3% to 28.2%, but power stays with a small, self-renewing group: the council still decides most PEPs itself.
<!-- END summary -->

In short: the move from a single decision-maker to an elected council made the process wider
at the entrance (more and newer authors) and more traceable at the exit (decisions linked from
the PEP), while the power to decide stayed with a small group and the decision step became the
main bottleneck.

## Pinned snapshot

Every result comes from this commit of `python/peps` and nothing newer:

```
11c90dd248b4d144a8ded297c40d14685087730f
```

It is hard-coded in [`src/pepstudy/config.py`](src/pepstudy/config.py).

## Toolchain

Tested on Ubuntu 24.04 LTS (x86_64, also under WSL 2) with exactly these programs:

| Tool | Version | Notes |
|------|---------|-------|
| uv | 0.11.32 | Installs Python and all libraries; install with `curl -LsSf https://astral.sh/uv/0.11.32/install.sh \| sh` |
| Python | 3.13.14 | Pinned in `.python-version`; `uv sync` downloads it automatically if it is missing |
| git | 2.43.0 | Called by the code to clone and read python/peps |

Nothing else is needed: no root rights, no system packages beyond these. Library dependencies
(matplotlib 3.11.2 and its dependencies, Ruff 0.17.6) are pinned in `uv.lock`.

## How to run

From the repository root, in this order:

```sh
uv sync                        # 1. create .venv with the pinned dependencies (uv.lock)
uv run pepstudy fetch          # 2. bare-clone python/peps into data/ and verify the pinned commit
uv run pepstudy analyse        # 3. compute everything into output/ (CSVs, results.md, charts)
uv run pepstudy report --check # 4. verify every generated number in docs/report.md and README.md
```

Or steps 2 to 4 in one go: `uv run pepstudy all`.

What each command does:

| Command | Effect |
|---|---|
| `fetch` | `git clone --bare` of python/peps into `data/peps.git` (only if missing); checks the pinned commit exists |
| `check` | Prints the pinned commit and the number of PEP documents (748) |
| `extract` | Parses headers and history into `output/peps.csv`, `output/decisions.csv`, `output/cleaning_log.md` |
| `analyse` | `extract`, then writes `output/results.md` and three charts (`output/*.png`) |
| `report` | `analyse`, then copies the generated tables into `docs/report.md` and the findings into `README.md`; with `--check` it only compares (and checks every report link is in `docs/links.md`), exiting with status 1 on any difference |
| `all` | `fetch`, then `report --check` |

Everything the project creates is written inside the repository (`data/`, `output/`,
`.venv/`, all git-ignored); deleting the repository directory removes it all. The only files
outside it are uv's own cache (`~/.cache/uv`) and the Python that uv downloads
(`~/.local/share/uv`). No root rights are needed.

## Code-quality checks

```sh
uv run ruff format --check .
uv run ruff check .
```

## What is where

| Path | Contents |
|------|----------|
| `src/pepstudy/` | Analysis code |
| `docs/report.md` | The analysis, Parts 1 to 4 |
| `docs/worklog.md` | Step-by-step log of the work |
| `docs/links.md` | Every external source used, with access dates |
| `data/` | Bare clone of python/peps (generated, git-ignored) |
| `output/` | Generated tables and charts (generated, git-ignored) |

## License

[MIT](LICENSE)
