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


# --- Process change points -------------------------------------------------------------------
# Guido van Rossum announced his retirement as BDFL on python-committers on 2018-07-12.
# This is outside the PEP repository, so the date is fixed here (source linked in PEP 8000).
BDFL_RETIREMENT = "2018-07-12"
BDFL_RETIREMENT_URL = "https://mail.python.org/pipermail/python-committers/2018-July/005664.html"

# Commits of python/peps that changed the documented process. Their dates are read from git,
# so they are not typed in by hand. Found with `git log <commit> -S<text> -- peps/pep-0001.rst`.
CHANGE_COMMITS = {
    # "PEP 1: Update for governance changes related to the steering council (#896)"
    "steering_council": "83687f6ee354a6feac2f1ddc7a0f27fd8bbe65ef",
    # "Introduce the concept of sponsors (#903)"
    "sponsors": "c58d32c33bd06eb386d3f33963a1434510528f68",
    # "PEP 1: Update to reflect best practice in PEP annoucement and discussion (#2346)"
    "discourse": "b1e81ac1dc83b8d2d1943542010e15f9d57c3b80",
}
