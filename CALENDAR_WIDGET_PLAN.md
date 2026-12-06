# Google Calendar Integration Plan

## Overview

Replace the hardcoded `FAMILY_EVENTS` list and the plain calendar grid with a
live view of the family's shared Google Calendar. The app will fetch the
calendar's iCal feed on a refresh interval, parse it into a list of events,
and display:

- **Grid widget** - a coloured dot (●) on each day that has at least one event.
- **List widget** - upcoming events (title, location, description) for the
  next 7 days, replacing the hardcoded reminders.

The data flow mirrors the existing weather pattern exactly: a single shared
`report_source` callable is passed into `CalendarGroupWidget`, which forwards
it to both the grid and list children. A `QTimer` in the group refreshes both
(mirroring `FourDayGridWidget` + `CachedWeatherSource`).

## Key Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Feed format | iCal (ICS) via `GOOGLE_SHARED_CALENDAR` env var | No OAuth needed; Google provides a public iCal URL for shared calendars |
| Parsing library | `icalendar` | Pure-Python, well-maintained, handles VEVENT/VTIMEZONE correctly |
| Caching | `CachedCalendarSource` (mirrors `CachedWeatherSource`) | Consistent pattern; both widgets share one fetch per refresh interval |
| Fallback chain | Fresh cache → stale cache → `FAMILY_EVENTS` | App never shows an empty calendar; degrades gracefully |
| Refresh interval | `CALENDAR_REFRESH_MS` (default 15 min) | Calendar events change less often than weather |
| Event window | Next 7 days from today | Matches the 5-week grid; keeps the list concise |
| Data flow | Shared `report_source` callable into `CalendarGroupWidget` | Mirrors `FourDayGridWidget`/`CachedWeatherSource`; one fetch per refresh |
| Env var read | At call-time (not import-time) | Tests can monkeypatch `config.calendar.GOOGLE_SHARED_CALENDAR` |

## Step 1 - Add `icalendar` dependency and config ✅ DONE

**Files:** `pyproject.toml`, `config/calendar.py` (new), `config/__init__.py`, `config/ui.py`

1. Add `icalendar>=5.0.0` to `[project] dependencies` in `pyproject.toml`.
   - **Note:** `icalendar` is not currently installed (verified:
     `ModuleNotFoundError`). Run `uv add icalendar` (or equivalent) after
     editing `pyproject.toml`.
2. Create `config/calendar.py`:
   - `GOOGLE_SHARED_CALENDAR: Final[str] = os.environ.get("GOOGLE_SHARED_CALENDAR", "")`
   - `CALENDAR_REFRESH_MS: Final[int] = 15 * 60 * 1000`
   - `CALENDAR_EVENT_WINDOW_DAYS: Final[int] = 7`
   - **Note:** `GOOGLE_SHARED_CALENDAR` is read at import-time (same pattern as
     `config.metoffice.METOFFICE_API_KEY`). Tests monkeypatch the module
     attribute (`config.calendar.GOOGLE_SHARED_CALENDAR`) rather than the env
     var, matching how `test_client.py` uses `monkeypatch.setenv` for
     `METOFFICE_API_KEY`.
3. Re-export the three constants from `config/__init__.py` (same pattern as
   `config.metoffice`).
4. Add `CALENDAR_EVENT_DOT_COLOR: Final[str] = "#FFD700"` to `config/ui.py`
   (alongside the existing `CALENDAR_*` constants). This is the colour of the
   event dot rendered on grid cells.

## Step 2 - `GoogleCalendarClient` (fetch + parse) ✅ DONE

**Files:** `lib/calendar/google_client.py` (new), `test/lib/calendar/test_google_client.py` (new)

1. Create `lib/calendar/google_client.py`:
   - `CalendarEvent` dataclass: `date: date`, `title: str`, `location: str`,
     `description: str`, `start_time: datetime`, `end_time: datetime`.
     - **Field relationship:** `date` is derived from `start_time`
       (`start_time.date()`). It is stored separately for convenience so the
       grid widget can do a simple `set[date]` membership check without
       extracting the date from each event.
   - `get_calendar_events() -> list[CalendarEvent] | None`
     - Returns `None` on any failure (missing env var, network error, parse
       error) - same contract as `get_human_readable_weather()`.
     - Reads `GOOGLE_SHARED_CALENDAR` from `config.calendar` at call-time.
     - `requests.get(url, timeout=30)`; log and return `None` on
       `RequestException` or non-200 status.
     - Parse with `icalendar.Calendar.from_ical(response.content)`.
     - Iterate `VEVENT` components; skip all-day events that fall outside the
       `CALENDAR_EVENT_WINDOW_DAYS` window; convert `DTSTART`/`DTEND` to
       local `datetime`/`date`.
     - Sort by `start_time` ascending.
