from __future__ import annotations

import os

from autofag.clock import FakeClock, SystemClock
from autofag.daemon import RunningWatch, process_is_alive, running_watch, stop_process
from autofag.storage.db import create_memory_database
from autofag.storage.repos import RunLock


def _run_lock():
    clock = SystemClock()
    _, session_factory = create_memory_database()
    return RunLock(session_factory, clock)


def test_nothing_running_before_watch_starts():
    assert running_watch(_run_lock()) is None


def test_started_watch_reports_pid_and_host():
    lock = _run_lock()
    lock.acquire("run-1")

    active = running_watch(lock)

    assert isinstance(active, RunningWatch)
    assert active.pid == os.getpid()
    assert active.hostname


def test_released_watch_not_reported():
    lock = _run_lock()
    lock.acquire("run-1")
    lock.release("run-1")

    assert running_watch(lock) is None


def test_release_by_pid_clears_run():
    lock = _run_lock()
    lock.acquire("run-1")

    lock.release_pid(os.getpid())

    assert running_watch(lock) is None


def test_stopping_gone_process_succeeds():
    assert stop_process(999999, FakeClock()) is True


def test_dead_pid_not_alive():
    assert process_is_alive(999999) is False
    assert process_is_alive(os.getpid()) is True


def test_reacquiring_same_run_allowed():
    lock = _run_lock()
    lock.acquire("run-1")
    lock.acquire("run-1")

    active = running_watch(lock)
    assert active is not None


def test_stale_window_outlives_slowest_poll():
    from autofag.config import AppConfig

    config = AppConfig()

    assert config.watch.run_stale_after_seconds() > config.watch.tempo.cold_seconds
