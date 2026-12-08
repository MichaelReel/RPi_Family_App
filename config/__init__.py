"""Application configuration package.

Re-exports the Met Office API config (``config.metoffice``), the Google
Calendar config (``config.calendar``) and the UI styling config
(``config.ui``) so existing ``from config import X`` imports keep working
everywhere (client, weather_source, tests, demos).
"""

from config.calendar import (
    CALENDAR_EVENT_WINDOW_DAYS,
    CALENDAR_EVENT_WINDOW_DAYS_BACK,
    CALENDAR_REFRESH_MS,
    GOOGLE_SHARED_CALENDAR,
)
from config.metoffice import (
    MET_DAILY_URL,
    MET_HEADERS,
    MET_HOURLY_URL,
    MET_PARAMS,
    MET_REFRESH_MS,
    MET_THREE_HOURLY_URL,
    WEATHER_SWAP_MS,
)

__all__ = [
    "CALENDAR_EVENT_WINDOW_DAYS",
    "CALENDAR_EVENT_WINDOW_DAYS_BACK",
    "CALENDAR_REFRESH_MS",
    "GOOGLE_SHARED_CALENDAR",
    "MET_DAILY_URL",
    "MET_HOURLY_URL",
    "MET_HEADERS",
    "MET_PARAMS",
    "MET_REFRESH_MS",
    "MET_THREE_HOURLY_URL",
    "WEATHER_SWAP_MS",
]
