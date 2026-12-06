"""Tests for the CalendarGridWidget."""

from datetime import date, datetime, timedelta

from freezegun import freeze_time
from pytestqt.qtbot import QtBot

from config.ui import (
    CALENDAR_MONTH_COLORS,
    CALENDAR_TODAY_BORDER_COLOR,
    CALENDAR_WEEKEND_COLOR,
)
from lib.calendar.event_colors import event_color, event_marker
from lib.calendar.google_client import CalendarEvent
from lib.calendar.widgets.calendar_grid import CalendarGridWidget

_BASE_DATE = date(2026, 11, 25)  # a Wednesday


def _make_grid(today: date | None = None) -> CalendarGridWidget:
    return CalendarGridWidget(today=today or _BASE_DATE)


def test_grid_has_35_cells(qtbot: QtBot) -> None:
    """Grid should contain exactly 35 day cells (7x5)."""
    grid = _make_grid()
    qtbot.addWidget(grid)
    assert len(grid.cells) == 35


def test_first_cell_is_sunday_of_current_week(qtbot: QtBot) -> None:
    """The first cell should be the Sunday of the current week."""
    grid = _make_grid()
    qtbot.addWidget(grid)
    expected_sunday = _BASE_DATE - timedelta(days=_BASE_DATE.weekday() + 1)
    assert grid.start_date == expected_sunday
    assert grid.start_date.weekday() == 6  # Sunday


def test_current_day_cell_has_today_border(qtbot: QtBot) -> None:
    """The cell for today should have the today border color."""
    grid = _make_grid()
    qtbot.addWidget(grid)
    today_index = (_BASE_DATE - grid.start_date).days
    today_cell = grid.cells[today_index]
    assert CALENDAR_TODAY_BORDER_COLOR in today_cell.styleSheet()


def test_non_today_cells_have_no_today_border(qtbot: QtBot) -> None:
    """Cells other than today should not have the today border color."""
    grid = _make_grid()
    qtbot.addWidget(grid)
    today_index = (_BASE_DATE - grid.start_date).days
    for i, cell in enumerate(grid.cells):
        if i != today_index:
            assert CALENDAR_TODAY_BORDER_COLOR not in cell.styleSheet()


def test_weekend_cells_have_weekend_color(qtbot: QtBot) -> None:
    """Saturday and Sunday cells should have the weekend background color."""
    grid = _make_grid()
    qtbot.addWidget(grid)
    for cell in grid.cells:
        # Determine the date for this cell by its index
        index = grid.cells.index(cell)
        cell_date = grid.start_date + timedelta(days=index)
        if cell_date.weekday() >= 5:  # Sat/Sun
            assert CALENDAR_WEEKEND_COLOR in cell.styleSheet()
        else:
            assert CALENDAR_WEEKEND_COLOR not in cell.styleSheet()


def test_weekday_cells_have_month_color(qtbot: QtBot) -> None:
    """Weekday cells should have their month's background color."""
    grid = _make_grid()
    qtbot.addWidget(grid)
    for index, cell in enumerate(grid.cells):
        cell_date = grid.start_date + timedelta(days=index)
        if cell_date.weekday() < 5:  # Mon-Fri
            expected_color = CALENDAR_MONTH_COLORS[cell_date.month]
            assert expected_color in cell.styleSheet()


def test_november_and_december_cells_have_different_colors(qtbot: QtBot) -> None:
    """November and December weekday cells should have different background colors."""
    grid = _make_grid()
    qtbot.addWidget(grid)
    nov_colors: set[str] = set()
    dec_colors: set[str] = set()
    for index, _cell in enumerate(grid.cells):
        cell_date = grid.start_date + timedelta(days=index)
        if cell_date.weekday() < 5:
            if cell_date.month == 11:
                nov_colors.add(CALENDAR_MONTH_COLORS[11])
            elif cell_date.month == 12:
                dec_colors.add(CALENDAR_MONTH_COLORS[12])
    assert nov_colors, "Expected at least one November weekday cell"
    assert dec_colors, "Expected at least one December weekday cell"
    assert CALENDAR_MONTH_COLORS[11] != CALENDAR_MONTH_COLORS[12]


