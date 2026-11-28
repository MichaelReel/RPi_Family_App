"""Tests for the CalendarListWidget."""

from pytestqt.qtbot import QtBot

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