2. Create `test/lib/calendar/test_google_client.py`:
   - `test_parses_valid_ical_feed` - inline ICS string with 2 events; assert
     titles, dates, locations.
   - `test_missing_env_var_returns_none` - monkeypatch
     `config.calendar.GOOGLE_SHARED_CALENDAR` to `""`.
   - `test_network_error_returns_none` - monkeypatch `requests.get` to raise
     `RequestException`.
   - `test_non_200_returns_none` - monkeypatch response status to 500.
   - `test_malformed_ical_returns_none` - feed body that is not valid ICS.
   - `test_filters_events_outside_window` - event 10 days out is excluded.
   - Use `freezegun` (base `2026-11-25`) for all date-dependent tests.

## Step 3 - `CachedCalendarSource` (TTL cache) ✅ DONE

**Files:** `lib/calendar/calendar_source.py` (new), `test/lib/calendar/test_calendar_source.py` (new)

Mirrors `lib/metoffice/weather_source.py` (`CachedWeatherSource`) exactly.

1. Create `lib/calendar/calendar_source.py`:
   - `CachedCalendarSource` class:
     - `__init__(self, ttl_ms: int = CALENDAR_REFRESH_MS) -> None`
     - `get_events() -> list[CalendarEvent] | None`
       - First call: fetch via `get_calendar_events()`, cache the result,
         record `_fetched_at`.
       - Subsequent calls within TTL: return cached list (same object).
       - After TTL expires: re-fetch.
       - If fetch returns `None` (failure) and a cached list exists: return
         the stale cache.
       - If fetch returns `None` and no cache exists: return `None`.
     - `clear_cache() -> None` - invalidate so the next call re-fetches.
   - **Fallback chain:** The source returns `list[CalendarEvent] | None`.
     The `FAMILY_EVENTS` fallback is handled by the **list widget** (Step 5),
     not the source. This keeps the source's contract identical to
     `CachedWeatherSource` (which returns `None` on total failure).
2. Create `test/lib/calendar/test_calendar_source.py` (mirrors
   `test/lib/metoffice/test_weather_source.py`):
   - `test_first_call_fetches_and_caches`
   - `test_second_call_within_ttl_does_not_refetch`
   - `test_stale_cache_refetches`
   - `test_fetch_failure_returns_stale_cache`
   - `test_fetch_failure_no_cache_returns_none`
   - `test_clear_cache_forces_refetch`
   - `test_ttl_defaults_to_calendar_refresh_ms`
   - Patch `lib.calendar.calendar_source.get_calendar_events` (same pattern as
     patching `lib.metoffice.weather_source.get_human_readable_weather`).

## Step 4 - Wire the grid widget to show event dots ✅ DONE

**Files:** `lib/calendar/widgets/calendar_grid.py`, `test/lib/calendar/widgets/test_calendar_grid.py`

1. Modify `CalendarGridWidget.__init__`:
   - Add optional `report_source: Callable[[], list[CalendarEvent] | None] | None = None`
     parameter.
   - Store as `self._report_source`.
   - Add `self._event_dates: set[date] = set()` to track which days have events.
   - After building cells, call `self._refresh_event_dots()` to populate dots
     from the initial fetch.
2. Add `_refresh_event_dots() -> None`:
   - Call `self._report_source()` (if not None); on exception, log and return.
   - If result is `None`, clear `self._event_dates` and remove all dots.
   - Otherwise, build `self._event_dates = {event.date for event in events}`.
   - For each cell, if the cell's date is in `self._event_dates`, append a
     `●` (using `CALENDAR_EVENT_DOT_COLOR`) to the cell's text; otherwise
     ensure no dot is present.
