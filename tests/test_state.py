from usage_monitor.shell_watcher.state import WatcherState


def test_initial_read_returns_full_contents(tmp_path):
    hist = tmp_path / "history"
    hist.write_text("line1\nline2\n")
    state = WatcherState(tmp_path / "state.json")
    text, _ = state.read_new_text(hist)
    assert text == "line1\nline2\n"


def test_subsequent_read_returns_only_new_bytes(tmp_path):
    hist = tmp_path / "history"
    hist.write_text("line1\n")
    state = WatcherState(tmp_path / "state.json")
    first, _ = state.read_new_text(hist)
    assert first == "line1\n"
    with hist.open("a") as f:
        f.write("line2\n")
    second, _ = state.read_new_text(hist)
    assert second == "line2\n"


def test_truncation_resets_offset(tmp_path):
    hist = tmp_path / "history"
    hist.write_text("first big chunk of data\n")
    state = WatcherState(tmp_path / "state.json")
    state.read_new_text(hist)
    hist.write_text("x\n")  # smaller than previous size
    text, _ = state.read_new_text(hist)
    assert text == "x\n"


def test_state_persists_across_instances(tmp_path):
    hist = tmp_path / "history"
    hist.write_text("a\nb\n")
    state_path = tmp_path / "state.json"
    s1 = WatcherState(state_path)
    s1.read_new_text(hist)
    s1.save()
    s2 = WatcherState(state_path)
    with hist.open("a") as f:
        f.write("c\n")
    text, _ = s2.read_new_text(hist)
    assert text == "c\n"
