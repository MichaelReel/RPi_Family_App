"""Caching calendar data source that avoids duplicate HTTP calls.

`CachedCalendarSource` wraps the low-level `get_calendar_events()` call with a
TTL cache. Multiple widgets can share a single instance so the Google Calendar
iCal feed is only hit once per refresh interval.

Mirrors `lib.metoffice.weather_source.CachedWeatherSource` exactly.
"""

import time
from logging import Logger, getLogger
from typing import Final

from config import CALENDAR_REFRESH_MS
from lib.calendar.google_client import CalendarEvent, get_calendar_events

_LOGGER: Final[Logger] = getLogger(__name__)


class CachedCalendarSource:
    """TTL-cached wrapper around the Google Calendar iCal fetch.

    Call `get_events()` to obtain the latest list of `CalendarEvent`.
    The underlying HTTP call is only made when the cache is empty or older
    than `ttl_ms` milliseconds (defaults to `CALENDAR_REFRESH_MS`).

    Usage in `main.py::

        source = CachedCalendarSource()
        calendar_group = CalendarGroupWidget(report_source=source.get_events, ...)
    """

    def __init__(self, ttl_ms: int = CALENDAR_REFRESH_MS) -> None:
        self._ttl_ms: int = ttl_ms
        self._events: list[CalendarEvent] | None = None
        self._fetched_at: float | None = (
            None  # time.monotonic() of last successful fetch
        )

    def get_events(self) -> list[CalendarEvent] | None:
        """Return a cached event list, or fetch a fresh one if the cache is stale.

        Returns `None` when the fetch fails and no cached list is available.
        """
        if self._events is not None and self._is_fresh():
            return self._events

        fetched = get_calendar_events()
        if fetched is not None:
            self._events = fetched
            self._fetched_at = time.monotonic()
            return fetched

        # Fetch failed — fall back to stale cache if we have one
        if self._events is not None:
            _LOGGER.warning("Calendar fetch failed; serving stale cached events")
            return self._events

        _LOGGER.error("Calendar fetch failed and no cached events available")
        return None

    def clear_cache(self) -> None:
        """Invalidate the cache (e.g. for testing or manual refresh)."""
        self._events = None
        self._fetched_at = None

    def _is_fresh(self) -> bool:
        if self._fetched_at is None:
            return False
        elapsed_ms = (time.monotonic() - self._fetched_at) * 1000.0
        return elapsed_ms < self._ttl_ms
