import pytest

from conventional_bump import bump_version, decide_bump, parse_commit, release_notes
from conventional_bump.core import split_messages


def c(msg, h=None):
    return parse_commit(msg, h)


@pytest.mark.parametrize(
    "msg,typ,scope,breaking",
    [
        ("feat: add login", "feat", None, False),
        ("fix(api): handle 500", "fix", "api", False),
        ("feat(ui)!: drop IE", "feat", "ui", True),
        ("refactor!: new core", "refactor", None, True),
        ("FEAT: upper", "feat", None, False),
        ("chore(deps): bump x", "chore", "deps", False),
    ],
)
def test_parse(msg, typ, scope, breaking):
    commit = c(msg)
    assert (commit.type, commit.scope, commit.breaking) == (typ, scope, breaking)


def test_breaking_footer():
    commit = c("feat: x\n\nbody\n\nBREAKING CHANGE: config renamed")
    assert commit.breaking and commit.breaking_notes == ("config renamed",)
    assert c("fix: y\n\nBREAKING-CHANGE: z").breaking


def test_non_conventional():
    commit = c("Merge branch 'main'")
    assert commit.type == "other" and not commit.conventional


def test_missing_space_not_conventional():
    assert c("feat:add").type == "other"


def test_decide():
    assert decide_bump([c("fix: a")], current="1.0.0") == "patch"
    assert decide_bump([c("fix: a"), c("feat: b")], current="1.0.0") == "minor"
    assert decide_bump([c("feat!: b")], current="1.0.0") == "major"
    assert decide_bump([c("docs: a"), c("chore: b")], current="1.0.0") == "none"
    assert decide_bump([], current="1.0.0") == "none"


def test_perf_and_custom_patch_types():
    assert decide_bump([c("perf: faster")], current="1.0.0") == "patch"
    assert decide_bump([c("docs: x")], current="1.0.0", patch_types=["docs"]) == "patch"


def test_zero_rules():
    assert decide_bump([c("feat!: x")], current="0.4.0") == "minor"
    assert decide_bump([c("feat!: x")], current="0.4.0", major_on_zero=True) == "major"
    assert decide_bump([c("feat: x")], current="0.4.0", zero_minor_as_patch=True) == "patch"


@pytest.mark.parametrize(
    "cur,bump,pre,out",
    [
        ("1.2.3", "patch", None, "1.2.4"),
        ("1.2.3", "minor", None, "1.3.0"),
        ("1.2.3", "major", None, "2.0.0"),
        ("v1.2.3", "minor", None, "1.3.0"),
        ("1.2.3", "minor", "rc", "1.3.0-rc.1"),
        ("1.3.0-rc.1", "minor", "rc", "1.3.0-rc.2"),
        ("1.3.0-rc.9", "patch", "rc", "1.3.0-rc.10"),
        ("1.3.0-rc.2", "minor", None, "1.3.0"),
        ("1.3.0-beta.2", "minor", "rc", "1.4.0-rc.1"),
        ("1.2.3", "none", None, "1.2.3"),
    ],
)
def test_bump_version(cur, bump, pre, out):
    assert bump_version(cur, bump, pre=pre) == out


def test_bump_errors():
    with pytest.raises(ValueError):
        bump_version("1.2", "minor")
    with pytest.raises(ValueError):
        bump_version("1.2.3", "huge")


def test_notes_grouping():
    commits = [
        c("feat(auth): SSO login", "abcdef1234"),
        c("fix: crash on empty cart"),
        c("perf: cache prices"),
        c("feat!: remove v1 API\n\nBREAKING CHANGE: /v1 endpoints are gone"),
        c("chore: tidy"),
    ]
    notes = release_notes(commits, version="2.0.0")
    assert notes.startswith("## 2.0.0")
    assert "### Breaking changes\n\n- /v1 endpoints are gone" in notes
    assert "- **auth:** SSO login (abcdef1)" in notes
    assert "### Fixes" in notes and "### Performance" in notes
    assert "tidy" not in notes
    assert notes.count("remove v1 API") == 0


def test_notes_other():
    notes = release_notes([c("docs: readme")], include_other=True)
    assert "### Other" in notes and "readme" in notes


def test_notes_empty():
    assert release_notes([c("chore: x")]) == ""


def test_split_messages():
    assert split_messages("feat: a\nfix: b\n") == ["feat: a", "fix: b"]
    assert split_messages("feat: a\n\nbody\n---\nfix: b") == ["feat: a\n\nbody", "fix: b"]
    assert split_messages("feat: a\n\nbody\0fix: b\0") == ["feat: a\n\nbody", "fix: b"]


def test_notes_repo_links():
    notes = release_notes([c("fix: a", "abcdef1234567")], repo_url="https://github.com/o/r/")
    assert "([abcdef1](https://github.com/o/r/commit/abcdef1234567))" in notes
