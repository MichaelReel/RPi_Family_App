"""Deterministic per-event colors and markers for the calendar widgets.

The iCal feed carries no color information, so each event is assigned a
distinct color and marker glyph derived from a stable identity (date +
title + start time). The same event therefore always maps to the same
color and marker, which lets the grid dot and the event-list marker for a
given event match exactly across refreshes.
"""

from hashlib import sha256
from typing import Final

from lib.calendar.google_client import CalendarEvent

# High-contrast palette chosen to read well on the dark month-colored
# backgrounds used by the grid cells and list rows.
_EVENT_COLORS: Final[tuple[str, ...]] = (
    "#FF6B6B",  # coral red
    "#4ECDC4",  # teal
    "#FFD93D",  # yellow
    "#6BCB77",  # green
    "#4D96FF",  # blue
    "#FF9F45",  # orange
    "#C792EA",  # purple
    "#F78FB3",  # pink
    "#82E0AA",  # mint
    "#F5B041",  # amber
    "#7FB3D5",  # sky
    "#D2B48C",  # tan
)

# Distinct marker glyphs, one per palette slot, so the color and the shape
# are both unique per event.
_EVENT_MARKERS: Final[tuple[str, ...]] = (
    "\u25cf",  # black circle
    "\u25c6",  # black diamond
    "\u25b2",  # black up-pointing triangle
    "\u25a0",  # black square
    "\u2605",  # black star
    "\u271a",  # heavy Greek cross
    "\u25d0",  # left half black circle
    "\u25c8",  # lozenge
    "\u2726",  # six pointed black star
    "\u2b22",  # black hexagon
    "\u25c9",  # fisheye
    "\u273f",  # sixteen petal flower
)


def _identity(event: CalendarEvent) -> int:
    """Return a stable hash for an event's identity.

    For recurring events (those with a `series_id`), the identity is derived
    from the series identifier so that all occurrences of the same recurring
    event share the same color and marker.

    For non-recurring events, the identity is derived from the date, title
    and start time so that different events (even on the same day) produce
    different values.

    A SHA-256 digest is used rather than the built-in ``hash()`` because
    ``hash()`` is randomised per process (PYTHONHASHSEED), which would make
    the color/marker assignment change on every run and could let two events
    on the same day collide.
    """
    if event.series_id is not None:
        key = f"series|{event.series_id}"
    else:
        key = f"{event.date}|{event.title}|{event.start_time}"
    return int.from_bytes(sha256(key.encode("utf-8")).digest()[:8], "big")


def event_color(event: CalendarEvent) -> str:
    """Return the distinct color assigned to `event`."""
    return _EVENT_COLORS[_identity(event) % len(_EVENT_COLORS)]


def event_marker(event: CalendarEvent) -> str:
    """Return the distinct marker glyph assigned to `event`."""
    return _EVENT_MARKERS[_identity(event) % len(_EVENT_MARKERS)]
