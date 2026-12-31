"""Battery indicator widget for displaying UPS status beside the clock."""

from logging import Logger, getLogger
from typing import Final

from PyQt6.QtCore import QPoint, Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from config.ui import UI_FONT_FAMILY
from lib.ups.battery_reader import BatteryStatus, UPSReader

_LOGGER: Final[Logger] = getLogger(__name__)


class _BatteryIcon(QWidget):
    """Custom-painted battery icon that shows charge level and AC status."""

    _GREEN: Final[QColor] = QColor("#00CC44")
    _YELLOW: Final[QColor] = QColor("#FFD700")
    _RED: Final[QColor] = QColor("#FF4444")
    _OUTLINE_COLOR: Final[QColor] = QColor("#888888")
    _BATTERY_WIDTH: Final[int] = 60
    _BATTERY_HEIGHT: Final[int] = 30
    _TERMINAL_WIDTH: Final[int] = 4
    _TERMINAL_HEIGHT: Final[int] = 12

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._capacity_pct: float = 0.0
        self._ac_connected: bool = False
        self._charging: bool = False
        self.setFixedSize(
            self._BATTERY_WIDTH + self._TERMINAL_WIDTH,
            self._BATTERY_HEIGHT,
        )

    def update_status(self, status: BatteryStatus) -> None:
        """Store the latest reading and repaint."""
        self._capacity_pct = status.capacity_pct
        self._ac_connected = status.ac_connected
        self._charging = status.charging
        self.update()

    def paintEvent(self, event: object) -> None:  # noqa: N802
        """Draw the battery outline, fill bar, and AC indicator."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        battery_rect_x = 0
        battery_rect_y = (self.height() - self._BATTERY_HEIGHT) // 2

        # Draw battery outline
        outline_pen = QPen(self._OUTLINE_COLOR, 2)
        painter.setPen(outline_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(
            battery_rect_x,
            battery_rect_y,
            self._BATTERY_WIDTH,
            self._BATTERY_HEIGHT,
            4,
            4,
        )

        # Draw battery terminal (positive nub on right side)
        terminal_x = battery_rect_x + self._BATTERY_WIDTH
        terminal_y = battery_rect_y + (self._BATTERY_HEIGHT - self._TERMINAL_HEIGHT) // 2
        painter.setBrush(self._OUTLINE_COLOR)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(
            terminal_x, terminal_y,
            self._TERMINAL_WIDTH, self._TERMINAL_HEIGHT,
            1, 1,
        )

        # Draw fill bar based on capacity
        if self._capacity_pct > 0:
            fill_width = int(self._BATTERY_WIDTH * (self._capacity_pct / 100.0))
            fill_color = self._fill_color_for_capacity(self._capacity_pct)
            painter.setBrush(fill_color)
            painter.setPen(Qt.PenStyle.NoPen)
            fill_x = battery_rect_x + 2
            fill_y = battery_rect_y + 2
            fill_height = self._BATTERY_HEIGHT - 4
            if fill_width > 0:
                painter.drawRoundedRect(fill_x, fill_y, fill_width, fill_height, 2, 2)

        # Draw AC indicator (lightning bolt when charging)
        if self._ac_connected and self._charging:
            self._draw_ac_indicator(painter, battery_rect_x, battery_rect_y)

        painter.end()

    def _fill_color_for_capacity(self, capacity_pct: float) -> QColor:
        """Return the fill colour based on charge percentage."""
        if capacity_pct > 50.0:
            return self._GREEN
        elif capacity_pct > 25.0:
            return self._YELLOW
        else:
            return self._RED

    def _draw_ac_indicator(
        self,
        painter: QPainter,
        battery_x: int,
        battery_y: int,
    ) -> None:
        """Draw a small lightning bolt icon on the right side of the battery."""
        bolt_center_x = battery_x + self._BATTERY_WIDTH - 10
        bolt_center_y = battery_y + self._BATTERY_HEIGHT // 2

        painter.setPen(QPen(QColor("#FFD700"), 2))

        points = [
            QPoint(bolt_center_x, bolt_center_y - 8),
            QPoint(bolt_center_x + 4, bolt_center_y - 2),
            QPoint(bolt_center_x - 2, bolt_center_y + 2),
            QPoint(bolt_center_x + 2, bolt_center_y + 8),
        ]

        for index in range(len(points) - 1):
            painter.drawLine(points[index], points[index + 1])


class BatteryIndicatorWidget(QWidget):
    """Compact widget showing UPS battery status beside the clock.

    Polls a ``UPSReader`` every 10 seconds and displays:
    - A custom-painted battery icon with fill level proportional to charge
    - Percentage text below the icon
    - AC/charging indicator (lightning bolt) when on mains power

    If no UPS is detected, the widget hides itself entirely.
    """

    _POLL_INTERVAL_MS: Final[int] = 10_000

    def __init__(
        self,
        reader: UPSReader | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._reader: UPSReader | None = reader
        self._last_status: BatteryStatus | None = None
        self._available: bool | None = None

        self._build_ui()
        self._start_timer()

    def _build_ui(self) -> None:
        """Assemble the battery icon and percentage label."""
        self._battery_icon = _BatteryIcon()
        self._percent_label = QLabel("--%")
        self._percent_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._percent_label.setStyleSheet(
            f"color: #cccccc; font-family: {UI_FONT_FAMILY}, sans-serif;"
            " font-size: 12px;"
        )

        layout = QVBoxLayout()
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)
        layout.addWidget(self._battery_icon, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._percent_label)
        self.setLayout(layout)

    def _start_timer(self) -> None:
        """Start the polling timer to read battery status."""
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll_status)
        self._timer.start(self._POLL_INTERVAL_MS)
        self._poll_status()

    def _poll_status(self) -> None:
        """Read the UPS status and update the display, or hide if unavailable."""
        if self._available is None:
            if self._reader is None:
                # No reader injected: nothing to poll; keep widget hidden.
                self.hide()
                self._timer.stop()
                return
            if not self._reader.is_available():
                _LOGGER.info("No UPS detected; hiding battery indicator")
                self.hide()
                self._timer.stop()
                return
            self._available = True

        status = self._reader.read_status()
        if status is None:
            _LOGGER.warning("UPS read returned None; hiding battery indicator")
            self.hide()
            self._timer.stop()
            return

        self._last_status = status
        self._battery_icon.update_status(status)
        self._percent_label.setText(f"{status.capacity_pct:.0f}%")