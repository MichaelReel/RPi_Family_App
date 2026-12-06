"""Widget that groups the calendar grid and event list together."""

from collections.abc import Callable

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from config import CALENDAR_REFRESH_MS
from config.ui import APP_BG_COLOR
from lib.calendar.google_client import CalendarEvent
from lib.calendar.widgets.calendar_grid import CalendarGridWidget
from lib.calendar.widgets.calendar_list import CalendarListWidget


class CalendarGroupWidget(QWidget):
    """Container that groups the calendar grid and event list into a single widget.

    Mirrors the pattern of ``WeatherGroupWidget`` - a clean grouping so the
    calendar view can be treated as a single unit (e.g. for stacking or swapping).

    When a `report_source` callable is provided, it is forwarded to both the
    grid and list children, and a `QTimer` refreshes both on
    `CALENDAR_REFRESH_MS` (mirroring `FourDayGridWidget._start_refresh_timer`).
    """

    def __init__(
        self,
        bg_color: str = APP_BG_COLOR,
        report_source: Callable[[], list[CalendarEvent] | None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        layout: QVBoxLayout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        self.setLayout(layout)

        self._grid_widget: CalendarGridWidget = CalendarGridWidget(
            report_source=report_source
        )
        self._list_widget: CalendarListWidget = CalendarListWidget(
            report_source=report_source
        )

        layout.addWidget(self._grid_widget)
        layout.addWidget(self._list_widget)

        if report_source is not None:
            self._start_refresh_timer()

    def _start_refresh_timer(self) -> None:
        """Start the periodic timer that refreshes both children in place."""
        self._refresh_timer: QTimer = QTimer(self)
        self._refresh_timer.timeout.connect(self._refresh_children)
        self._refresh_timer.start(CALENDAR_REFRESH_MS)

    def _refresh_children(self) -> None:
        """Refresh both the grid and list widgets."""
        self._grid_widget.refresh_today()
        self._grid_widget.refresh()
        self._list_widget.refresh()