def test_month_label_on_first_cell_of_each_month(qtbot: QtBot) -> None:
    """The short month name should appear on the first cell shown for each month."""
    grid = _make_grid()
    qtbot.addWidget(grid)
    for index, cell in enumerate(grid.cells):
        cell_date = grid.start_date + timedelta(days=index)
        is_first_in_grid = index == 0
        previous_date = (
            grid.start_date + timedelta(days=index - 1) if index > 0 else None
        )
        is_first_of_month = is_first_in_grid or (
            previous_date is not None and cell_date.month != previous_date.month
        )
        if is_first_of_month:
            month_name = cell_date.strftime("%b")
            assert month_name in cell.text(), (
                f"Expected '{month_name}' in cell {index} ({cell_date}), got '{cell.text()}'"
            )
        else:
            month_name = cell_date.strftime("%b")
            assert month_name not in cell.text(), (
                f"Did not expect '{month_name}' in cell {index} ({cell_date}), got '{cell.text()}'"
            )


def test_day_numbers_shown_in_every_cell(qtbot: QtBot) -> None:
    """Every cell should show its day number."""
    grid = _make_grid()
    qtbot.addWidget(grid)
    for index, cell in enumerate(grid.cells):
        cell_date = grid.start_date + timedelta(days=index)
        assert str(cell_date.day) in cell.text()


def test_grid_with_frozen_time(qtbot: QtBot) -> None:
    """Grid built without an explicit date should use the frozen current date."""
    with freeze_time("2026-11-25 12:00:00"):
        grid = CalendarGridWidget()
    qtbot.addWidget(grid)
    assert grid.start_date == date(2026, 11, 22)  # Sunday of the week containing Nov 25


def _make_event(day: int) -> CalendarEvent:
    return CalendarEvent(
        date=date(2026, 11, day),
        title=f"Event {day}",
        location="Somewhere",
        description="A test event",
        start_time=datetime(2026, 11, day, 9, 0),
        end_time=datetime(2026, 11, day, 10, 0),
    )


def test_grid_shows_marker_on_event_days(qtbot: QtBot) -> None:
    """Cells on days with events should contain the event's marker glyph."""
    source = lambda: [_make_event(26), _make_event(28)]  # noqa: E731
    grid = CalendarGridWidget(today=_BASE_DATE, report_source=source)
    qtbot.addWidget(grid)

    for index, cell in enumerate(grid.cells):
        cell_date = grid.start_date + timedelta(days=index)
        if cell_date in (date(2026, 11, 26), date(2026, 11, 28)):
            event = _make_event(cell_date.day)
            assert event_marker(event) in cell.text(), f"Expected marker on {cell_date}"
        else:
            assert "<span" not in cell.text(), f"Did not expect marker on {cell_date}"


def test_grid_shows_distinct_markers_for_multiple_events_same_day(qtbot: QtBot) -> None:
    """A day with several events should show a distinct marker per event."""
    event_a = _make_event(26)
    event_b = CalendarEvent(
        date=date(2026, 11, 26),
        title="Second event same day",
        location="Somewhere",
        description="A test event",
        start_time=datetime(2026, 11, 26, 14, 0),
        end_time=datetime(2026, 11, 26, 15, 0),
    )
    source = lambda: [event_a, event_b]  # noqa: E731
    grid = CalendarGridWidget(today=_BASE_DATE, report_source=source)
    qtbot.addWidget(grid)

    index = (date(2026, 11, 26) - grid.start_date).days
    cell = grid.cells[index]
    # Both events' markers and colors should be present in the cell.
    assert event_marker(event_a) in cell.text()
    assert event_marker(event_b) in cell.text()
    assert event_color(event_a) in cell.text()
    assert event_color(event_b) in cell.text()
    # The two events must be assigned distinct markers and colors.
    assert event_marker(event_a) != event_marker(event_b)
    assert event_color(event_a) != event_color(event_b)


def test_grid_no_marker_on_non_event_days(qtbot: QtBot) -> None:
    """Cells on days without events should not contain any event marker."""
    source = lambda: [_make_event(26)]  # noqa: E731
    grid = CalendarGridWidget(today=_BASE_DATE, report_source=source)
    qtbot.addWidget(grid)

    for index, cell in enumerate(grid.cells):
        cell_date = grid.start_date + timedelta(days=index)
        if cell_date != date(2026, 11, 26):
            assert "<span" not in cell.text(), f"Did not expect marker on {cell_date}"


