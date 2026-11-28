"""Static list widget for family events and reminders."""

from dataclasses import dataclass
from typing import Final

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from config.ui import CALENDAR_LIST_TEXT_COLOR, UI_FONT_FAMILY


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
    """Display-only vertical list of hardcoded family events/reminders."""

    def __init__(self, events: list[FamilyEvent] | None = None) -> None:
        super().__init__()
        self._events: list[FamilyEvent] = events if events is not None else FAMILY_EVENTS
        self._labels: list[QLabel] = []
        self._build_ui()

    @property
    def events(self) -> list[FamilyEvent]:
        """The list of family events displayed."""
        return self._events

    @property
    def labels(self) -> list[QLabel]:
        """The rendered event labels, in order."""
        return self._labels

    def _build_ui(self) -> None:
        """Build the vertical list of event labels."""
        layout: QVBoxLayout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.setLayout(layout)

        for event in self._events:
            label = QLabel(f"{event.date_str}  {event.text}")
            label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            label.setStyleSheet(
                f"QLabel {{"
                f"color: {CALENDAR_LIST_TEXT_COLOR};"
                f"font-family: {UI_FONT_FAMILY}, sans-serif;"
                f"font-size: 16px;"
                f"}}"
            )
            self._labels.append(label)
            layout.addWidget(label)