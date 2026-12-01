# conventional-bump

[![CI](https://github.com/saizul/conventional-bump/actions/workflows/ci.yml/badge.svg)](https://github.com/saizul/conventional-bump/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/saizul/conventional-bump?sort=semver)](https://github.com/saizul/conventional-bump/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Stars](https://img.shields.io/github/stars/saizul/conventional-bump?style=social)](https://github.com/saizul/conventional-bump/stargazers)

**Answer "what is the next version?" from your commit history, the Conventional Commits way, and get release notes grouped by type in the same step.**

## Why

Release tooling is often a whole ecosystem when all you need is two answers: the next version number and a tidy list of what changed. `conventional-bump` reads commit messages, applies the Conventional Commits 1.0.0 rules to SemVer and prints both.

## Rules

| Commits since last tag | Bump |
| --- | --- |
| `type!:` or a `BREAKING CHANGE:` footer | major (minor while 0.x, unless `--major-on-zero`) |
| `feat:` | minor (patch while 0.x with `--zero-minor-as-patch`) |
| `fix:`, `perf:` (configurable with `--patch-types`) | patch |
| anything else | no release (exit 3) |

## Features

- Parses `type(scope)!: subject`, bodies and footers, `BREAKING CHANGE` and `BREAKING-CHANGE`
- Reads `git log` since the latest SemVer tag (`--tag-prefix api-v` for monorepo-style tags), or messages on stdin (separate with NUL or `---`)
- Pre-releases: `--pre rc` gives `1.4.0-rc.1`, then `rc.2`
- Markdown release notes grouped into Breaking changes, Features, Fixes, Performance and Other
- JSON output for CI

## Quick start

```bash
conventional-bump next --git            # 1.4.0
conventional-bump next --git --json     # {"current": "1.3.2", "next": "1.4.0", "bump": "minor", ...}
conventional-bump notes --git > notes.md
git log --format=%B%x00 v1.3.2..HEAD | conventional-bump next --current 1.3.2 --nul
```

Exit codes: `0` release needed, `3` nothing to release, `2` usage or git error.

## GitHub Actions

```yaml
- uses: actions/checkout@v5
  with: { fetch-depth: 0 }
- run: pip install git+https://github.com/saizul/conventional-bump@v0.1.0
- id: v
  run: echo "next=$(conventional-bump next --git)" >> "$GITHUB_OUTPUT"
```

## FAQ

**Does it create tags?** No. It only reads and prints, so you stay in control.

## Install

```bash
pip install git+https://github.com/saizul/conventional-bump@v0.1.0
```

Python 3.11+, no runtime dependencies. Wheels and an sdist are attached to each [GitHub release](https://github.com/saizul/conventional-bump/releases).

## Roadmap and good first issues

- Monorepo mode: bump per path
- Read config from pyproject.toml `[tool.conventional-bump]`
- Link commit hashes in notes to the repository
- Detect reverts and drop the reverted commit
- Contributor list in notes
- `--write` to update a version file
- commitlint-style `lint` subcommand

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Security reports: [SECURITY.md](SECURITY.md).

## License

MIT, Saizul Amin.
