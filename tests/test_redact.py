from usage_monitor.shell_watcher.redact import Redactor


def test_redacts_password_assignment():
    r = Redactor([r"(?i)(password|secret)\s*[=:]"])
    assert r.is_redacted("PASSWORD=hunter2 ./run.sh")
    assert r.is_redacted("export secret: foo")


def test_does_not_redact_safe_command():
    r = Redactor([r"(?i)(password|secret)\s*[=:]"])
    assert not r.is_redacted("git status")


def test_empty_patterns_redact_nothing():
    r = Redactor([])
    assert not r.is_redacted("anything")
