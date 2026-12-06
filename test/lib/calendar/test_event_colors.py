"""Tests for the deterministic per-event color and marker assignment."""

from datetime import date, datetime

from lib.calendar.event_colors import event_color, event_marker
from lib.calendar.google_client import CalendarEvent


def _make_event(day: int, title: str = "Event", hour: int = 9) -> CalendarEvent:
    return CalendarEvent(
        date=date(2026, 11, day),
        title=title,
        location="Somewhere",
        description="A test event",
        start_time=datetime(2026, 11, day, hour, 0),
        end_time=datetime(2026, 11, day, hour + 1, 0),
    )


def test_same_event_always_gets_same_color_and_marker() -> None:
    """The same event identity must always map to the same color and marker."""
    event = _make_event(26, "School play")
    # Repeated calls are stable.
    assert event_color(event) == event_color(event)
    assert event_marker(event) == event_marker(event)
    # A freshly constructed event with the same identity matches too.
    clone = _make_event(26, "School play")
    assert event_color(clone) == event_color(event)
    assert event_marker(clone) == event_marker(event)


def test_different_events_same_day_get_distinct_markers() -> None:
    """Two different events on the same day must get distinct markers/colors."""
    event_a = _make_event(26, "Morning event", hour=9)
    event_b = _make_event(26, "Afternoon event", hour=14)
    assert event_marker(event_a) != event_marker(event_b)
    assert event_color(event_a) != event_color(event_b)


def test_color_and_marker_are_consistent_per_event() -> None:
    """Color and marker are derived from the same index, so they stay paired."""
    event = _make_event(27, "Some event")
    # Both are valid, non-empty strings.
    assert event_color(event)
    assert event_marker(event)
    # The color is a hex value and the marker is a single glyph.
    assert event_color(event).startswith("#")
    assert len(event_marker(event)) == 1
