import os
from typing import Final

# Google shared calendar iCal feed URL (public, no OAuth required).
# Read at import-time (same pattern as config.metoffice.METOFFICE_API_KEY);
# tests monkeypatch the module attribute rather than the env var.
GOOGLE_SHARED_CALENDAR: Final[str] = os.environ.get("GOOGLE_SHARED_CALENDAR", "")

# How often the calendar feed is re-fetched (ms). Calendar events change
# less often than weather, so this is shorter than the weather refresh.
CALENDAR_REFRESH_MS: Final[int] = 15 * 60 * 1000

# Number of days ahead (from today) that events are shown in the list widget.
# The grid displays a 35-day span starting up to 6 days before today, so the
# forward window must reach 28 days ahead to cover the last visible cell.
CALENDAR_EVENT_WINDOW_DAYS: Final[int] = 28

# Number of days behind (before today) that events are shown. The grid starts
# on the Sunday of the current week, which is up to 6 days before today, so
# events in that range must be fetched to populate the leading cells.
CALENDAR_EVENT_WINDOW_DAYS_BACK: Final[int] = 6
