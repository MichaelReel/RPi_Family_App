"""Calendar grid widget: a 7x5 grid of day cells (Sunday start, 5 weeks)."""

from datetime import date, timedelta
from typing import Final

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QLabel, QWidget

from config.ui import (
    CALENDAR_CELL_SPACING,
    CALENDAR_MONTH_COLORS,
    CALENDAR_MONTH_LABEL_COLOR,
    CALENDAR_TEXT_COLOR,
    CALENDAR_TODAY_BORDER_COLOR,
    CALENDAR_WEEKEND_COLOR,
    UI_FONT_FAMILY,
)

_WEEKS: Final[int] = 5
_COLUMNS: Final[int] = 7
_CELL_COUNT: Final[int] = _WEEKS * _COLUMNS


class CalendarGridWidget(QWidget):
    """Display-only 7x5 calendar grid.

    The grid starts on the Sunday of the current week and spans the next
    four weeks (35 days). Each cell shows the day number, and the short
    month name is shown on the first cell displayed for each month.
    Cells are coloured per calendar month, weekends get a distinct
    background, and the current day gets a distinct border.
    """

    def __init__(self, today: date | None = None) -> None:
        super().__init__()
        self._today: date = today if today is not None else date.today()
        self._start_date: date = self._today - timedelta(days=self._today.weekday() + 1)
        self._cells: list[QLabel] = []
        self._build_grid()

    @property
    def start_date(self) -> date:
        """The Sunday of the current week (first cell of the grid)."""
        return self._start_date

    @property
    def cells(self) -> list[QLabel]:
        """The 35 day cells, in grid order (row-major)."""
        return self._cells

    def _build_grid(self) -> None:
        """Build the 7x5 grid of day cells."""
        layout: QGridLayout = QGridLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(CALENDAR_CELL_SPACING)
        self.setLayout(layout)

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
            CALENDAR_WEEKEND_COLOR if is_weekend else CALENDAR_MONTH_COLORS[cell_date.month]
        )

        border = (
            f"2px solid {CALENDAR_TODAY_BORDER_COLOR}" if is_today else "1px solid transparent"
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
        previous_date = self._start_date + timedelta(days=(cell_date - self._start_date).days - 1)
        show_month_label = is_first_cell or cell_date.month != previous_date.month
        if show_month_label:
            month_name = cell_date.strftime("%b")
            cell.setText(f"{month_name}\n{cell_date.day}")
            cell.setStyleSheet(
                cell.styleSheet()
                + f"QLabel {{ color: {CALENDAR_MONTH_LABEL_COLOR}; }}"
            )
        else:
            cell.setText(str(cell_date.day))

        return cell