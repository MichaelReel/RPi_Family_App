"""Tests for the Google Calendar iCal client (lib/calendar/google_client.py)."""

import socket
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
        # Non-recurring events have no series_id.
        assert events[0].series_id is None
        assert events[1].series_id is None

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
        """Events beyond CALENDAR_EVENT_WINDOW_DAYS ahead should be excluded."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        feed = (
            "BEGIN:VCALENDAR\n"
            "VERSION:2.0\n"
            "BEGIN:VEVENT\n"
            "DTSTART:20270105T090000Z\n"
            "DTEND:20270105T100000Z\n"
            "SUMMARY:Far future event\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        mock_get.return_value = _mock_response(feed.encode())

        with freeze_time("2026-11-25 12:00:00"):
            events = get_calendar_events()

        # 2027-01-05 is 41 days out, beyond the 28-day forward window.
        assert events == []

    @patch("lib.calendar.google_client.requests.get")
    def test_filters_events_before_window_start(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Events more than CALENDAR_EVENT_WINDOW_DAYS_BACK before today are excluded."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        feed = (
            "BEGIN:VCALENDAR\n"
            "VERSION:2.0\n"
            "BEGIN:VEVENT\n"
            "DTSTART:20261115T090000Z\n"
            "DTEND:20261115T100000Z\n"
            "SUMMARY:Past event\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        mock_get.return_value = _mock_response(feed.encode())

        with freeze_time("2026-11-25 12:00:00"):
            events = get_calendar_events()

        # 2026-11-15 is 10 days before today, beyond the 6-day backward window.
        assert events == []

    @patch("lib.calendar.google_client.requests.get")
    def test_includes_events_within_backward_window(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Events within CALENDAR_EVENT_WINDOW_DAYS_BACK before today are included."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        feed = (
            "BEGIN:VCALENDAR\n"
            "VERSION:2.0\n"
            "BEGIN:VEVENT\n"
            "DTSTART:20261122T090000Z\n"
            "DTEND:20261122T100000Z\n"
            "SUMMARY:Earlier this week\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        mock_get.return_value = _mock_response(feed.encode())

        with freeze_time("2026-11-25 12:00:00"):
            events = get_calendar_events()

        # 2026-11-22 is 3 days before today, within the 6-day backward window.
        assert events is not None
        assert len(events) == 1
        assert events[0].title == "Earlier this week"
        assert events[0].date == date(2026, 11, 22)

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

    @patch("lib.calendar.google_client.requests.get")
    def test_daily_recurring_event_expands(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A daily recurring event should appear on every day in the window."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        feed = (
            "BEGIN:VCALENDAR\n"
            "VERSION:2.0\n"
            "BEGIN:VEVENT\n"
            "DTSTART:20261120T090000Z\n"
            "DTEND:20261120T100000Z\n"
            "RRULE:FREQ=DAILY\n"
            "SUMMARY:Daily standup\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        mock_get.return_value = _mock_response(feed.encode())

        with freeze_time("2026-11-25 12:00:00"):
            events = get_calendar_events()

        # Window: 2026-11-22 (Sunday) to 2026-12-26 (35 days)
        # Daily event starting 2026-11-20 should appear on every day in window.
        assert events is not None
        assert len(events) == 35
        dates = [event.date for event in events]
        assert date(2026, 11, 22) in dates
        assert date(2026, 11, 25) in dates
        assert date(2026, 12, 26) in dates
        # All occurrences of the same recurring event share the same series_id.
        series_ids = {event.series_id for event in events}
        assert len(series_ids) == 1
        assert None not in series_ids

    @patch("lib.calendar.google_client.requests.get")
    def test_weekly_recurring_event_with_byday(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A weekly recurring event with BYDAY should appear on the specified day."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        feed = (
            "BEGIN:VCALENDAR\n"
            "VERSION:2.0\n"
            "BEGIN:VEVENT\n"
            "DTSTART:20261123T090000Z\n"
            "DTEND:20261123T100000Z\n"
            "RRULE:FREQ=WEEKLY;BYDAY=MO\n"
            "SUMMARY:Monday meeting\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        mock_get.return_value = _mock_response(feed.encode())

        with freeze_time("2026-11-25 12:00:00"):
            events = get_calendar_events()

        # Window: 2026-11-22 (Sunday) to 2026-12-26 (35 days)
        # Weekly on Monday: 2026-11-23, 2026-11-30, 2026-12-07, 2026-12-14, 2026-12-21
        assert events is not None
        assert len(events) == 5
        dates = [event.date for event in events]
        assert date(2026, 11, 23) in dates
        assert date(2026, 11, 30) in dates
        assert date(2026, 12, 7) in dates
        assert date(2026, 12, 14) in dates
        assert date(2026, 12, 21) in dates

    @patch("lib.calendar.google_client.requests.get")
    def test_biweekly_recurring_event(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A bi-weekly recurring event should appear every 2 weeks, not every week."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        feed = (
            "BEGIN:VCALENDAR\n"
            "VERSION:2.0\n"
            "BEGIN:VEVENT\n"
            "DTSTART:20261123T090000Z\n"
            "DTEND:20261123T100000Z\n"
            "RRULE:FREQ=WEEKLY;INTERVAL=2;BYDAY=MO\n"
            "SUMMARY:Bi-weekly Monday meeting\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        mock_get.return_value = _mock_response(feed.encode())

        with freeze_time("2026-11-25 12:00:00"):
            events = get_calendar_events()

        # Window: 2026-11-22 (Sunday) to 2026-12-26 (35 days)
        # Bi-weekly on Monday starting 2026-11-23:
        # 2026-11-23 (Monday), 2026-12-07 (Monday, 2 weeks later), 2026-12-21 (Monday, 4 weeks later)
        # Note: 2026-11-30 is skipped because it's only 1 week after 2026-11-23
        assert events is not None
        assert len(events) == 3
        dates = [event.date for event in events]
        assert date(2026, 11, 23) in dates
        assert date(2026, 12, 7) in dates
        assert date(2026, 12, 21) in dates
        # 2026-11-30 should NOT be in the list (it's only 1 week after 2026-11-23)
        assert date(2026, 11, 30) not in dates

    @patch("lib.calendar.google_client.requests.get")
    def test_monthly_recurring_event_with_bymonthday(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A monthly recurring event with BYMONTHDAY should appear on the specified day."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        feed = (
            "BEGIN:VCALENDAR\n"
            "VERSION:2.0\n"
            "BEGIN:VEVENT\n"
            "DTSTART:20261115T090000Z\n"
            "DTEND:20261115T100000Z\n"
            "RRULE:FREQ=MONTHLY;BYMONTHDAY=15\n"
            "SUMMARY:Monthly review\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        mock_get.return_value = _mock_response(feed.encode())

        with freeze_time("2026-11-25 12:00:00"):
            events = get_calendar_events()

        # Window: 2026-11-22 (Sunday) to 2026-12-26 (35 days)
        # Monthly on 15th: 2026-12-15 (only one in window)
        assert events is not None
        assert len(events) == 1
        assert events[0].date == date(2026, 12, 15)

    @patch("lib.calendar.google_client.requests.get")
    def test_recurring_event_with_count_limit(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A recurring event with COUNT should only generate that many occurrences."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        feed = (
            "BEGIN:VCALENDAR\n"
            "VERSION:2.0\n"
            "BEGIN:VEVENT\n"
            "DTSTART:20261120T090000Z\n"
            "DTEND:20261120T100000Z\n"
            "RRULE:FREQ=DAILY;COUNT=5\n"
            "SUMMARY:Limited daily event\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        mock_get.return_value = _mock_response(feed.encode())

        with freeze_time("2026-11-25 12:00:00"):
            events = get_calendar_events()

        # COUNT=5: 2026-11-20, 21, 22, 23, 24
        # Window starts 2026-11-22, so only 22, 23, 24 are in window.
        assert events is not None
        assert len(events) == 3
        dates = [event.date for event in events]
        assert date(2026, 11, 22) in dates
        assert date(2026, 11, 23) in dates
        assert date(2026, 11, 24) in dates

    @patch("lib.calendar.google_client.requests.get")
    def test_recurring_event_with_until_date(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A recurring event with UNTIL should stop after that date."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        feed = (
            "BEGIN:VCALENDAR\n"
            "VERSION:2.0\n"
            "BEGIN:VEVENT\n"
            "DTSTART:20261120T090000Z\n"
            "DTEND:20261120T100000Z\n"
            "RRULE:FREQ=DAILY;UNTIL=20261125T000000Z\n"
            "SUMMARY:Until-limited event\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        mock_get.return_value = _mock_response(feed.encode())

        with freeze_time("2026-11-25 12:00:00"):
            events = get_calendar_events()

        # UNTIL=2026-11-25: 2026-11-20, 21, 22, 23, 24, 25
        # Window starts 2026-11-22, so 22, 23, 24, 25 are in window.
        assert events is not None
        assert len(events) == 4
        dates = [event.date for event in events]
        assert date(2026, 11, 22) in dates
        assert date(2026, 11, 23) in dates
        assert date(2026, 11, 24) in dates
        assert date(2026, 11, 25) in dates

    @patch("lib.calendar.google_client.requests.get")
    def test_socket_gaierror_returns_none(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A DNS resolution error (socket.gaierror) should be caught and return None.

        Regression test for the crash after extended runtime when urllib3 raises a
        socket-level DNS error that does not subclass requests.RequestException.
        """
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        mock_get.side_effect = socket.gaierror(-2, "Name or service not known")

        assert get_calendar_events() is None

    @patch("lib.calendar.google_client.requests.get")
    def test_os_error_returns_none(
        self, mock_get: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A generic OSError should be caught and return None."""
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        mock_get.side_effect = OSError("Network is unreachable")

        assert get_calendar_events() is None

    @patch("lib.calendar.google_client._extract_events")
    @patch("lib.calendar.google_client.requests.get")
    def test_extract_events_failure_returns_none(
        self,
        mock_get: MagicMock,
        mock_extract: MagicMock,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """If _extract_events raises, get_calendar_events should return None.

        Regression test for unguarded RRULE or unexpected iCal structure errors.
        """
        monkeypatch.setattr(
            "lib.calendar.google_client.GOOGLE_SHARED_CALENDAR",
            "https://example.com/calendar.ics",
        )
        mock_get.return_value = _mock_response(_VALID_FEED.encode())
        mock_extract.side_effect = ValueError("Malformed RRULE")

        with freeze_time("2026-11-25 12:00:00"):
            assert get_calendar_events() is None
