"""Google Calendar iCal feed client (fetch + parse).

`get_calendar_events()` fetches the shared calendar's iCal feed and parses it
into a list of `CalendarEvent` objects. It returns `None` on any failure
(missing env var, network error, parse error) — the same contract as
`lib.metoffice.client.get_human_readable_weather()`.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from logging import Logger, getLogger
from typing import Final

import requests
from icalendar import Calendar
from requests.exceptions import RequestException

from config import CALENDAR_EVENT_WINDOW_DAYS, GOOGLE_SHARED_CALENDAR

_LOGGER: Final[Logger] = getLogger(__name__)
_HTTP_TIMEOUT: Final[int] = 30


@dataclass(frozen=True)
class CalendarEvent:
    """A single calendar event parsed from the iCal feed.

    `date` is derived from `start_time` (`start_time.date()`). It is stored
    separately for convenience so the grid widget can do a simple
    `set[date]` membership check without extracting the date from each event.
    """

    date: date
    title: str
    location: str
    description: str
    start_time: datetime
    end_time: datetime


def get_calendar_events() -> list[CalendarEvent] | None:
    """Fetch and parse the shared Google Calendar iCal feed.

    Returns a list of `CalendarEvent` sorted by `start_time` ascending, or
    `None` on any failure (missing env var, network error, parse error).
    """
    url = GOOGLE_SHARED_CALENDAR
    if not url:
        _LOGGER.warning("GOOGLE_SHARED_CALENDAR is not set; skipping calendar fetch")
        return None

    try:
        response = requests.get(url, timeout=_HTTP_TIMEOUT)
    except RequestException as req_error:
        _LOGGER.error("Exception occurred fetching calendar feed: %s", req_error)
        return None

    if response.status_code != 200:
        _LOGGER.error("HTTP %s fetching calendar feed", response.status_code)
        return None

    try:
        calendar = Calendar.from_ical(response.content)
    except Exception as parse_error:  # icalendar raises a range of parse errors
        _LOGGER.error("Failed to parse iCal feed: %s", parse_error)
        return None

    events = _extract_events(calendar)
    return sorted(events, key=lambda event: event.start_time)


def _extract_events(calendar: Calendar) -> list[CalendarEvent]:
    """Parse VEVENT components into `CalendarEvent` objects within the window."""
    today = date.today()
    window_end = today + timedelta(days=CALENDAR_EVENT_WINDOW_DAYS)

    events: list[CalendarEvent] = []
    for component in calendar.walk("VEVENT"):
        try:
            event = _parse_event(component, today, window_end)
        except Exception as parse_error:
            _LOGGER.warning("Skipping unparseable VEVENT: %s", parse_error)
            continue
        if event is not None:
            events.append(event)
    return events


def _parse_event(
    component: object, today: date, window_end: date
) -> CalendarEvent | None:
    """Convert a single VEVENT component to a `CalendarEvent`, or None if out of window."""
    dtstart = component.get("DTSTART")  # type: ignore[attr-defined]
    if dtstart is None:
        return None

    start_value = dtstart.dt  # type: ignore[union-attr]
    end_value = component.get("DTEND")  # type: ignore[attr-defined]
    end_value = end_value.dt if end_value is not None else start_value  # type: ignore[union-attr]

    start_date = (
        start_value.date() if isinstance(start_value, datetime) else start_value
    )
    if start_date < today or start_date > window_end:
        return None

    # Normalise to datetime for consistent sorting and display.
    start_time = _as_datetime(start_value, start_date)
    end_time = _as_datetime(
        end_value, end_value.date() if isinstance(end_value, datetime) else end_value
    )

    title = str(component.get("SUMMARY") or "")  # type: ignore[attr-defined]
    location = str(component.get("LOCATION") or "")  # type: ignore[attr-defined]
    description = str(component.get("DESCRIPTION") or "")  # type: ignore[attr-defined]

    return CalendarEvent(
        date=start_date,
        title=title,
        location=location,
        description=description,
        start_time=start_time,
        end_time=end_time,
    )


def _as_datetime(value: date | datetime, fallback_date: date) -> datetime:
    """Return `value` as a naive local datetime (midnight for all-day `date` values).

    All-day events are parsed as naive `date`; timed events as offset-aware
    `datetime` (UTC). Normalising everything to naive local time keeps sorting
    and display consistent and avoids comparing naive and aware datetimes.
    """
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            return value.astimezone().replace(tzinfo=None)
        return value
    return datetime.combine(fallback_date, datetime.min.time())
