"""Static list widget for family events and reminders."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from logging import Logger, getLogger
from typing import Final

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from config.ui import CALENDAR_LIST_TEXT_COLOR, CALENDAR_MONTH_COLORS, UI_FONT_FAMILY
from lib.calendar.event_colors import event_color, event_marker
from lib.calendar.google_client import CalendarEvent

_LOGGER: Final[Logger] = getLogger(__name__)

# Fixed number of rows in the event list so the widget height stays
# consistent regardless of how many events are currently displayed.
_LIST_SLOTS: Final[int] = 12


@dataclass(frozen=True)
class FamilyEvent:
    """A single family event or reminder."""

    date_str: str
    text: str


# Hardcoded family events/reminders (display-only, no interaction).
FAMILY_EVENTS: Final[list[FamilyEvent]] = [
    FamilyEvent(date_str="26/11/2026", text="School play"),
    FamilyEvent(date_str="28/11/2026", text="Football match"),
    FamilyEvent(date_str="01/12/2026", text="Dentist appointment"),
    FamilyEvent(date_str="05/12/2026", text="Grandma's birthday"),
    FamilyEvent(date_str="12/12/2026", text="Christmas party"),
]


class CalendarListWidget(QWidget):
    """Display-only vertical list of family events/reminders.

    When a `report_source` callable is provided, the list is populated from
    live `CalendarEvent` objects (falling back to `FAMILY_EVENTS` when the
    source returns `None` or an empty list). Without a source, the existing
    `events` / `FAMILY_EVENTS` behaviour is preserved.
    """

    def __init__(
        self,
        events: list[FamilyEvent] | None = None,
        report_source: Callable[[], list[CalendarEvent] | None] | None = None,
    ) -> None:
        super().__init__()
        self._report_source: Callable[[], list[CalendarEvent] | None] | None = (
            report_source
        )
        self._events: list[FamilyEvent] = (
            events if events is not None else FAMILY_EVENTS
        )
        self._labels: list[QLabel] = []
        self._build_ui()
        if self._report_source is not None:
            self._refresh_events()

    @property
    def events(self) -> list[FamilyEvent]:
        """The list of family events displayed (fallback list)."""
        return self._events

    @property
    def labels(self) -> list[QLabel]:
        """The rendered event labels, in order."""
        return self._labels

    def refresh(self) -> None:
        """Re-fetch live events and rebuild the labels (called by the group timer)."""
        self._refresh_events()

    def _refresh_events(self) -> None:
        """Fetch live events (if a source is set) and rebuild the labels."""
        if self._report_source is None:
            return

        try:
            live_events = self._report_source()
        except Exception:
            _LOGGER.exception("Error calling report_source during _refresh_events")
            return

        if not live_events:
            self._render_family_events()
            return

        self._render_live_events(live_events)

    def _build_ui(self) -> None:
        """Build the vertical list of event labels (padded to _LIST_SLOTS rows)."""
        layout: QVBoxLayout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.setLayout(layout)
        self._layout: QVBoxLayout = layout

        for event in self._events:
            self._add_label(f"{event.date_str}  {event.text}")
        self._pad_to_slot_count()

    def _clear_labels(self) -> None:
        """Remove all rendered labels from the layout."""
        for label in self._labels:
            self._layout.removeWidget(label)
            label.deleteLater()
        self._labels.clear()

    def _render_family_events(self) -> None:
        """Render the hardcoded FAMILY_EVENTS fallback list (padded to _LIST_SLOTS)."""
        self._clear_labels()
        for event in self._events:
            self._add_label(f"{event.date_str}  {event.text}")
        self._pad_to_slot_count()

    def _render_live_events(self, live_events: list[CalendarEvent]) -> None:
        """Render live CalendarEvent objects as labels (padded to _LIST_SLOTS)."""
        self._clear_labels()
        for event in live_events:
            self._add_live_event_label(event)
        self._pad_to_slot_count()

    def _format_live_event(self, event: CalendarEvent) -> str:
        """Format a live event as `DD/MM/YYYY  <b>HH:MM–HH:MM</b>  Title (Location)`."""
        date_str = event.date.strftime("%d/%m/%Y")
        time_str = self._format_event_time(event)
        text = event.title
        if event.location:
            text = f"{text} ({event.location})"
        return f"{date_str}  <b>{time_str}</b>  {text}"

    @staticmethod
    def _format_event_time(event: CalendarEvent) -> str:
        """Return "All day" for all-day events, else an `HH:MM–HH:MM` range."""
        if event.start_time.time() == datetime.min.time():
            return "All day"
        start = event.start_time.strftime("%H:%M")
        end = event.end_time.strftime("%H:%M")
        return f"{start}–{end}"

    def _add_live_event_label(self, event: CalendarEvent) -> None:
        """Create a month-tinted label with a distinct marker for a live event.

        The row background is the month color of the event's own date (so it
        matches the event's grid cell), and the leading marker glyph is the
        same glyph and color used for the event's grid marker.
        """
        marker = (
            f'<span style="color: {event_color(event)};">{event_marker(event)}</span>'
        )
        text = f"{marker}  {self._format_live_event(event)}"
        background = CALENDAR_MONTH_COLORS[event.date.month]
        label = QLabel(text)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        label.setStyleSheet(
            f"QLabel {{"
            f"background-color: {background};"
            f"color: {CALENDAR_LIST_TEXT_COLOR};"
            f"font-family: {UI_FONT_FAMILY}, sans-serif;"
            f"font-size: 16px;"
            f"}}"
        )
        self._labels.append(label)
        self._layout.addWidget(label)

    def _pad_to_slot_count(self) -> None:
        """Add empty placeholder labels so the list always has _LIST_SLOTS rows."""
        while len(self._labels) < _LIST_SLOTS:
            label = QLabel("")
            label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            label.setStyleSheet(
                f"QLabel {{"
                f"color: {CALENDAR_LIST_TEXT_COLOR};"
                f"font-family: {UI_FONT_FAMILY}, sans-serif;"
                f"font-size: 16px;"
                f"}}"
            )
            self._labels.append(label)
            self._layout.addWidget(label)

    def _add_label(self, text: str) -> None:
        """Create a styled label and append it to the layout."""
        label = QLabel(text)
        label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        label.setStyleSheet(
            f"QLabel {{"
            f"color: {CALENDAR_LIST_TEXT_COLOR};"
            f"font-family: {UI_FONT_FAMILY}, sans-serif;"
            f"font-size: 16px;"
            f"}}"
        )
        self._labels.append(label)
        self._layout.addWidget(label)
