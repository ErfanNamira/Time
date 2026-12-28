"""Tests for the scheduling engine: warnings, execution, misses, clock
changes, countdown monotonicity, cancellation and tick pacing."""
from datetime import datetime, timedelta

import pytest

from time_app.models import (ClockRequest, CountdownRequest, PowerAction,
                             build_schedule)
from time_app.scheduler import (EngineEvent, MISSED_GRACE_SECONDS,
                                ScheduleEngine, read_state, schedule_from_state,
                                schedule_to_state, write_state)

NOW = datetime(2026, 1, 1, 10, 0, 0)
INTERVALS = (300, 60, 10)


def make_countdown(seconds: int, now=NOW):
    return build_schedule(
        CountdownRequest(PowerAction.SHUTDOWN, hours=seconds // 3600,
                         minutes=(seconds % 3600) // 60,
                         seconds=seconds % 60), now)


def make_clock(hour=10, minute=5, now=NOW):
    return build_schedule(ClockRequest(PowerAction.SLEEP, hour, minute), now)


class Recorder:
    def __init__(self):
        self.events: list[EngineEvent] = []

    def __call__(self, event: EngineEvent) -> None:
        self.events.append(event)

    def kinds(self):
        return [e.kind for e in self.events]

    def warnings(self):
        return sorted(e.interval for e in self.events if e.is_warning)


class TestCountdownScheduling:
    def test_warning_each_interval_fires_once(self):
        rec = Recorder()
        engine = ScheduleEngine(rec)
        engine.arm(make_countdown(600), now=NOW, mono=0)
        clock_mono = 0
        # advance minute by minute through all three warning thresholds
        for step in (299, 240, 1, 49, 1, 9, 1):  # 599, 359, 360, ... to ~0
            clock_mono += step
            engine.tick(now=NOW + timedelta(seconds=clock_mono), mono=clock_mono,
                        warning_intervals=INTERVALS)
        assert rec.warnings() == [10, 60, 300]

    def test_execute_at_deadline(self):
        rec = Recorder()
        engine = ScheduleEngine(rec)
        engine.arm(make_countdown(60), now=NOW, mono=0)
        engine.tick(now=NOW + timedelta(seconds=60), mono=60,
                    warning_intervals=INTERVALS)
        assert rec.kinds() == ["execute"]
        assert not engine.active  # auto-cleared

    def test_missed_when_far_past_deadline(self):
        rec = Recorder()
        engine = ScheduleEngine(rec)
        engine.arm(make_countdown(60), now=NOW, mono=0)
        late = 60 + MISSED_GRACE_SECONDS + 120
        engine.tick(now=NOW + timedelta(seconds=late), mono=late,
                    warning_intervals=())
        assert rec.kinds() == ["missed"]
        assert not engine.active

    def test_within_grace_still_executes(self):
        rec = Recorder()
        engine = ScheduleEngine(rec)
        engine.arm(make_countdown(60), now=NOW, mono=0)
        late = 60 + MISSED_GRACE_SECONDS - 5
        engine.tick(now=NOW + timedelta(seconds=late), mono=late,
                    warning_intervals=())
        assert rec.kinds() == ["execute"]

    def test_countdown_ignores_wall_clock_changes(self):
        # The system clock jumps a day ahead: a duration-based schedule must
        # still be anchored to the monotonic clock.
        rec = Recorder()
        engine = ScheduleEngine(rec)
        engine.arm(make_countdown(600), now=NOW, mono=0)
        engine.tick(now=NOW + timedelta(days=3), mono=300,
                    warning_intervals=INTERVALS)
        assert rec.kinds() == ["warning"]  # not executed despite wall clock
        assert engine.active

    def test_cancellation_prevents_execution(self):
        rec = Recorder()
        engine = ScheduleEngine(rec)
        engine.arm(make_countdown(60), now=NOW, mono=0)
        assert engine.cancel() is True
        engine.tick(now=NOW + timedelta(seconds=120), mono=120,
                    warning_intervals=())
        assert rec.kinds() == []
        assert engine.cancel() is False

    def test_replace_by_arming(self):
        rec = Recorder()
        engine = ScheduleEngine(rec)
        engine.arm(make_countdown(3600), now=NOW, mono=0)
        engine.arm(make_countdown(120), now=NOW, mono=0)
        engine.tick(now=NOW + timedelta(seconds=121), mono=121,
                    warning_intervals=())
        assert rec.kinds() == ["execute"]
        # the *second* schedule is the one that fired
        assert rec.events[0].schedule.duration_seconds == 120
        assert not engine.active


