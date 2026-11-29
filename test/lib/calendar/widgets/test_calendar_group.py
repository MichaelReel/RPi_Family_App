"""Tests for the CalendarGroupWidget."""

from datetime import date, datetime

from PyQt6.QtWidgets import QWidget
from pytestqt.qtbot import QtBot

from lib.calendar.google_client import CalendarEvent
from lib.calendar.widgets.calendar_grid import CalendarGridWidget
from lib.calendar.widgets.calendar_group import CalendarGroupWidget
from lib.calendar.widgets.calendar_list import CalendarListWidget


def test_group_contains_grid_and_list(qtbot: QtBot) -> None:
    """The group should contain both CalendarGridWidget and CalendarListWidget."""
    group = CalendarGroupWidget()
    qtbot.addWidget(group)
    assert isinstance(group._grid_widget, CalendarGridWidget)
    assert isinstance(group._list_widget, CalendarListWidget)


def test_group_layout_has_two_widgets(qtbot: QtBot) -> None:
    """The group's layout should contain exactly two child widgets."""
    group = CalendarGroupWidget()
    qtbot.addWidget(group)
    layout = group.layout()
    assert layout is not None
    assert layout.count() == 2


def test_group_is_a_widget(qtbot: QtBot) -> None:
    """The group should be a QWidget."""
    group = CalendarGroupWidget()
    qtbot.addWidget(group)
    assert isinstance(group, QWidget)


def _make_event(day: int) -> CalendarEvent:
    return CalendarEvent(
        date=date(2026, 11, day),
        title=f"Event {day}",
        location="Somewhere",
        description="A test event",
        start_time=datetime(2026, 11, day, 9, 0),
        end_time=datetime(2026, 11, day, 10, 0),
    )


def test_group_passes_source_to_children(qtbot: QtBot) -> None:
    """The group should forward the report_source to both children."""
    source = lambda: [_make_event(26)]  # noqa: E731
    group = CalendarGroupWidget(report_source=source)
    qtbot.addWidget(group)

    assert group._grid_widget._report_source is source
    assert group._list_widget._report_source is source


def test_group_starts_timer_when_source_provided(qtbot: QtBot) -> None:
    """The group should start a refresh timer when a source is provided."""
    source = lambda: [_make_event(26)]  # noqa: E731
    group = CalendarGroupWidget(report_source=source)
    qtbot.addWidget(group)

    assert hasattr(group, "_refresh_timer")
    assert group._refresh_timer.isActive()


def test_group_no_timer_without_source(qtbot: QtBot) -> None:
    """The group should not have a refresh timer when no source is provided."""
    group = CalendarGroupWidget()
    qtbot.addWidget(group)

    assert not hasattr(group, "_refresh_timer")
