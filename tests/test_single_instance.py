"""Tests for single-instance enforcement (POSIX lock path; the Windows path
uses the same acquire/release API over a named mutex)."""
import sys

import pytest

from time_app.single_instance import SingleInstance


@pytest.fixture
def key(tmp_path):
    return "test.key"


class TestSingleInstance:
    def test_acquire_and_release(self, key, tmp_path):
        first = SingleInstance(key, lock_dir=tmp_path)
        assert first.acquire() is True
        assert first.acquired is True
        first.release()
        assert first.acquired is False

    def test_second_instance_rejected(self, key, tmp_path):
        first = SingleInstance(key, lock_dir=tmp_path)
        second = SingleInstance(key, lock_dir=tmp_path)
        assert first.acquire() is True
        try:
            assert second.acquire() is False
            assert second.acquired is False
        finally:
            first.release()

    def test_release_allows_new_instance(self, key, tmp_path):
        first = SingleInstance(key, lock_dir=tmp_path)
        first.acquire()
        first.release()
        second = SingleInstance(key, lock_dir=tmp_path)
        try:
            assert second.acquire() is True
        finally:
            second.release()

    def test_context_manager(self, key, tmp_path):
        with SingleInstance(key, lock_dir=tmp_path) as guard:
            assert guard.acquired is True
            other = SingleInstance(key, lock_dir=tmp_path)
            assert other.acquire() is False

    def test_different_keys_do_not_conflict(self, tmp_path):
        a = SingleInstance("key.a", lock_dir=tmp_path)
        b = SingleInstance("key.b", lock_dir=tmp_path)
        try:
            assert a.acquire() is True
            assert b.acquire() is True
        finally:
            a.release()
            b.release()

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX lock path")
    def test_stale_lock_file_without_lock_is_reacquirable(self, key, tmp_path):
        # A leftover file (e.g. after a crash, since the OS releases flocks on
        # process death) must not block a new instance.
        (tmp_path / f".{key}.lock").write_text("", encoding="utf-8")
        guard = SingleInstance(key, lock_dir=tmp_path)
        try:
            assert guard.acquire() is True
        finally:
            guard.release()
