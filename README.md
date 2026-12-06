# Who Decides? The dynamics of the Python PEP process

An observational analysis of how changes to the Python language are proposed and decided,
based on the Python Enhancement Proposals repository
([python/peps](https://github.com/python/peps)) at one fixed commit.

> Work in progress. Findings will be summarised here once the analysis is complete.

## Pinned snapshot

Every result comes from this commit of `python/peps` and nothing newer:

```
11c90dd248b4d144a8ded297c40d14685087730f
```

It is hard-coded in [`src/pepstudy/config.py`](src/pepstudy/config.py).

## Toolchain

Tested on Ubuntu 24.04 LTS with:

| Tool | Version |
|------|---------|
| Python | 3.13.x (installed by uv from `.python-version`) |
| uv | 0.11.32 |
| git | 2.43.0 |

Library dependencies are pinned in `uv.lock`.

## How to run

From the repository root:

```sh
uv sync                  # create .venv with the pinned dependencies
uv run pepstudy fetch    # bare-clone python/peps into data/ and verify the pinned commit
uv run pepstudy check    # sanity check: count PEP documents at the pinned commit (748)
uv run pepstudy extract  # headers + git history -> output/peps.csv, decisions.csv, cleaning_log.md
```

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
