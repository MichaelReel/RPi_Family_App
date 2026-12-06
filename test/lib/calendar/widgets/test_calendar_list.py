"""Tests for the CalendarListWidget."""

from collections.abc import Callable
from datetime import date, datetime

from pytestqt.qtbot import QtBot

from config.ui import CALENDAR_MONTH_COLORS
from lib.calendar.event_colors import event_color, event_marker
from lib.calendar.google_client import CalendarEvent
from lib.calendar.widgets.calendar_list import (
    FAMILY_EVENTS,
    CalendarListWidget,
    FamilyEvent,
)


def test_list_renders_hardcoded_events(qtbot: QtBot) -> None:
    """The list should render all hardcoded family events, padded to 12 rows."""
    widget = CalendarListWidget()
    qtbot.addWidget(widget)
    assert len(widget.labels) == 12
    for label, event in zip(widget.labels[: len(FAMILY_EVENTS)], FAMILY_EVENTS, strict=True):
        assert event.text in label.text()
        assert event.date_str in label.text()


def test_list_has_correct_number_of_items(qtbot: QtBot) -> None:
    """The list should always have exactly 12 rows (padded with empty slots)."""
    widget = CalendarListWidget()
    qtbot.addWidget(widget)
    assert len(widget.labels) == 12


def test_list_with_custom_events(qtbot: QtBot) -> None:
    """The list should render custom events when provided, padded to 12 rows."""
    custom = [FamilyEvent(date_str="01/01/2027", text="New Year")]
    widget = CalendarListWidget(events=custom)
    qtbot.addWidget(widget)
    assert len(widget.labels) == 12
    assert "New Year" in widget.labels[0].text()
    assert "01/01/2027" in widget.labels[0].text()


def test_events_property_returns_events(qtbot: QtBot) -> None:
    """The events property should return the list of events."""
    widget = CalendarListWidget()
    qtbot.addWidget(widget)
    assert widget.events == FAMILY_EVENTS


def _make_event(day: int, title: str, location: str = "") -> CalendarEvent:
    return CalendarEvent(
        date=date(2026, 11, day),
        title=title,
        location=location,
        description="A test event",
        start_time=datetime(2026, 11, day, 9, 0),
        end_time=datetime(2026, 11, day, 10, 0),
    )


def test_list_renders_live_events(qtbot: QtBot) -> None:
    """The list should render live CalendarEvent objects when a source is provided."""
    source = lambda: [  # noqa: E731
        _make_event(26, "School play", "Community hall"),
        _make_event(28, "Football match", "Stadium"),
    ]
    widget = CalendarListWidget(report_source=source)
    qtbot.addWidget(widget)

    assert len(widget.labels) == 12
    assert "School play" in widget.labels[0].text()
    assert "Community hall" in widget.labels[0].text()
    assert "26/11/2026" in widget.labels[0].text()
    assert "Football match" in widget.labels[1].text()
    assert "Stadium" in widget.labels[1].text()
    assert "28/11/2026" in widget.labels[1].text()


def test_list_falls_back_to_family_events_on_none(qtbot: QtBot) -> None:
    """When the source returns None, the list should fall back to FAMILY_EVENTS."""
    source = lambda: None  # noqa: E731
    widget = CalendarListWidget(report_source=source)
    qtbot.addWidget(widget)

    assert len(widget.labels) == 12
    for label, event in zip(widget.labels[: len(FAMILY_EVENTS)], FAMILY_EVENTS, strict=True):
        assert event.text in label.text()
        assert event.date_str in label.text()


def test_list_falls_back_to_family_events_on_empty(qtbot: QtBot) -> None:
    """When the source returns an empty list, the list should fall back to FAMILY_EVENTS."""
    source: Callable[[], list[CalendarEvent]] = lambda: []  # noqa: E731
    widget = CalendarListWidget(report_source=source)
    qtbot.addWidget(widget)

    assert len(widget.labels) == 12


def test_list_refresh_updates_events(qtbot: QtBot) -> None:
    """Calling refresh() after the source changes should update the labels."""
    events: list[CalendarEvent] = [_make_event(26, "First event")]
    source = lambda: events  # noqa: E731
    widget = CalendarListWidget(report_source=source)
    qtbot.addWidget(widget)

    assert "First event" in widget.labels[0].text()

    events.clear()
    events.append(_make_event(28, "Second event", "New location"))
    widget.refresh()

    assert len(widget.labels) == 12
    assert "Second event" in widget.labels[0].text()
    assert "New location" in widget.labels[0].text()
    assert "28/11/2026" in widget.labels[0].text()


def test_list_live_event_rows_tinted_with_month_color(qtbot: QtBot) -> None:
    """Each live-event row should be tinted with its own date's month color."""
    # _make_event hard-codes November; build a December event explicitly.
    dec_event = CalendarEvent(
        date=date(2026, 12, 1),
        title="Dentist",
        location="",
        description="A test event",
        start_time=datetime(2026, 12, 1, 9, 0),
        end_time=datetime(2026, 12, 1, 10, 0),
    )
    events = [_make_event(26, "School play"), dec_event]
    source = lambda: events  # noqa: E731
    widget = CalendarListWidget(report_source=source)
    qtbot.addWidget(widget)

    assert len(widget.labels) == 12
    # November event row uses the November month color...
    assert CALENDAR_MONTH_COLORS[11] in widget.labels[0].styleSheet()
    # ...and the December event row uses the December month color.
    assert CALENDAR_MONTH_COLORS[12] in widget.labels[1].styleSheet()


def test_list_live_event_rows_show_matching_marker(qtbot: QtBot) -> None:
    """Each live-event row should show the same marker glyph and color as the grid."""
    event = _make_event(26, "School play", "Community hall")
    source = lambda: [event]  # noqa: E731
    widget = CalendarListWidget(report_source=source)
    qtbot.addWidget(widget)

    label = widget.labels[0]
    # The marker glyph and its color must match the shared event_colors module.
    assert event_marker(event) in label.text()
    assert event_color(event) in label.text()


def test_list_shows_time_range_for_timed_event(qtbot: QtBot) -> None:
    """A timed event should show its start and end times just after the date."""
    event = _make_event(26, "School play", "Community hall")
    source = lambda: [event]  # noqa: E731
    widget = CalendarListWidget(report_source=source)
    qtbot.addWidget(widget)

    text = widget.labels[0].text()
    # 09:00-10:00 range (bolded) appears immediately after the date.
    assert "26/11/2026  <b>09:00-10:00</b>  School play (Community hall)" in text


def test_list_shows_all_day_for_all_day_event(qtbot: QtBot) -> None:
    """An all-day event (start_time normalised to midnight) should show 'All day'."""
    event = CalendarEvent(
        date=date(2026, 11, 26),
        title="Family day out",
        location="Park",
        description="All day",
        start_time=datetime(2026, 11, 26, 0, 0),
        end_time=datetime(2026, 11, 26, 0, 0),
    )
    source = lambda: [event]  # noqa: E731
    widget = CalendarListWidget(report_source=source)
    qtbot.addWidget(widget)

    text = widget.labels[0].text()
    assert "26/11/2026  <b>All day</b>  Family day out (Park)" in text
