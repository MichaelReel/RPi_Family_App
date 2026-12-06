"""Calendar grid widget: a 7x5 grid of day cells (Sunday start, 5 weeks)."""

from collections.abc import Callable
from datetime import date, timedelta
from logging import Logger, getLogger
from typing import Final

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QLabel, QWidget

from config.ui import (
    CALENDAR_CELL_SPACING,
    CALENDAR_EVENT_DOT_COLOR,
    CALENDAR_MONTH_COLORS,
    CALENDAR_MONTH_LABEL_COLOR,
    CALENDAR_TEXT_COLOR,
    CALENDAR_TODAY_BORDER_COLOR,
    CALENDAR_WEEKEND_COLOR,
    UI_FONT_FAMILY,
)
from lib.calendar.google_client import CalendarEvent

_LOGGER: Final[Logger] = getLogger(__name__)

_WEEKS: Final[int] = 5
_COLUMNS: Final[int] = 7
_CELL_COUNT: Final[int] = _WEEKS * _COLUMNS
_EVENT_DOT: Final[str] = "●"


class CalendarGridWidget(QWidget):
    """Display-only 7x5 calendar grid.

    The grid starts on the Sunday of the current week and spans the next
    four weeks (35 days). Each cell shows the day number, and the short
    month name is shown on the first cell displayed for each month.
    Cells are coloured per calendar month, weekends get a distinct
    background, and the current day gets a distinct border.

    When a `report_source` callable is provided, a coloured event dot (●)
    is rendered on each day that has at least one calendar event.
    """

    def __init__(
        self,
        today: date | None = None,
        report_source: Callable[[], list[CalendarEvent] | None] | None = None,
    ) -> None:
        super().__init__()
        self._today: date = today if today is not None else date.today()
        self._start_date: date = self._today - timedelta(days=self._today.weekday() + 1)
        self._cells: list[QLabel] = []
        self._report_source: Callable[[], list[CalendarEvent] | None] | None = (
            report_source
        )
        self._event_dates: set[date] = set()
        self._build_grid()
        self._refresh_event_dots()

    @property
    def today(self) -> date:
        """The date currently highlighted as "today"."""
        return self._today

    @property
    def start_date(self) -> date:
        """The Sunday of the current week (first cell of the grid)."""
        return self._start_date

    @property
    def cells(self) -> list[QLabel]:
        """The 35 day cells, in grid order (row-major)."""
        return self._cells

    @property
    def event_dates(self) -> set[date]:
        """The set of dates that currently have an event dot."""
        return self._event_dates

    def refresh(self) -> None:
        """Re-fetch events and update the event dots (called by the group timer)."""
        self._refresh_event_dots()

    def refresh_today(self) -> None:
        """Re-evaluate the current date and rebuild the grid if the day changed.

        The grid is built once at construction time from the Sunday of the
        current week, and the "today" border is applied to a single cell. When
        the app runs across midnight, neither is re-evaluated, so the highlight
        stays on the old day (and the grid keeps showing the old week) until the
        app restarts. This method re-reads `date.today()` and, when the day has
        changed, rebuilds the grid so the new week and the new "today" border
        are shown. Event dots are re-applied as part of the rebuild.

        Called by the group timer on every refresh tick; the rebuild only
        happens when the date actually changes, so the steady-state cost is a
        single `date.today()` comparison.
        """
        current = date.today()
        if current == self._today:
            return

        _LOGGER.info("Calendar date changed %s -> %s; rebuilding grid", self._today, current)
        self._today = current
        self._start_date = current - timedelta(days=current.weekday() + 1)
        self._rebuild_grid()
        self._refresh_event_dots()

    def _rebuild_grid(self) -> None:
        """Tear down the existing cells and rebuild the 7x5 grid in place."""
        layout = self.layout()
        assert layout is not None
        for cell in self._cells:
            layout.removeWidget(cell)
            cell.deleteLater()
        self._cells.clear()
        self._build_grid()

    def _refresh_event_dots(self) -> None:
        """Fetch events (if a source is set) and update the event dots on cells."""
        if self._report_source is None:
            return

        try:
            events = self._report_source()
        except Exception:
            _LOGGER.exception("Error calling report_source during _refresh_event_dots")
            return

        if events is None:
            self._event_dates = set()
        else:
            self._event_dates = {event.date for event in events}

        for index, cell in enumerate(self._cells):
            cell_date = self._start_date + timedelta(days=index)
            self._apply_dot(cell, cell_date in self._event_dates)

    def _apply_dot(self, cell: QLabel, has_event: bool) -> None:
        """Add or remove the event dot on a cell, preserving its base text."""
        base_text = cell.text().replace(_EVENT_DOT, "").strip()
        if has_event:
            cell.setText(f"{base_text}\n{_EVENT_DOT}")
            cell.setStyleSheet(
                cell.styleSheet() + f"QLabel {{ color: {CALENDAR_EVENT_DOT_COLOR}; }}"
            )
        else:
            cell.setText(base_text)

    def _build_grid(self) -> None:
        """Build the 7x5 grid of day cells."""
        existing = self.layout()
        if existing is None:
            layout: QGridLayout = QGridLayout()
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(CALENDAR_CELL_SPACING)
            self.setLayout(layout)
        else:
            assert isinstance(existing, QGridLayout)
            layout = existing

        for index in range(_CELL_COUNT):
            cell_date = self._start_date + timedelta(days=index)
            cell = self._build_cell(cell_date, index == 0)
            self._cells.append(cell)
            layout.addWidget(cell, index // _COLUMNS, index % _COLUMNS)

    def _build_cell(self, cell_date: date, is_first_cell: bool) -> QLabel:
        """Build a single day cell label with month/weekend/today styling."""
        cell = QLabel()
        cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cell.setMinimumSize(60, 60)

        is_weekend = cell_date.weekday() >= 5  # Saturday=5, Sunday=6
        is_today = cell_date == self._today
        background = (
            CALENDAR_WEEKEND_COLOR
            if is_weekend
            else CALENDAR_MONTH_COLORS[cell_date.month]
        )

        border = (
            f"2px solid {CALENDAR_TODAY_BORDER_COLOR}"
            if is_today
            else "1px solid transparent"
        )
        cell.setStyleSheet(
            f"QLabel {{"
            f"background-color: {background};"
            f"border: {border};"
            f"border-radius: 4px;"
            f"color: {CALENDAR_TEXT_COLOR};"
            f"font-family: {UI_FONT_FAMILY}, sans-serif;"
            f"font-size: 18px;"
            f"}}"
        )

        # Show the short month name on the first cell displayed for each month.
        previous_date = self._start_date + timedelta(
            days=(cell_date - self._start_date).days - 1
        )
        show_month_label = is_first_cell or cell_date.month != previous_date.month
        if show_month_label:
            month_name = cell_date.strftime("%b")
            cell.setText(f"{month_name}\n{cell_date.day}")
            cell.setStyleSheet(
                cell.styleSheet() + f"QLabel {{ color: {CALENDAR_MONTH_LABEL_COLOR}; }}"
            )
        else:
            cell.setText(str(cell_date.day))

        return cell
