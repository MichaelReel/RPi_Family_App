"""Tests for the CalendarListWidget."""

from datetime import date, datetime

from pytestqt.qtbot import QtBot

from lib.calendar.google_client import CalendarEvent
from lib.calendar.widgets.calendar_list import (
    FAMILY_EVENTS,
    CalendarListWidget,
    FamilyEvent,
)


def test_list_renders_hardcoded_events(qtbot: QtBot) -> None:
    """The list should render all hardcoded family events."""
    widget = CalendarListWidget()
    qtbot.addWidget(widget)
    assert len(widget.labels) == len(FAMILY_EVENTS)
    for label, event in zip(widget.labels, FAMILY_EVENTS, strict=True):
        assert event.text in label.text()
        assert event.date_str in label.text()


def test_list_has_correct_number_of_items(qtbot: QtBot) -> None:
    """The list should have the correct number of items."""
    widget = CalendarListWidget()
    qtbot.addWidget(widget)
    assert len(widget.labels) == 5


def test_list_with_custom_events(qtbot: QtBot) -> None:
    """The list should render custom events when provided."""
    custom = [FamilyEvent(date_str="01/01/2027", text="New Year")]
    widget = CalendarListWidget(events=custom)
    qtbot.addWidget(widget)
    assert len(widget.labels) == 1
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

    assert len(widget.labels) == 2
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

    assert len(widget.labels) == len(FAMILY_EVENTS)
    for label, event in zip(widget.labels, FAMILY_EVENTS, strict=True):
        assert event.text in label.text()
        assert event.date_str in label.text()


def test_list_falls_back_to_family_events_on_empty(qtbot: QtBot) -> None:
    """When the source returns an empty list, the list should fall back to FAMILY_EVENTS."""
    source = lambda: []  # noqa: E731
    widget = CalendarListWidget(report_source=source)
    qtbot.addWidget(widget)

    assert len(widget.labels) == len(FAMILY_EVENTS)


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

    assert len(widget.labels) == 1
    assert "Second event" in widget.labels[0].text()
    assert "New location" in widget.labels[0].text()
    assert "28/11/2026" in widget.labels[0].text()
