"""Tests for formatting helpers and interval parsing."""
from datetime import datetime
from pathlib import Path

import pytest

from time_app.utils import (
    format_approx, format_date, format_duration, format_intervals,
    format_target, format_time, parse_intervals, resource_path,
)

NOW = datetime(2026, 12, 29, 23, 0, 0)


class TestFormatDuration:
    def test_seconds_only(self):
        assert format_duration(45) == "45s"

    def test_minutes_only(self):
        assert format_duration(300) == "5m"

    def test_hours_minutes_seconds(self):
        assert format_duration(2 * 3600 + 5 * 60 + 10) == "2h 05m 10s"

    def test_minutes_and_seconds(self):
        assert format_duration(65) == "1m 05s"

    def test_negative_clamped(self):
        assert format_duration(-5) == "0s"


class TestFormatApprox:
    def test_seconds(self):
        assert format_approx(30) == "30 seconds"

    def test_one_minute(self):
        assert format_approx(60) == "1 minute"

    def test_minutes(self):
        assert format_approx(5 * 60) == "5 minutes"

    def test_hours(self):
        assert format_approx(2 * 3600) == "2 hours"


class TestFormatTimes:
    def test_24h(self):
        assert format_time(NOW, "24h") == "23:00"

    def test_12h(self):
        assert format_time(NOW, "12h") == "11:00 PM"

    def test_date(self):
        assert format_date(NOW) == "Tue, 29 Dec 2026"

    def test_target_today(self):
        later = datetime(2026, 12, 29, 23, 30)
        assert format_target(later, NOW) == "Today at 23:30"

    def test_target_tomorrow(self):
        later = datetime(2026, 12, 30, 7, 0)
        assert format_target(later, NOW) == "Tomorrow at 07:00"

    def test_target_later(self):
        later = datetime(2027, 1, 4, 6, 15)
        assert format_target(later, NOW) == "Mon, 04 Jan 2027 at 06:15"


class TestParseIntervals:
    def test_mixed_units(self):
        assert parse_intervals("5m, 1m, 10s") == (300, 60, 10)

    def test_plain_seconds(self):
        assert parse_intervals("300") == (300,)

    def test_hours(self):
        assert parse_intervals("2h") == (7200,)

    def test_sorts_descending_and_dedupes(self):
        assert parse_intervals("10s 300 5m") == (300, 10)

    def test_invalid_token(self):
        with pytest.raises(ValueError):
            parse_intervals("banana")

    def test_out_of_range(self):
        with pytest.raises(ValueError):
            parse_intervals("25h")

    def test_too_many(self):
        with pytest.raises(ValueError):
            parse_intervals("1s 2s 3s 4s 5s 6s")

    def test_empty(self):
        with pytest.raises(ValueError):
            parse_intervals("")

    def test_roundtrip(self):
        assert parse_intervals(format_intervals((300, 60, 10))) == (300, 60, 10)

    def test_format(self):
        assert format_intervals((7200, 300, 45)) == "2h, 5m, 45s"


class TestResourcePath:
    def test_points_at_repo_layout_from_source(self):
        path = resource_path("assets/icon.ico")
        assert isinstance(path, Path)
        assert path.name == "icon.ico"
        assert "assets" in str(path)
