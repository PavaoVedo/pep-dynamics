"""Obtain the studied repository and read from it, always at the pinned commit."""

import subprocess

from pepstudy.config import PEPS_GIT_DIR, PEPS_REMOTE, PINNED_COMMIT


def git(*args: str) -> str:
    """Run a git command against the bare clone and return its standard output."""
    result = subprocess.run(
        ["git", "--git-dir", str(PEPS_GIT_DIR), *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",  # a few old commits contain non-UTF-8 bytes
    )
    return result.stdout


def fetch() -> None:
    """Create the bare clone inside data/ (if missing) and make sure it has the pinned commit."""
    if not PEPS_GIT_DIR.exists():
        PEPS_GIT_DIR.parent.mkdir(parents=True, exist_ok=True)
        print(f"Cloning {PEPS_REMOTE} into {PEPS_GIT_DIR} ...")
        subprocess.run(
            ["git", "clone", "--bare", "--quiet", PEPS_REMOTE, str(PEPS_GIT_DIR)],
            check=True,
        )
    if not has_pinned_commit():
        # The clone exists but predates the pinned commit: fetch newer history.
        git("fetch", "--quiet", "origin", "+refs/heads/*:refs/heads/*")
    if not has_pinned_commit():
        raise SystemExit(f"Pinned commit {PINNED_COMMIT} not found in {PEPS_REMOTE}.")
    print(f"OK: pinned commit {PINNED_COMMIT} is available.")


def has_pinned_commit() -> bool:
    """Return True if the pinned commit exists in the local bare clone."""
    result = subprocess.run(
        ["git", "--git-dir", str(PEPS_GIT_DIR), "cat-file", "-e", f"{PINNED_COMMIT}^{{commit}}"],
        check=False,
        capture_output=True,
    )
    return result.returncode == 0


def list_files(prefix: str) -> list[str]:
    """List file paths under `prefix` as they were at the pinned commit."""
    out = git("ls-tree", "-r", "--name-only", PINNED_COMMIT, "--", prefix)
    return out.splitlines()


def read_file(path: str) -> str:
    """Return the content of `path` as it was at the pinned commit."""
    return git("show", f"{PINNED_COMMIT}:{path}")
