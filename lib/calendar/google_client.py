"""Google Calendar iCal feed client (fetch + parse).

`get_calendar_events()` fetches the shared calendar's iCal feed and parses it
into a list of `CalendarEvent` objects. It returns `None` on any failure
(missing env var, network error, parse error) - the same contract as
`lib.metoffice.client.get_human_readable_weather()`.
"""

import calendar as _calendar_module
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from logging import Logger, getLogger
from typing import Final

import requests
from icalendar import Calendar
from icalendar.prop import vRecur
from requests.exceptions import RequestException

from config import (
    GOOGLE_SHARED_CALENDAR,
)

_LOGGER: Final[Logger] = getLogger(__name__)
_HTTP_TIMEOUT: Final[int] = 30


@dataclass(frozen=True)
class CalendarEvent:
    """A single calendar event parsed from the iCal feed.

    `date` is derived from `start_time` (`start_time.date()`). It is stored
    separately for convenience so the grid widget can do a simple
    `set[date]` membership check without extracting the date from each event.

    `series_id` is a stable identifier for the recurring series this event
    belongs to (the original DTSTART + title). It is `None` for non-recurring
    events. All occurrences of the same recurring event share the same
    `series_id`, which lets the UI assign them a consistent color and marker.
    """

    date: date
    title: str
    location: str
    description: str
    start_time: datetime
    end_time: datetime
    series_id: str | None = None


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
    except Exception as fetch_error:  # DNS/socket errors may escape RequestException
        _LOGGER.error("Exception occurred fetching calendar feed: %s", fetch_error)
        return None

    if response.status_code != 200:
        _LOGGER.error("HTTP %s fetching calendar feed", response.status_code)
        return None

    try:
        calendar = Calendar.from_ical(response.content)
    except Exception as parse_error:  # icalendar raises a range of parse errors
        _LOGGER.error("Failed to parse iCal feed: %s", parse_error)
        return None

    try:
        events = _extract_events(calendar)
    except Exception as extract_error:  # RRULE or unexpected iCal structures may throw
        _LOGGER.error("Failed to extract events from calendar: %s", extract_error)
        return None

    return sorted(events, key=lambda event: event.start_time)


def _extract_events(calendar: Calendar) -> list[CalendarEvent]:
    """Parse VEVENT components into `CalendarEvent` objects within the window.

    The window matches the grid's visible range: 35 days starting from the
    Sunday of the current week. Recurring events are expanded using their
    RRULE so that all occurrences falling within the window are returned.
    """
    today = date.today()
    # Grid starts on the Sunday of the current week and spans 35 days.
    window_start = today - timedelta(days=today.weekday() + 1)
    window_end = window_start + timedelta(days=34)

    events: list[CalendarEvent] = []
    for component in calendar.walk("VEVENT"):
        try:
            event_list = _parse_event(component, window_start, window_end)
        except Exception as parse_error:
            _LOGGER.warning("Skipping unparseable VEVENT: %s", parse_error)
            continue
        events.extend(event_list)
    return events


