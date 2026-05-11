from datetime import datetime, timezone

from usage_monitor.agent_query._time import iso, parse_when


def test_parse_when_today():
    now = datetime(2026, 5, 11, 14, 30, tzinfo=timezone.utc)
    assert parse_when("today", now=now) == datetime(2026, 5, 11, 0, 0, tzinfo=timezone.utc)


def test_parse_when_relative_days():
    now = datetime(2026, 5, 11, 14, 30, tzinfo=timezone.utc)
    assert parse_when("7 days ago", now=now) == datetime(2026, 5, 4, 14, 30, tzinfo=timezone.utc)


def test_parse_when_iso():
    dt = parse_when("2026-05-10T12:00:00Z")
    assert dt == datetime(2026, 5, 10, 12, 0, tzinfo=timezone.utc)


def test_iso_roundtrip():
    dt = datetime(2026, 5, 10, 12, 0, tzinfo=timezone.utc)
    assert iso(dt) == "2026-05-10T12:00:00Z"
