"""Tests for the CalendarGroupWidget."""

from PyQt6.QtWidgets import QWidget
from pytestqt.qtbot import QtBot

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