3. Add a `refresh() -> None` public method that calls `_refresh_event_dots()`
   (called by the group widget's timer).
4. Update `test_calendar_grid.py`:
   - Existing tests (grid structure, colours, month labels) remain valid  - 
     they construct `CalendarGridWidget(today=...)` without a source, which
     still works (`report_source` defaults to `None`).
   - Add `test_grid_shows_dot_on_event_days` - pass a mock source returning
     events on specific dates; assert those cells contain `●`.
   - Add `test_grid_no_dot_on_non_event_days` - assert other cells do not
     contain `●`.
   - Add `test_grid_refresh_updates_dots` - call `refresh()` after changing
     the mock source's return value; assert dots update.

## Step 5 - Wire the list widget to show live events ✅ DONE

**Files:** `lib/calendar/widgets/calendar_list.py`, `test/lib/calendar/widgets/test_calendar_list.py`

1. Modify `CalendarListWidget.__init__`:
   - Add optional `report_source: Callable[[], list[CalendarEvent] | None] | None = None`
     parameter.
   - Keep the existing `events: list[FamilyEvent] | None = None` parameter for
     backward compatibility (used by tests and as the fallback).
   - Store `self._report_source`.
   - If `report_source` is provided, the initial render uses
     `report_source()` (falling back to `FAMILY_EVENTS` if it returns `None`).
   - If `report_source` is `None`, use `events` or `FAMILY_EVENTS` (existing
     behaviour).
2. Add `_refresh_events() -> None`:
   - If `self._report_source` is None, do nothing.
   - Call `self._report_source()`; on exception, log and return.
   - If result is `None` or empty, fall back to `FAMILY_EVENTS`.
   - Otherwise, rebuild the labels from the live `CalendarEvent` list:
     each label shows `title`, `location` (if non-empty), and `description`
     (if non-empty), formatted as `DD/MM/YYYY - Title (Location)`.
3. Add a `refresh() -> None` public method that calls `_refresh_events()`.
4. Update `test_calendar_list.py`:
   - Existing tests remain valid (they construct without a source).
   - Add `test_list_renders_live_events` - pass a mock source returning
     `CalendarEvent` objects; assert labels show title/location/description.
   - Add `test_list_falls_back_to_family_events_on_none` - mock source
     returns `None`; assert `FAMILY_EVENTS` are shown.
   - Add `test_list_refresh_updates_events` - call `refresh()` after changing
     the mock source's return value; assert labels update.

## Step 6 - Wire `CalendarGroupWidget` with shared source + timer ✅ DONE

**Files:** `lib/calendar/widgets/calendar_group.py`, `test/lib/calendar/widgets/test_calendar_group.py`

1. Modify `CalendarGroupWidget.__init__`:
   - Add `report_source: Callable[[], list[CalendarEvent] | None] | None = None`
     parameter.
   - Pass `report_source` to both `CalendarGridWidget` and
     `CalendarListWidget`.
   - If `report_source` is not None, start a `QTimer` (mirroring
     `FourDayGridWidget._start_refresh_timer`):
     - `self._refresh_timer = QTimer(self)`
     - `self._refresh_timer.timeout.connect(self._refresh_children)`
     - `self._refresh_timer.start(CALENDAR_REFRESH_MS)`
2. Add `_refresh_children() -> None`:
   - Call `self._grid_widget.refresh()` and `self._list_widget.refresh()`.
3. Update `test_calendar_group.py`:
   - Existing tests remain valid (they construct without a source).
   - Add `test_group_passes_source_to_children` - pass a mock source; assert
     both children received it.
   - Add `test_group_starts_timer_when_source_provided` - assert
     `_refresh_timer` exists and is active when a source is passed.
   - Add `test_group_no_timer_without_source` - assert no timer when source
     is None.

## Step 7 - Update `main.py` ✅ DONE

**Files:** `main.py`

1. Import `CachedCalendarSource` from `lib.calendar.calendar_source`.
2. In the calendar branch of `_build_view()`:
   - Create `calendar_source = CachedCalendarSource()`.
   - Pass `calendar_source.get_events` as `report_source` to
     `CalendarGroupWidget`.
   - Keep the existing `bg_color` parameter.

## Step 8 - Validation checklist ✅ DONE

1. Run `uv add icalendar` (or `pip install icalendar`) to install the new
   dependency.
2. Run the full test suite: `pytest test/ -v` - all existing tests must pass,
   and all new tests must pass.
3. Run `mypy` on the new/modified files to confirm type correctness.
4. Run `ruff check` and `ruff format --check` on the new/modified files.
5. Manual smoke test: set `GOOGLE_SHARED_CALENDAR` to a real shared calendar
   URL, run the app, and verify:
   - Grid shows dots on days with events.
   - List shows upcoming events with title/location/description.
   - Killing the network (or setting an invalid URL) still shows
     `FAMILY_EVENTS` in the list and no dots in the grid (graceful fallback).

## Gaps addressed

| # | Gap | Closed by |
|---|---|---|
| 1 | `CachedCalendarSource` promised but never built | Step 3 |
| 2 | Grid widget never modified to show event dots | Step 4 |
| 3 | List widget never modified to show live events | Step 5 |
| 4 | `CalendarGroupWidget` never wired to a source | Step 6 |
| 5 | `main.py` never updated to create/pass a source | Step 7 |
| 6 | `FAMILY_EVENTS` fallback chain never implemented | Steps 3 + 5 |
| 7 | No refresh timer on calendar widgets | Step 6 |
| 8 | No `CALENDAR_EVENT_DOT_COLOR` styling constant | Step 1 |
| 9 | Existing widget tests will break; no `test_calendar_source.py` | Steps 3-6 + 8 |
| 10 | `CalendarEvent` `date` vs `start_time` ambiguity | Step 2 |
