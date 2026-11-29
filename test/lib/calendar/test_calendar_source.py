"""Tests for CachedCalendarSource (lib/calendar/calendar_source.py)."""

from datetime import date, datetime
from unittest.mock import MagicMock, patch

from lib.calendar.calendar_source import CachedCalendarSource
from lib.calendar.google_client import CalendarEvent


def _make_event(day: int) -> CalendarEvent:
    return CalendarEvent(
        date=date(2026, 11, day),
        title=f"Event {day}",
        location="Somewhere",
        description="A test event",
        start_time=datetime(2026, 11, day, 9, 0),
        end_time=datetime(2026, 11, day, 10, 0),
    )


class TestCachedCalendarSource:
    @patch("lib.calendar.calendar_source.get_calendar_events")
    def test_first_call_fetches_and_caches(self, mock_fetch: MagicMock) -> None:
        """The first call should hit the feed and cache the result."""
        mock_fetch.return_value = [_make_event(26)]
        source = CachedCalendarSource(ttl_ms=60_000)

        result = source.get_events()

        assert result is not None
        mock_fetch.assert_called_once()

    @patch("lib.calendar.calendar_source.get_calendar_events")
    def test_second_call_within_ttl_does_not_refetch(
        self, mock_fetch: MagicMock
    ) -> None:
        """Within the TTL window a second call returns the cache without re-fetching."""
        mock_fetch.return_value = [_make_event(26)]
        source = CachedCalendarSource(ttl_ms=60_000)

        first = source.get_events()
        second = source.get_events()

        assert first is second  # same object from cache
        assert mock_fetch.call_count == 1  # only one HTTP call

    @patch("lib.calendar.calendar_source.get_calendar_events")
    def test_stale_cache_refetches(self, mock_fetch: MagicMock) -> None:
        """After TTL expires the next call must re-fetch."""
        stale = [_make_event(26)]
        fresh = [_make_event(27)]
        mock_fetch.side_effect = [stale, fresh]
        source = CachedCalendarSource(ttl_ms=0)  # ttl=0 → immediately stale

        first = source.get_events()
        second = source.get_events()

        assert first is stale
        assert second is fresh
        assert mock_fetch.call_count == 2

    @patch("lib.calendar.calendar_source.get_calendar_events")
    def test_fetch_failure_returns_stale_cache(self, mock_fetch: MagicMock) -> None:
        """If the fetch fails but we have a cached list, serve the stale one."""
        cached = [_make_event(26)]
        source = CachedCalendarSource(ttl_ms=60_000)
        source._events = cached  # pre-populate cache
        source._fetched_at = None  # mark as stale

        mock_fetch.return_value = None  # simulate network failure
        result = source.get_events()

        assert result is cached  # fell back to stale cache

    @patch("lib.calendar.calendar_source.get_calendar_events")
    def test_fetch_failure_no_cache_returns_none(self, mock_fetch: MagicMock) -> None:
        """If the fetch fails and there is no cache, return None."""
        mock_fetch.return_value = None
        source = CachedCalendarSource(ttl_ms=60_000)

        result = source.get_events()

        assert result is None

    @patch("lib.calendar.calendar_source.get_calendar_events")
    def test_clear_cache_forces_refetch(self, mock_fetch: MagicMock) -> None:
        """clear_cache() should invalidate the cache so the next call refetches."""
        mock_fetch.return_value = [_make_event(26)]
        source = CachedCalendarSource(ttl_ms=60_000)

        source.get_events()  # populate cache
        source.clear_cache()  # invalidate
        source.get_events()  # should refetch

        assert mock_fetch.call_count == 2

    def test_ttl_defaults_to_calendar_refresh_ms(self) -> None:
        """ttl_ms should default to CALENDAR_REFRESH_MS when not specified."""
        from config import CALENDAR_REFRESH_MS

        source = CachedCalendarSource()
        assert source._ttl_ms == CALENDAR_REFRESH_MS
