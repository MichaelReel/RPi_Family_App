"""Widget that groups the calendar grid and event list together."""

from PyQt6.QtWidgets import QVBoxLayout, QWidget

from config.ui import APP_BG_COLOR
from lib.calendar.widgets.calendar_grid import CalendarGridWidget
from lib.calendar.widgets.calendar_list import CalendarListWidget


class CalendarGroupWidget(QWidget):
    """Container that groups the calendar grid and event list into a single widget.

    Mirrors the pattern of ``WeatherGroupWidget`` — a clean grouping so the
    calendar view can be treated as a single unit (e.g. for stacking or swapping).
    """

    def __init__(
        self,
        bg_color: str = APP_BG_COLOR,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        layout: QVBoxLayout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        self.setLayout(layout)

        self._grid_widget: CalendarGridWidget = CalendarGridWidget()
        self._list_widget: CalendarListWidget = CalendarListWidget()

        layout.addWidget(self._grid_widget)
        layout.addWidget(self._list_widget)