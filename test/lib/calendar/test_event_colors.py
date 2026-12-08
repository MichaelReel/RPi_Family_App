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


def test_recurring_event_occurrences_share_same_glyph() -> None:
    """All occurrences of the same recurring event must share the same color and marker."""
    series_id = "2026-11-20 09:00:00|Daily standup"
    event_a = CalendarEvent(
        date=date(2026, 11, 22),
        title="Daily standup",
        location="Room 1",
        description="Standup",
        start_time=datetime(2026, 11, 22, 9, 0),
        end_time=datetime(2026, 11, 22, 10, 0),
        series_id=series_id,
    )
    event_b = CalendarEvent(
        date=date(2026, 11, 23),
        title="Daily standup",
        location="Room 1",
        description="Standup",
        start_time=datetime(2026, 11, 23, 9, 0),
        end_time=datetime(2026, 11, 23, 10, 0),
        series_id=series_id,
    )
    event_c = CalendarEvent(
        date=date(2026, 11, 24),
        title="Daily standup",
        location="Room 1",
        description="Standup",
        start_time=datetime(2026, 11, 24, 9, 0),
        end_time=datetime(2026, 11, 24, 10, 0),
        series_id=series_id,
    )
    # All occurrences share the same color and marker.
    assert event_color(event_a) == event_color(event_b) == event_color(event_c)
    assert event_marker(event_a) == event_marker(event_b) == event_marker(event_c)


def test_different_recurring_series_get_distinct_glyphs() -> None:
    """Two different recurring series must get distinct colors and markers."""
    event_a = CalendarEvent(
        date=date(2026, 11, 22),
        title="Daily standup",
        location="Room 1",
        description="Standup",
        start_time=datetime(2026, 11, 22, 9, 0),
        end_time=datetime(2026, 11, 22, 10, 0),
        series_id="2026-11-20 09:00:00|Daily standup",
    )
    event_b = CalendarEvent(
        date=date(2026, 11, 22),
        title="Weekly review",
        location="Room 2",
        description="Review",
        start_time=datetime(2026, 11, 22, 14, 0),
        end_time=datetime(2026, 11, 22, 15, 0),
        series_id="2026-11-16 14:00:00|Weekly review",
    )
    assert event_color(event_a) != event_color(event_b)
    assert event_marker(event_a) != event_marker(event_b)
