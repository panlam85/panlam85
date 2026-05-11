from usage_monitor.shell_watcher.parsers import (
    parse_bash, parse_fish, parse_powershell, parse_zsh,
)


def test_zsh_extended_history_basic():
    text = ": 1714000000:0;git status\n: 1714000005:0;ls -la\n"
    out = list(parse_zsh(text))
    assert len(out) == 2
    assert out[0].command == "git status"
    assert out[0].epoch == 1714000000
    assert out[1].command == "ls -la"
    assert out[1].epoch == 1714000005


def test_zsh_multiline_continuation():
    text = ": 1714000000:0;echo foo \\\nbar\n: 1714000010:0;pwd\n"
    out = list(parse_zsh(text))
    assert len(out) == 2
    assert "foo" in out[0].command and "bar" in out[0].command
    assert out[1].command == "pwd"


def test_zsh_plain_lines_untimed():
    text = "git status\nls\n"
    out = list(parse_zsh(text))
    assert [(e.command, e.epoch) for e in out] == [("git status", None), ("ls", None)]


def test_bash_with_timestamps():
    text = "#1714000000\ngit status\n#1714000005\nls -la\n"
    out = list(parse_bash(text))
    assert [(e.command, e.epoch) for e in out] == [
        ("git status", 1714000000),
        ("ls -la", 1714000005),
    ]


def test_bash_without_timestamps():
    text = "git status\nls -la\n"
    out = list(parse_bash(text))
    assert [(e.command, e.epoch) for e in out] == [
        ("git status", None),
        ("ls -la", None),
    ]


def test_fish_history():
    text = (
        "- cmd: git status\n"
        "  when: 1714000000\n"
        "- cmd: echo hi\\nthere\n"
        "  when: 1714000010\n"
    )
    out = list(parse_fish(text))
    assert len(out) == 2
    assert out[0].command == "git status"
    assert out[0].epoch == 1714000000
    assert out[1].command == "echo hi\nthere"
    assert out[1].epoch == 1714000010


def test_powershell_history():
    text = "Get-Process\nGet-ChildItem -Force\n\n"
    out = list(parse_powershell(text))
    assert [e.command for e in out] == ["Get-Process", "Get-ChildItem -Force"]
    assert all(e.epoch is None for e in out)
