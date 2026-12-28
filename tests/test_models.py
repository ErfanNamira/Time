"""Tests for scheduling model math (clock times, durations, next-day logic)."""
from datetime import datetime

import pytest

from time_app.models import (
    ClockRequest, CountdownRequest, PowerAction, ScheduleError, ScheduleMode,
    build_countdown_schedule, build_schedule, next_occurrence,
)

NOW = datetime(2026, 1, 1, 10, 0, 0)


class TestNextOccurrence:
    def test_later_today(self):
        assert next_occurrence(NOW, 22, 30) == datetime(2026, 1, 1, 22, 30)

    def test_earlier_time_gives_tomorrow(self):
        assert next_occurrence(NOW, 7, 0) == datetime(2026, 1, 2, 7, 0)

    def test_exact_now_counts_as_passed(self):
        assert next_occurrence(NOW, 10, 0) == datetime(2026, 1, 2, 10, 0)

    def test_minute_ago_gives_tomorrow(self):
        assert next_occurrence(NOW, 9, 59) == datetime(2026, 1, 2, 9, 59)

    def test_late_night_rolls_over(self):
        late = datetime(2026, 1, 1, 23, 0)
        assert next_occurrence(late, 23, 59) == datetime(2026, 1, 1, 23, 59)
        assert next_occurrence(late, 23, 0) == datetime(2026, 1, 2, 23, 0)

    def test_midnight_boundary(self):
        assert next_occurrence(NOW, 0, 0) == datetime(2026, 1, 2, 0, 0)

    @pytest.mark.parametrize("hour,minute", [(-1, 0), (24, 0), (10, -1), (10, 60)])
    def test_invalid_times_raise(self, hour, minute):
        with pytest.raises(ScheduleError):
            next_occurrence(NOW, hour, minute)


class TestCountdown:
    def test_total_seconds(self):
        req = CountdownRequest(PowerAction.SLEEP, hours=2, minutes=5, seconds=10)
        schedule = build_schedule(req, NOW)
        assert schedule.mode is ScheduleMode.COUNTDOWN
        assert schedule.duration_seconds == 2 * 3600 + 5 * 60 + 10
        assert schedule.execution_time == datetime(2026, 1, 1, 12, 5, 10)

    def test_zero_duration_rejected(self):
        with pytest.raises(ScheduleError):
            build_countdown_schedule(CountdownRequest(PowerAction.SLEEP), NOW)

    def test_negative_rejected(self):
        with pytest.raises(ScheduleError):
            build_countdown_schedule(
                CountdownRequest(PowerAction.SLEEP, minutes=-5), NOW)

    def test_minutes_over_59_rejected(self):
        with pytest.raises(ScheduleError):
            build_countdown_schedule(
                CountdownRequest(PowerAction.SLEEP, minutes=60), NOW)

    def test_hours_over_24_rejected(self):
        with pytest.raises(ScheduleError):
            build_countdown_schedule(
                CountdownRequest(PowerAction.SLEEP, hours=25), NOW)


class TestClockSchedule:
    def test_builds_from_request(self):
        schedule = build_schedule(
            ClockRequest(PowerAction.SHUTDOWN, 7, 0), NOW)
        assert schedule.mode is ScheduleMode.CLOCK
        assert schedule.action is PowerAction.SHUTDOWN
        assert schedule.execution_time == datetime(2026, 1, 2, 7, 0)
        assert schedule.duration_seconds is None

    def test_remaining_seconds(self):
        schedule = build_schedule(
            ClockRequest(PowerAction.SLEEP, 11, 0), NOW)
        assert schedule.remaining_seconds(NOW) == 3600.0
