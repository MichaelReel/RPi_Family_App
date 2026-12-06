# Calendar: Dynamic "Today" Highlight + Per-Month List Backgrounds + Distinct Event Markers

## Goal
Fix the calendar widget to dynamically update the "today" highlight and implement
per-month background colors for event list items with distinct per-event marker icons.

## Context
- The app uses the public Google iCal feed, which carries **no per-event color data**.
  Distinct per-event markers therefore must be generated **locally** (deterministically
  from the event identity), not fetched.
- The calendar is split across:
  - `lib/calendar/widgets/calendar_grid.py` - `CalendarGridWidget` (5x7 month grid).
  - `lib/calendar/widgets/calendar_list.py` - `CalendarListWidget` (event list).
  - `lib/calendar/widgets/calendar_group.py` - `CalendarGroupWidget` (composes both,
    forwards one `report_source`, drives a refresh timer).
- Color palette lives in `config/ui.py` (`CALENDAR_MONTH_COLORS`,
  `CALENDAR_WEEKEND_COLOR`, `CALENDAR_TODAY_BORDER_COLOR`, `CALENDAR_EVENT_DOT_COLOR`).
- `CalendarEvent` (`lib/calendar/google_client.py`) has `date`, `title`, `location`,
  `start_time`, `end_time` - no color field.

## "Today" Highlight - Status
The "today" highlight is **already dynamic**: `CalendarGridWidget.refresh_today()`
re-evaluates `date.today()` and rebuilds the grid when the date changes (including
advancing the week when crossing a week boundary). `CalendarGroupWidget` calls
`refresh_today()` on every refresh-tick. Existing tests
(`test_refresh_today_*`) cover this. **No change required** - verified, not re-implemented.

## Implementation Plan

### 1. New module `lib/calendar/event_colors.py`
Single source of truth so the grid dot and the list marker for a given event always match:
- `_identity(event) -> int`: `hash((event.date, event.title, event.start_time))`  - 
  stable per event, distinct across events (even on the same day).
- `event_color(event) -> str`: `_identity % len(palette)` → one of 12 high-contrast hex
  colors (coral, teal, yellow, green, blue, orange, purple, pink, mint, amber, sky, tan)
  chosen to read well on the dark month backgrounds.
- `event_marker(event) -> str`: same index → one of 12 distinct glyphs
  (`● ◆ ▲ ■ ★ ✚ ◐ ◈ ✦ ⬢ ◉ ✿`).

### 2. `lib/calendar/widgets/calendar_grid.py` - distinct per-event markers
- `_refresh_event_dots`: build a `date -> list[CalendarEvent]` map (replaces the current
  `set[date]`).
- `_apply_dot(cell, events)`: render one colored marker per event as rich-text spans  - 
  `<span style="color:#FF6B6B">●</span> <span style="color:#4ECDC4">◆</span>` - so a day
  with 3 events shows 3 distinct colored markers.
- Keep the `event_dates` property (tests depend on it).
- Drop the now-unused `CALENDAR_EVENT_DOT_COLOR` import.

### 3. `lib/calendar/widgets/calendar_list.py` - month-colored rows + matching marker
- `_render_live_events` / `_add_label`: each live-event row gets
  `background-color: CALENDAR_MONTH_COLORS[event.date.month]` (the month the event falls
  in - matches its grid cell).
- Each row gets a leading marker glyph colored via `event_color(event)` - the **same
  glyph and color** as the grid dot for that event.
- Fallback `FAMILY_EVENTS` rows keep their current neutral styling (no live event to
  derive a color from).

### 4. Tests
- **Grid** (`test/lib/calendar/widgets/test_calendar_grid.py`): update the dot tests - a
  day with N events now shows N distinct colored markers; assert the marker glyph and
  `event_color` appear in the cell's rich text.
- **List** (`test/lib/calendar/widgets/test_calendar_list.py`): add tests that
  (a) each live-event row's background equals `CALENDAR_MONTH_COLORS[event.date.month]`,
  and (b) the row's marker glyph + color match `event_marker`/`event_color` for that event.
- **New** (`test/lib/calendar/test_event_colors.py`): unit tests that the same event
  always yields the same color/marker, and that two different events on the same day
  yield different ones.

### 5. Verification
- Run the full calendar suite:
  `QT_QPA_PLATFORM=offscreen uv run pytest test/lib/calendar/ -q` (baseline: 48 passing).
- Run `uv run ruff check .` and `uv run mypy lib test` to keep lint/typecheck green.

## Notes / Tradeoffs
- **Deterministic, not random:** colors are derived from a hash of the event identity,
  so they're stable across refreshes and identical between the grid and list without any
  shared state or wiring changes. The downside is the assignment isn't "pretty" (two
  events could land on similar hues), but with 12 slots and a 30-day window collisions
  are rare and the distinct glyph disambiguates.
- **No API change:** `CalendarEvent` is untouched; no new dependencies; the iCal feed
  stays the source.
- **Fallback list unchanged:** `FAMILY_EVENTS` has no real date object to derive a
  month/color from, so those rows stay neutral.
