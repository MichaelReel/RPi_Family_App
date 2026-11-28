# Contributing to RPi Family App

## Testing Guidelines

### Clock Widget

- **File:** `test/lib/clock/test_widget.py`
- **Tests:** 1
- **Description:** Tests the live clock widget functionality.

### Met Office Widgets

- **File:** `test/lib/metoffice/test_widget.py`
- **Tests:** 10
- **Description:** Tests the weather widgets including forecast cards and stats graph.

### Calendar Widgets

- **File:** `test/lib/calendar/widgets/test_calendar_grid.py`
- **Tests:** 10
- **Description:** Tests the calendar grid widget functionality.

- **File:** `test/lib/calendar/widgets/test_calendar_list.py`
- **Tests:** 4
- **Description:** Tests the calendar list widget functionality.

- **File:** `test/lib/calendar/widgets/test_calendar_group.py`
- **Tests:** 3
- **Description:** Tests the calendar group widget functionality.

## Development Workflow

1. **Fork the Repository:** Fork the RPi Family App repository to your GitHub account.
2. **Clone the Repository:** Clone the forked repository to your local machine.
3. **Create a Branch:** Create a new branch for your changes.
4. **Make Changes:** Implement your changes and ensure they adhere to the coding conventions.
5. **Run Tests:** Run the test suite to ensure your changes do not break existing functionality.
6. **Commit Changes:** Commit your changes with a descriptive commit message.
7. **Push Changes:** Push your changes to your forked repository.
8. **Create a Pull Request:** Create a pull request to the main repository.

## Coding Conventions

- Use `Final` type annotations for module-level constants.
- Use `UI_FONT_FAMILY` for fonts.
- Use `freezegun` for date-dependent tests (base `2026-11-25`).
- Use `pytest-qt` (`qtbot`) for widget tests.

## Documentation

- **[REPOSITORY_GUIDE.md](REPOSITORY_GUIDE.md)** — Repository overview, architecture, data flow, module responsibilities, and testing conventions.
- **[AI_GUIDE.md](AI_GUIDE.md)** — Coding conventions, type-hint rules, test patterns, and project-specific rules for AI agents and developers.