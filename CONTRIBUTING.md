# Contributing to conventional-bump

Thanks for helping out.

## Development setup

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
ruff check . && ruff format --check . && mypy && pytest
```

All four must pass; CI runs them on Python 3.11, 3.12 and 3.13. Tests never touch the network.

## Pull requests

- One change per PR, with a test.
- Update `CHANGELOG.md` under *Unreleased*.
- Keep the library dependency-free.

## Good first issues

- `--tag-prefix` other than `v`
- Monorepo mode: bump per path
- Read config from pyproject.toml `[tool.conventional-bump]`
- Link commit hashes in notes to the repository
- Detect reverts and drop the reverted commit
- Contributor list in notes
- `--write` to update a version file
- commitlint-style `lint` subcommand
