"""Command line interface."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys

from . import __version__
from .core import bump_version, decide_bump, parse_commit, release_notes, split_messages
from .gitlog import commits_since, latest_tag


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="conventional-bump",
        description="Next SemVer version and release notes from Conventional Commits.",
    )
    p.add_argument("--version", action="version", version=f"conventional-bump {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("next", "notes"):
        s = sub.add_parser(name, help="next version" if name == "next" else "release notes")
        s.add_argument("--git", action="store_true", help="read commits since the latest tag")
        s.add_argument("--current", help="current version (default: latest tag or 0.0.0)")
        s.add_argument("--nul", action="store_true", help="stdin messages are NUL-separated")
        s.add_argument("--pre", help="pre-release label, e.g. rc")
        s.add_argument("--patch-types", default="fix,perf")
        s.add_argument("--major-on-zero", action="store_true")
        s.add_argument("--zero-minor-as-patch", action="store_true")
        s.add_argument("--json", action="store_true")
        s.add_argument("--tag-prefix", default="v", help="tag prefix, e.g. api-v (default v)")
        if name == "notes":
            s.add_argument("--include-other", action="store_true")
            s.add_argument("--repo-url", help="link commit hashes, e.g. https://github.com/o/r")
    args = p.parse_args(argv)
    try:
        if args.git:
            tag = latest_tag(prefix=args.tag_prefix)
            pairs = commits_since(tag)
            current = args.current or (tag.removeprefix(args.tag_prefix) if tag else "0.0.0")
            commits = [parse_commit(m, h) for h, m in pairs]
        else:
            current = args.current or "0.0.0"
            commits = [parse_commit(m) for m in split_messages(sys.stdin.read(), nul=args.nul)]
        bump = decide_bump(
            commits,
            current=current,
            patch_types=args.patch_types.split(","),
            major_on_zero=args.major_on_zero,
            zero_minor_as_patch=args.zero_minor_as_patch,
        )
        nxt = bump_version(current, bump, pre=args.pre) if bump != "none" else current
    except (ValueError, subprocess.CalledProcessError, FileNotFoundError) as exc:
        print(f"conventional-bump: {exc}", file=sys.stderr)
        return 2
    if args.cmd == "next":
        if args.json:
            print(
                json.dumps({"current": current, "next": nxt, "bump": bump, "commits": len(commits)})
            )
        else:
            print(nxt)
    else:
        print(
            release_notes(
                commits, version=nxt, include_other=args.include_other, repo_url=args.repo_url
            ),
            end="",
        )
    return 0 if bump != "none" else 3


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
