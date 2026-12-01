"""Read tags and commit messages from git."""

from __future__ import annotations

import re
import subprocess
from collections.abc import Callable

Runner = Callable[[list[str]], str]
VERSION_PART = r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?"


def _run(args: list[str]) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout  # noqa: S607


def latest_tag(run: Runner = _run, prefix: str = "v") -> str | None:
    """Newest SemVer tag with `prefix` reachable from HEAD, or None.

    The default prefix "v" also accepts bare versions (1.2.3).
    """
    pattern = re.compile(rf"^{re.escape(prefix)}{VERSION_PART}$")
    bare = re.compile(rf"^{VERSION_PART}$")
    out = run(["tag", "--merged", "HEAD", "--sort=-v:refname"])
    for line in out.splitlines():
        tag = line.strip()
        if pattern.match(tag) or (prefix == "v" and bare.match(tag)):
            return tag
    return None


def commits_since(tag: str | None, run: Runner = _run) -> list[tuple[str, str]]:
    """(hash, message) pairs since `tag` (or all history)."""
    rng = [f"{tag}..HEAD"] if tag else ["HEAD"]
    out = run(["log", "--format=%H%x1f%B%x1e", *rng])
    pairs = []
    for rec in out.split("\x1e"):
        rec = rec.strip("\n")
        if not rec.strip():
            continue
        h, _, msg = rec.partition("\x1f")
        pairs.append((h.strip(), msg))
    return pairs
