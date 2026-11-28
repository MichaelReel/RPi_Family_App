### Open Items

1. Create a Google client in `lib/calendar` for getting calendar information.
   - Create `lib/calendar/google_client.py` with a `GoogleCalendarClient` class.
   - The client should fetch the iCal feed from the `GOOGLE_SHARED_CALENDAR` environment variable.
   - Parse the iCal response into a list of events (date, title, description, location, etc.).
   - Handle errors gracefully (network errors, invalid response, missing env var).
   - Add appropriate type hints and docstrings.
2. Add appropriate testing around the Google client.
   - Create `test/lib/calendar/test_google_client.py`.
   - Test successful parsing of a sample iCal response.
   - Test handling of missing `GOOGLE_SHARED_CALENDAR` env var.
   - Test handling of network errors.
   - Test handling of invalid/malformed iCal response.
   - Use `freezegun` for date-dependent tests (base `2026-11-25`).
3. Update the calendar widget to use the shared Google Calendar.
   - Modify `CalendarGridWidget` to highlight days that have events from the shared calendar.
   - Fetch events via `GoogleCalendarClient` and pass them to the grid widget.
   - Update `main.py` to instantiate and pass the client to the calendar widgets.
   - Add tests for the updated grid widget with event markers.
4. Update the upcoming events list to use the shared Google Calendar.
   - Modify `CalendarListWidget` to display upcoming events from the shared calendar instead of hardcoded reminders.
   - Fetch events via `GoogleCalendarClient` and pass them to the list widget.
   - Update `main.py` to pass the client to the list widget.
   - Add tests for the updated list widget with dynamic events.
5. Update documentation.
   - Update `README.md` with the new `GOOGLE_SHARED_CALENDAR` environment variable.
   - Update `CONTRIBUTING.md` with testing guidelines for the Google client.
   - Update `docs/ARCHITECTURE.md` with the new `google_client.py` module.
   - Update `REPOSITORY_GUIDE.md` with the new module and data flow.
