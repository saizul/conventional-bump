import io
import json

from conventional_bump import cli, gitlog
from conventional_bump.cli import main


def stdin(monkeypatch, text):
    monkeypatch.setattr("sys.stdin", io.StringIO(text))


def test_next_stdin(monkeypatch, capsys):
    stdin(monkeypatch, "feat: a\nfix: b\n")
    assert main(["next", "--current", "1.2.3"]) == 0
    assert capsys.readouterr().out.strip() == "1.3.0"


def test_next_json(monkeypatch, capsys):
    stdin(monkeypatch, "fix: b\n")
    assert main(["next", "--current", "1.2.3", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data == {"current": "1.2.3", "next": "1.2.4", "bump": "patch", "commits": 1}


def test_nothing_to_release(monkeypatch, capsys):
    stdin(monkeypatch, "docs: a\n")
    assert main(["next", "--current", "1.2.3"]) == 3
    assert capsys.readouterr().out.strip() == "1.2.3"


def test_bad_version(monkeypatch):
    stdin(monkeypatch, "fix: a\n")
    assert main(["next", "--current", "abc"]) == 2


def test_notes_stdin(monkeypatch, capsys):
    stdin(monkeypatch, "feat: shiny\n")
    assert main(["notes", "--current", "0.1.0"]) == 0
    assert "### Features\n\n- shiny" in capsys.readouterr().out


def fake_git(responses):
    def run(args):
        return responses[args[0]]

    return run


def test_gitlog_helpers():
    run = fake_git(
        {"tag": "latest\nv1.4.0\nv1.3.0\n", "log": "aaa\x1ffeat: x\n\x1e\nbbb\x1ffix: y\n\x1e\n"}
    )
    assert gitlog.latest_tag(run) == "v1.4.0"
    assert gitlog.commits_since("v1.4.0", run) == [("aaa", "feat: x"), ("bbb", "fix: y")]


def test_no_tag():
    assert gitlog.latest_tag(fake_git({"tag": "nightly\n"})) is None


def test_next_git(monkeypatch, capsys):
    monkeypatch.setattr(cli, "latest_tag", lambda prefix="v": "v2.0.0")
    monkeypatch.setattr(cli, "commits_since", lambda tag: [("abc1234567", "fix(db): retry")])
    assert main(["next", "--git", "--pre", "rc"]) == 0
    assert capsys.readouterr().out.strip() == "2.0.1-rc.1"


def test_git_error(monkeypatch):
    def boom(prefix="v"):
        raise FileNotFoundError("git not found")

    monkeypatch.setattr(cli, "latest_tag", boom)
    assert main(["next", "--git"]) == 2


def test_tag_prefix():
    run = fake_git({"tag": "web-v3.0.0\napi-v1.2.0\nv9.0.0\n"})
    assert gitlog.latest_tag(run, prefix="api-v") == "api-v1.2.0"
    assert gitlog.latest_tag(run) == "v9.0.0"
    assert gitlog.latest_tag(fake_git({"tag": "1.4.0\n"})) == "1.4.0"


def test_next_git_prefix(monkeypatch, capsys):
    monkeypatch.setattr(cli, "latest_tag", lambda prefix="v": "api-v1.2.0")
    monkeypatch.setattr(cli, "commits_since", lambda tag: [("abc", "feat: x")])
    assert main(["next", "--git", "--tag-prefix", "api-v"]) == 0
    assert capsys.readouterr().out.strip() == "1.3.0"