class TestClockScheduling:
    def test_clock_mode_follows_wall_clock(self):
        # System clock moved forward to the target: execute, even though
        # monotonic time barely advanced.
        rec = Recorder()
        engine = ScheduleEngine(rec)
        engine.arm(make_clock(10, 5), now=NOW, mono=0)
        engine.tick(now=NOW + timedelta(minutes=5), mono=5,
                    warning_intervals=())
        assert rec.kinds() == ["execute"]
        assert not engine.active

    def test_clock_mode_far_past_target_is_missed(self):
        rec = Recorder()
        engine = ScheduleEngine(rec)
        engine.arm(make_clock(10, 5), now=NOW, mono=0)
        engine.tick(now=NOW + timedelta(minutes=30), mono=5,
                    warning_intervals=())
        assert rec.kinds() == ["missed"]
        assert not engine.active

    def test_clock_mode_ignores_monotonic_drift(self):
        rec = Recorder()
        engine = ScheduleEngine(rec)
        engine.arm(make_clock(10, 5), now=NOW, mono=0)
        # monotonic advanced a lot (e.g. machine was suspended) but the wall
        # clock has not reached 10:05 yet -> still active, no execution.
        engine.tick(now=NOW + timedelta(seconds=60), mono=99999,
                    warning_intervals=())
        assert rec.kinds() == []
        assert engine.active

    def test_wall_clock_moved_back(self):
        rec = Recorder()
        engine = ScheduleEngine(rec)
        engine.arm(make_clock(10, 5), now=NOW, mono=0)
        # Clock set back 1 hour: target now 1 hour away again, not missed.
        engine.tick(now=NOW - timedelta(hours=1), mono=5,
                    warning_intervals=())
        assert rec.kinds() == []
        assert engine.active


class TestTickPacing:
    def test_no_schedule_no_delay(self):
        engine = ScheduleEngine(lambda e: None)
        assert engine.next_delay() is None

    def test_delay_capped_at_max_tick(self):
        engine = ScheduleEngine(lambda e: None)
        engine.arm(make_countdown(3600), now=NOW, mono=0)
        assert engine.next_delay(now=NOW, mono=0,
                                  warning_intervals=INTERVALS) == 60.0

    def test_delay_hits_next_warning(self):
        engine = ScheduleEngine(lambda e: None)
        engine.arm(make_countdown(330), now=NOW, mono=0)
        assert engine.next_delay(now=NOW, mono=0,
                                  warning_intervals=(300, 60)) == 30.0

    def test_delay_at_least_min_tick(self):
        engine = ScheduleEngine(lambda e: None)
        engine.arm(make_countdown(2), now=NOW, mono=0)
        assert engine.next_delay(now=NOW, mono=1.99,
                                  warning_intervals=()) == pytest.approx(0.05)

    def test_idle_engine_tick_is_noop(self):
        engine = ScheduleEngine(lambda e: pytest.fail("no events expected"))
        engine.tick()


class TestPersistenceHelpers:
    def test_state_roundtrip(self, tmp_path):
        schedule = make_countdown(3600)
        write_state(tmp_path, schedule)
        loaded = read_state(tmp_path)
        assert loaded == schedule

    def test_write_none_clears_state(self, tmp_path):
        write_state(tmp_path, make_countdown(60))
        write_state(tmp_path, None)
        assert read_state(tmp_path) is None

    def test_corrupt_state_discarded(self, tmp_path):
        (tmp_path / "schedule.json").write_text("}{", encoding="utf-8")
        assert read_state(tmp_path) is None
        assert (tmp_path / "schedule.json.corrupt").exists()

    def test_wrong_version_discarded(self, tmp_path):
        schedule = make_countdown(60)
        state = schedule_to_state(schedule)
        state["version"] = 99
        assert schedule_from_state(state) is None

    def test_invalid_state_discarded(self):
        assert schedule_from_state({"mode": "clock"}) is None
        assert schedule_from_state(None) is None

    def test_execution_before_creation_discarded(self):
        schedule = make_countdown(60)
        state = schedule_to_state(schedule)
        state["execution_time"] = (schedule.created_at -
                                   timedelta(seconds=1)).isoformat()
        assert schedule_from_state(state) is None
