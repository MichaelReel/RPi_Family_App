"""Tests for the Google Calendar iCal client (lib/calendar/google_client.py)."""

from datetime import date, datetime
from http import HTTPStatus
from unittest.mock import MagicMock, patch

import pytest
import requests.exceptions
from freezegun import freeze_time

from lib.calendar.google_client import CalendarEvent, get_calendar_events

_VALID_FEED = """\
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Google Inc//Google Calendar 70.9054//EN
BEGIN:VEVENT
DTSTART:20261126T090000Z
DTEND:20261126T100000Z
SUMMARY:School play
LOCATION:Community hall
DESCRIPTION:Annual school play
END:VEVENT
BEGIN:VEVENT
DTSTART:20261128
DTEND:20261129
SUMMARY:Football match
LOCATION:Stadium
END:VEVENT
END:VCALENDAR
"""


def _mock_response(content: bytes, status_code: int = HTTPStatus.OK) -> MagicMock:
    response = MagicMock()
    response.status_code = status_code
    response.content = content
    return response


class TestGetCalendarEvents:
    @patch("lib.calendar.google_client.requests.get")
    def test_parses_valid_ical_feed(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A valid ICS feed with two events should be parsed correctly."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        mock_get.return_value = _mock_response(_VALID_FEED.encode())

        with freeze_time("2026-11-25 12:00:00"):
            events = get_calendar_events()

        assert events is not None
        assert len(events) == 2
        assert events[0].title == "School play"
        assert events[0].location == "Community hall"
        assert events[0].description == "Annual school play"
        assert events[0].date == date(2026, 11, 26)
        assert events[1].title == "Football match"
        assert events[1].location == "Stadium"
        assert events[1].date == date(2026, 11, 28)

    @patch("lib.calendar.google_client.requests.get")
    def test_missing_env_var_returns_none(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An empty GOOGLE_SHARED_CALENDAR should return None without fetching."""
        monkeypatch.setattr("lib.calendar.google_client.GOOGLE_SHARED_CALENDAR", "")
        assert get_calendar_events() is None
        mock_get.assert_not_called()

    @patch("lib.calendar.google_client.requests.get")
    def test_network_error_returns_none(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A requests exception should be caught and return None."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        mock_get.side_effect = requests.exceptions.ConnectionError("boom")
        assert get_calendar_events() is None

    @patch("lib.calendar.google_client.requests.get")
    def test_non_200_returns_none(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A non-200 HTTP status should return None."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        mock_get.return_value = _mock_response(
            b"error", status_code=HTTPStatus.INTERNAL_SERVER_ERROR
        )
        assert get_calendar_events() is None

    @patch("lib.calendar.google_client.requests.get")
    def test_malformed_ical_returns_none(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A feed body that is not valid ICS should return None."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        mock_get.return_value = _mock_response(b"this is not an ics file")
        assert get_calendar_events() is None

    @patch("lib.calendar.google_client.requests.get")
    def test_filters_events_outside_window(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Events more than CALENDAR_EVENT_WINDOW_DAYS out should be excluded."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        feed = (
            "BEGIN:VCALENDAR\n"
            "VERSION:2.0\n"
            "BEGIN:VEVENT\n"
            "DTSTART:20261205T090000Z\n"
            "DTEND:20261205T100000Z\n"
            "SUMMARY:Far future event\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        mock_get.return_value = _mock_response(feed.encode())

        with freeze_time("2026-11-25 12:00:00"):
            events = get_calendar_events()

        # 2026-12-05 is 10 days out, beyond the 7-day window.
        assert events == []

    @patch("lib.calendar.google_client.requests.get")
    def test_events_sorted_by_start_time(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Events should be returned sorted by start_time ascending."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        feed = (
            "BEGIN:VCALENDAR\n"
            "VERSION:2.0\n"
            "BEGIN:VEVENT\n"
            "DTSTART:20261128T090000Z\n"
            "DTEND:20261128T100000Z\n"
            "SUMMARY:Second event\n"
            "END:VEVENT\n"
            "BEGIN:VEVENT\n"
            "DTSTART:20261126T090000Z\n"
            "DTEND:20261126T100000Z\n"
            "SUMMARY:First event\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        mock_get.return_value = _mock_response(feed.encode())

        with freeze_time("2026-11-25 12:00:00"):
            events = get_calendar_events()

        assert events is not None
        assert [event.title for event in events] == ["First event", "Second event"]

    @patch("lib.calendar.google_client.requests.get")
    def test_event_date_derived_from_start_time(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """CalendarEvent.date should equal start_time.date()."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        mock_get.return_value = _mock_response(_VALID_FEED.encode())

        with freeze_time("2026-11-25 12:00:00"):
            events = get_calendar_events()

        assert events is not None
        for event in events:
            assert event.date == event.start_time.date()
            assert isinstance(event, CalendarEvent)
            assert isinstance(event.start_time, datetime)
            assert isinstance(event.end_time, datetime)