def test_grid_refresh_updates_markers(qtbot: QtBot) -> None:
    """Calling refresh() after the source changes should update the markers."""
    events: list[CalendarEvent] = [_make_event(26)]
    source = lambda: events  # noqa: E731
    grid = CalendarGridWidget(today=_BASE_DATE, report_source=source)
    qtbot.addWidget(grid)

    # Initially only Nov 26 has a marker.
    assert "<span" in grid.cells[(_BASE_DATE - grid.start_date).days + 1].text()

    # Change the source to return a different event and refresh.
    events.clear()
    events.append(_make_event(28))
    grid.refresh()

    # Now Nov 28 should have a marker and Nov 26 should not.
    for index, cell in enumerate(grid.cells):
        cell_date = grid.start_date + timedelta(days=index)
        if cell_date == date(2026, 11, 28):
            assert "<span" in cell.text()
        else:
            assert "<span" not in cell.text()


def test_grid_no_source_no_markers(qtbot: QtBot) -> None:
    """Without a report_source, no cells should have an event marker."""
    grid = CalendarGridWidget(today=_BASE_DATE)
    qtbot.addWidget(grid)
    for cell in grid.cells:
        assert "<span" not in cell.text()


def test_refresh_today_noop_when_date_unchanged(qtbot: QtBot) -> None:
    """refresh_today() should not rebuild the grid when the date is unchanged."""
    grid = CalendarGridWidget(today=_BASE_DATE)
    qtbot.addWidget(grid)
    original_cells = list(grid.cells)

    with freeze_time("2026-11-25 12:00:00"):
        grid.refresh_today()

    assert grid.today == _BASE_DATE
    assert grid.start_date == _BASE_DATE - timedelta(days=_BASE_DATE.weekday() + 1)
    # The same cell objects should still be in place (no rebuild).
    assert grid.cells == original_cells


def test_refresh_today_rebuilds_when_date_changes(qtbot: QtBot) -> None:
    """refresh_today() should rebuild the grid when the date has changed."""
    grid = CalendarGridWidget(today=_BASE_DATE)
    qtbot.addWidget(grid)
    original_cells = list(grid.cells)

    # Simulate the app running across midnight into the next day.
    next_day = _BASE_DATE + timedelta(days=1)
    with freeze_time(next_day.isoformat() + " 00:30:00"):
        grid.refresh_today()

    assert grid.today == next_day
    # The grid was rebuilt with fresh cell objects.
    assert grid.cells != original_cells
    assert len(grid.cells) == 35


def test_refresh_today_advances_week_when_crossing_week_boundary(qtbot: QtBot) -> None:
    """When the date change crosses into a new week, the grid must advance."""
    # 2026-11-29 is a Sunday; the following Monday starts a new week.
    sunday = date(2026, 11, 29)
    grid = CalendarGridWidget(today=sunday)
    qtbot.addWidget(grid)
    original_start = grid.start_date

    monday = sunday + timedelta(days=1)
    with freeze_time(monday.isoformat() + " 00:30:00"):
        grid.refresh_today()

    assert grid.today == monday
    # The grid should now start on the Sunday of the new week.
    assert grid.start_date == monday - timedelta(days=monday.weekday() + 1)
    assert grid.start_date != original_start


def test_refresh_today_moves_today_border(qtbot: QtBot) -> None:
    """After a date change, the today border should move to the new day's cell."""
    grid = CalendarGridWidget(today=_BASE_DATE)
    qtbot.addWidget(grid)

    next_day = _BASE_DATE + timedelta(days=1)
    with freeze_time(next_day.isoformat() + " 00:30:00"):
        grid.refresh_today()

    # The new "today" cell should carry the today border...
    today_index = (next_day - grid.start_date).days
    assert CALENDAR_TODAY_BORDER_COLOR in grid.cells[today_index].styleSheet()
    # ...and no other cell should.
    for i, cell in enumerate(grid.cells):
        if i != today_index:
            assert CALENDAR_TODAY_BORDER_COLOR not in cell.styleSheet()


def test_refresh_today_preserves_event_markers(qtbot: QtBot) -> None:
    """After a date change, event markers should still be applied to the new grid."""
    events: list[CalendarEvent] = [_make_event(26)]
    source = lambda: events  # noqa: E731
    grid = CalendarGridWidget(today=_BASE_DATE, report_source=source)
    qtbot.addWidget(grid)

    next_day = _BASE_DATE + timedelta(days=1)
    with freeze_time(next_day.isoformat() + " 00:30:00"):
        grid.refresh_today()

    # The rebuilt grid should still show the marker on the event day.
    for index, cell in enumerate(grid.cells):
        cell_date = grid.start_date + timedelta(days=index)
        if cell_date == date(2026, 11, 26):
            assert "<span" in cell.text()
        else:
            assert "<span" not in cell.text()
