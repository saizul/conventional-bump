"""Conventional Commits parsing and SemVer bump logic."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

HEADER_RE = re.compile(
    r"^(?P<type>[A-Za-z]+)(?:\((?P<scope>[^()\r\n]*)\))?(?P<bang>!)?: (?P<subject>.+)$"
)
BREAKING_RE = re.compile(r"^BREAKING[ -]CHANGE: (?P<text>.+)", re.M)
VERSION_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?$")
LEVELS = {"none": 0, "patch": 1, "minor": 2, "major": 3}


@dataclass(frozen=True)
class Commit:
    type: str
    scope: str | None
    subject: str
    breaking: bool
    breaking_notes: tuple[str, ...] = field(default_factory=tuple)
    hash: str | None = None
    conventional: bool = True


def parse_commit(message: str, hash: str | None = None) -> Commit:
    """Parse one commit message. Non-conventional messages get type 'other'."""
    text = message.strip("\n")
    header, _, rest = text.partition("\n")
    m = HEADER_RE.match(header.strip())
    notes = tuple(b["text"].strip() for b in BREAKING_RE.finditer(rest))
    if not m:
        return Commit("other", None, header.strip(), bool(notes), notes, hash, conventional=False)
    breaking = bool(m["bang"]) or bool(notes)
    if m["bang"] and not notes:
        notes = (m["subject"].strip(),)
    return Commit(
        m["type"].lower(), m["scope"] or None, m["subject"].strip(), breaking, notes, hash
    )


def decide_bump(
    commits: Iterable[Commit],
    *,
    current: str = "0.0.0",
    patch_types: Iterable[str] = ("fix", "perf"),
    major_on_zero: bool = False,
    zero_minor_as_patch: bool = False,
) -> str:
    """Return 'major', 'minor', 'patch' or 'none'."""
    patches = {t.lower() for t in patch_types}
    level = 0
    for c in commits:
        if c.breaking:
            level = max(level, 3)
        elif c.type == "feat":
            level = max(level, 2)
        elif c.type in patches:
            level = max(level, 1)
    major = int(_split(current)[0])
    if major == 0:
        if level == 3 and not major_on_zero:
            level = 2
        elif level == 2 and zero_minor_as_patch:
            level = 1
    return next(k for k, v in LEVELS.items() if v == level)


def _split(version: str) -> tuple[int, int, int, str | None]:
    m = VERSION_RE.match(version.strip())
    if not m:
        raise ValueError(f"not a SemVer version: {version!r}")
    return int(m[1]), int(m[2]), int(m[3]), m[4]


def bump_version(current: str, bump: str, *, pre: str | None = None) -> str:
    """Apply a bump; with `pre`, produce or advance a pre-release such as 1.4.0-rc.2."""
    major, minor, patch, cur_pre = _split(current)
    if bump not in LEVELS:
        raise ValueError(f"unknown bump {bump!r}")
    if bump == "none" and not pre:
        return f"{major}.{minor}.{patch}" + (f"-{cur_pre}" if cur_pre else "")
    if cur_pre and pre:
        m = re.fullmatch(rf"{re.escape(pre)}\.(\d+)", cur_pre)
        if m:
            return f"{major}.{minor}.{patch}-{pre}.{int(m[1]) + 1}"
    if cur_pre and not pre:
        # 1.4.0-rc.3 + any bump -> 1.4.0 (finish the pre-release)
        return f"{major}.{minor}.{patch}"
    if bump == "major":
        major, minor, patch = major + 1, 0, 0
    elif bump == "minor":
        minor, patch = minor + 1, 0
    elif bump == "patch":
        patch += 1
    base = f"{major}.{minor}.{patch}"
    return f"{base}-{pre}.1" if pre else base


GROUPS: list[tuple[str, Callable[[Commit], bool]]] = [
    ("Breaking changes", lambda c: c.breaking),
    ("Features", lambda c: c.type == "feat"),
    ("Fixes", lambda c: c.type == "fix"),
    ("Performance", lambda c: c.type == "perf"),
]
HIDDEN = {"chore", "ci", "build", "style", "test", "docs", "refactor", "revert", "other"}


def release_notes(
    commits: Iterable[Commit],
    *,
    version: str | None = None,
    include_other: bool = False,
    repo_url: str | None = None,
) -> str:
    """Markdown release notes grouped by commit type."""
    items = list(commits)
    out: list[str] = [f"## {version}", ""] if version else []
    used: set[int] = set()
    for title, pred in GROUPS:
        lines = []
        for i, c in enumerate(items):
            if i in used or not pred(c):
                continue
            used.add(i)
            if title == "Breaking changes":
                text = "; ".join(c.breaking_notes) or c.subject
            else:
                text = c.subject
            scope = f"**{c.scope}:** " if c.scope else ""
            if c.hash and repo_url:
                ref = f" ([{c.hash[:7]}]({repo_url.rstrip('/')}/commit/{c.hash}))"
            else:
                ref = f" ({c.hash[:7]})" if c.hash else ""
            lines.append(f"- {scope}{text}{ref}")
        if lines:
            out += [f"### {title}", "", *lines, ""]
    if include_other:
        rest = [c for i, c in enumerate(items) if i not in used]
        if rest:
            out += ["### Other", "", *[f"- {c.subject}" for c in rest], ""]
    return "\n".join(out).rstrip() + "\n" if out else ""


def split_messages(raw: str, *, nul: bool = False) -> list[str]:
    """Split a stream into messages: NUL-separated, or '---' lines, or one per line."""
    if nul or "\0" in raw:
        parts = raw.split("\0")
    elif re.search(r"^---$", raw, re.M):
        parts = re.split(r"^---$", raw, flags=re.M)
    else:
        parts = raw.splitlines()
    return [p.strip("\n") for p in parts if p.strip()]
