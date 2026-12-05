"""Fixed configuration: the pinned snapshot and all paths, relative to the repository root."""

from pathlib import Path

# The one commit of https://github.com/python/peps that every result comes from.
# Chosen on 2026-12-04; it was the tip of `main` (committed 2026-12-01).
PINNED_COMMIT = "11c90dd248b4d144a8ded297c40d14685087730f"

PEPS_REMOTE = "https://github.com/python/peps.git"

# Resolve the repository root from this file's location (src/pepstudy/config.py),
# so the code works no matter which directory it is started from.
REPO_ROOT = Path(__file__).resolve().parents[2]

# Everything generated or downloaded lives under these two folders (both git-ignored).
DATA_DIR = REPO_ROOT / "data"
OUTPUT_DIR = REPO_ROOT / "output"

# A bare clone has no working tree, so nothing can accidentally read "checked-out" files:
# every file is read from the pinned commit with `git show <commit>:<path>`.
PEPS_GIT_DIR = DATA_DIR / "peps.git"


def permalink(path: str) -> str:
    """Return a GitHub permalink to a file of the studied repository at the pinned commit."""
    return f"https://github.com/python/peps/blob/{PINNED_COMMIT}/{path}"
