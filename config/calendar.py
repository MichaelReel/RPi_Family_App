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
CALENDAR_EVENT_WINDOW_DAYS: Final[int] = 7