def _parse_event(
    component: object, window_start: date, window_end: date
) -> list[CalendarEvent]:
    """Convert a single VEVENT component to a list of `CalendarEvent` objects.

    Non-recurring events return a list with at most one event (empty if out of
    window). Recurring events are expanded using their RRULE, returning one
    `CalendarEvent` per occurrence that falls within the window.
    """
    dtstart = component.get("DTSTART")  # type: ignore[attr-defined]
    if dtstart is None:
        return []

    start_value = dtstart.dt  # type: ignore[union-attr]
    end_value = component.get("DTEND")  # type: ignore[attr-defined]
    end_value = end_value.dt if end_value is not None else start_value  # type: ignore[union-attr]

    title = str(component.get("SUMMARY") or "")  # type: ignore[attr-defined]
    location = str(component.get("LOCATION") or "")  # type: ignore[attr-defined]
    description = str(component.get("DESCRIPTION") or "")  # type: ignore[attr-defined]

    # Check for recurrence rule.
    rrule = component.get("RRULE")  # type: ignore[attr-defined]
    if rrule is None:
        # Non-recurring event: check if it falls within the window.
        start_date = (
            start_value.date() if isinstance(start_value, datetime) else start_value
        )
        if start_date < window_start or start_date > window_end:
            return []
        start_time = _as_datetime(start_value, start_date)
        end_time = _as_datetime(
            end_value, end_value.date() if isinstance(end_value, datetime) else end_value
        )
        return [
            CalendarEvent(
                date=start_date,
                title=title,
                location=location,
                description=description,
                start_time=start_time,
                end_time=end_time,
            )
        ]

    # Recurring event: expand using RRULE.
    return _expand_recurrence(
        start_value, end_value, rrule, window_start, window_end, title, location, description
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


def _expand_recurrence(
    start_value: date | datetime,
    end_value: date | datetime,
    rrule: vRecur,
    window_start: date,
    window_end: date,
    title: str,
    location: str,
    description: str,
) -> list[CalendarEvent]:
    """Expand a recurring event's RRULE into individual occurrences within the window.

    Supports DAILY, WEEKLY, and MONTHLY frequencies. Each occurrence preserves
    the original time-of-day and is returned as a `CalendarEvent` if it falls
    within the window.

    Handles:
    - FREQ=DAILY with INTERVAL
    - FREQ=WEEKLY with INTERVAL and BYDAY
    - FREQ=MONTHLY with INTERVAL and BYMONTHDAY
    - COUNT and UNTIL limits
    """
    # Determine the base date and time.
    base_date = start_value.date() if isinstance(start_value, datetime) else start_value
    base_time = start_value.time() if isinstance(start_value, datetime) else datetime.min.time()

    # Determine the end date (from DTEND or DTSTART + duration).
    if isinstance(end_value, datetime):
        end_time = end_value.time()
    else:
        end_time = datetime.min.time()

    # Parse the RRULE.
    freq = rrule.get("FREQ")
    # icalendar returns lists for RRULE values, so extract the first element.
    if isinstance(freq, (list, tuple)):
        freq = freq[0] if freq else None
    interval = rrule.get("INTERVAL", 1)
    if isinstance(interval, (list, tuple)):
        interval = interval[0] if interval else 1
    interval = int(interval)
    count = rrule.get("COUNT")
    if isinstance(count, (list, tuple)):
        count = count[0] if count else None
    until = rrule.get("UNTIL")
    byday = rrule.get("BYDAY")
    bymonthday = rrule.get("BYMONTHDAY")

    # Determine the maximum number of occurrences to generate.
    max_occurrences = 1000  # Safety limit to prevent infinite loops
    if count is not None:
        max_occurrences = min(int(count), max_occurrences)

    # Parse UNTIL date if present.
    until_date: date | None = None
    if until is not None:
        # icalendar returns UNTIL as a list containing a datetime.
        if isinstance(until, (list, tuple)):
            until = until[0] if until else None
        if until is not None:
            if isinstance(until, datetime):
                until_date = until.date()
            elif isinstance(until, date):
                until_date = until
            else:
                # UNTIL might be a string like "20261231T000000Z"
                try:
                    until_str = str(until).replace("Z", "")
                    until_dt = datetime.fromisoformat(until_str)
                    until_date = until_dt.date()
                except (ValueError, AttributeError):
                    pass

    # Generate occurrences.
    events: list[CalendarEvent] = []
    current_date = base_date
    occurrence_count = 0

    # Stable identifier for this recurring series: original DTSTART + title.
    # All occurrences share this so the UI can assign a consistent glyph.
    series_id = f"{start_value}|{title}"

    while occurrence_count < max_occurrences:
        # Check if we've gone past the window end or until date (no need to continue).
        if current_date > window_end:
            break
        if until_date is not None and current_date > until_date:
            break

        # Check if current_date is within the window.
        if current_date >= window_start and current_date <= window_end:
            start_dt = datetime.combine(current_date, base_time)
            end_dt = datetime.combine(current_date, end_time)
            events.append(
                CalendarEvent(
                    date=current_date,
                    title=title,
                    location=location,
                    description=description,
                    start_time=start_dt,
                    end_time=end_dt,
                    series_id=series_id,
                )
            )

        # Advance to the next occurrence based on frequency.
        if freq == "DAILY":
            current_date += timedelta(days=interval)
        elif freq == "WEEKLY":
            current_date = _next_weekly_occurrence(current_date, interval, byday, base_date)
        elif freq == "MONTHLY":
            current_date = _next_monthly_occurrence(current_date, interval, bymonthday, base_date)
        else:
            # Unsupported frequency; stop expanding.
            break

        occurrence_count += 1

    return events


def _add_months(d: date, months: int) -> date:
    """Add a number of months to a date, handling month overflow."""
    month = d.month - 1 + months
    year = d.year + month // 12
    month = month % 12 + 1
    # Clamp the day to the last day of the new month.
    last_day = _calendar_module.monthrange(year, month)[1]
    day = min(d.day, last_day)
    return date(year, month, day)


def _next_weekly_occurrence(
    current_date: date, interval: int, byday: object, base_date: date
) -> date:
    """Calculate the next weekly occurrence, honouring BYDAY if present."""
    if byday is None:
        # No BYDAY: just advance by interval weeks.
        return current_date + timedelta(weeks=interval)

    # BYDAY is a list of day abbreviations like ["MO", "TU", "WE", "TH", "FR", "SA", "SU"].
    # Parse the target days of the week.
    day_map = {
        "MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6,
    }

    # byday might be a list or a single value.
    if isinstance(byday, (list, tuple)):
        target_days = [day_map.get(str(day).upper()) for day in byday]
        target_days = [d for d in target_days if d is not None]
    else:
        target_days = [day_map.get(str(byday).upper())]
        target_days = [d for d in target_days if d is not None]

    if not target_days:
        # No valid BYDAY; fall back to simple weekly advance.
        return current_date + timedelta(weeks=interval)

    # The minimum advance is interval weeks.
    min_advance = current_date + timedelta(weeks=interval)
    
    # Find the next date that matches one of the target days AND is at least min_advance.
    # Search up to 7 * interval days ahead to be safe.
    for offset in range(1, 7 * interval + 1):
        candidate = current_date + timedelta(days=offset)
        if candidate >= min_advance and candidate.weekday() in target_days:
            return candidate

    # Fallback: advance by interval weeks.
    return min_advance


def _next_monthly_occurrence(
    current_date: date, interval: int, bymonthday: object, base_date: date
) -> date:
    """Calculate the next monthly occurrence, honouring BYMONTHDAY if present."""
    if bymonthday is None:
        # No BYMONTHDAY: just advance by interval months.
        return _add_months(current_date, interval)

    # BYMONTHDAY is a list of day numbers like [1, 15] or a single number.
    if isinstance(bymonthday, (list, tuple)):
        target_days = [int(day) for day in bymonthday]  # type: ignore[call-overload]
    else:
        target_days = [int(bymonthday)]  # type: ignore[call-overload]

    # Filter to valid day numbers (1-31).
    target_days = [d for d in target_days if 1 <= d <= 31]

    if not target_days:
        # No valid BYMONTHDAY; fall back to simple monthly advance.
        return _add_months(current_date, interval)

    # Find the next date that matches one of the target days.
    # Search up to interval months ahead.
    for month_offset in range(1, interval + 1):
        candidate_month_date = _add_months(current_date, month_offset)
        for target_day in target_days:
            # Check if the target day exists in this month.
            last_day = _calendar_module.monthrange(candidate_month_date.year, candidate_month_date.month)[1]
            if target_day <= last_day:
                candidate = date(candidate_month_date.year, candidate_month_date.month, target_day)
                if candidate > current_date:
                    return candidate

    # Fallback: advance by interval months.
    return _add_months(current_date, interval)
