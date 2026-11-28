# RPi Family App Architecture

## Overview

The RPi Family App is a full-screen PyQt6 application designed for a Raspberry Pi with a touch-screen display. It provides a live clock, weather information, and a calendar with family events.

## Modules

### Clock Module

- **File:** `lib/clock/__init__.py`
- **Description:** Package marker for the clock module.

- **File:** `lib/clock/widgets.py`
- **Description:** Contains the `ClockWidget` class, which displays a live clock with hours, minutes, and seconds.

### Met Office Module

- **File:** `lib/metoffice/__init__.py`
- **Description:** Package marker for the Met Office module.

- **File:** `lib/metoffice/widgets.py`
- **Description:** Contains the `ForecastWidget` and `StatsGraphWidget` classes, which display weather information sourced from the UK Met Office DataHub API.

### Calendar Module

- **File:** `lib/calendar/__init__.py`
- **Description:** Package marker for the calendar module.

- **File:** `lib/calendar/widgets/calendar_grid.py`
- **Description:** Contains the `CalendarGridWidget` class, which displays a 7×5 calendar grid starting on Sunday.

- **File:** `lib/calendar/widgets/calendar_list.py`
- **Description:** Contains the `CalendarListWidget` class, which displays a static, hardcoded list of family events/reminders.

- **File:** `lib/calendar/widgets/calendar_group.py`
- **Description:** Contains the `CalendarGroupWidget` class, which groups the `CalendarGridWidget` and `CalendarListWidget` vertically in a `QVBoxLayout`.

## Main Application

- **File:** `main.py`
- **Description:** The main application file that initializes and runs the RPi Family App. It imports and builds the `ClockWidget`, `ForecastWidget`, `StatsGraphWidget`, and `CalendarGroupWidget`, and adds them to the `SwappingContainerWidget` pages list.

## Configuration

The app reads its settings from environment variables defined in the `config/` directory. The main configuration file is `config/ui.py`, which contains constants for calendar colors, styles, and other UI elements.

## Testing

The application includes a comprehensive test suite using `pytest` and `pytest-qt`. Tests are located in the `test/` directory and cover various aspects of the application, including widget functionality and date-dependent tests using `freezegun`.