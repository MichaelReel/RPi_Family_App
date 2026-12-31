# Battery Indicator Widget - Implementation Plan

## Goal
Add a small battery indicator widget beside the clock that shows:
- Battery charge level (percentage + visual bar/icon)
- AC power connection status
- Whether the battery is currently charging

If no UPS is detected, the widget hides itself entirely.

## Hardware Reference
- **UPS:** X120x (or compatible) for Raspberry Pi
- **Battery capacity:** I2C bus 1, device `0x36`, register 4 (capacity %)
- **AC power state:** GPIO pin 16 - low (pressed) = AC connected, high = on battery
- **Dependencies to add:** `smbus2`, `gpiozero`

---

## Tasks

### T1: Add hardware dependencies
- [x] Add `smbus2>=0.4.0` and `gpiozero>=2.0` to `pyproject.toml` dependencies
- [x] Run `uv sync` to install
- **Commit:** "T1: add smbus2 and gpiozero dependencies"

---

### T2: Create UPS battery reader module (`lib/ups/battery_reader.py`)
- [x] Create `lib/ups/__init__.py` (empty package init)
- [x] Create `lib/ups/widgets/__init__.py` (empty package init)
- [x] Create `lib/ups/battery_reader.py`:
  - `BatteryStatus` dataclass with fields: `capacity_pct: float`, `ac_connected: bool`, `charging: bool`
  - `UPSReader` class with:
    - `__init__(self, bus_number: int = 1, i2c_address: int = 0x36, ac_gpio_pin: int = 16)`
    - `is_available() -> bool` - probes I2C device; returns False if not present
    - `read_status() -> BatteryStatus | None` - reads capacity and GPIO state; returns None on failure
  - Uses `smbus2.SMBus` for I2C reads (capacity from register 4, byte-swapped)
  - Uses `gpiozero.InputDevice` for GPIO pin 16
  - Gracefully handles I2C/GPIO errors (returns None rather than crashing)
- [x] Type annotations on every function (per AI_GUIDE.md)
- **Commit:** "T2: create UPS battery reader module"

---

### T3: Create battery indicator widget (`lib/ups/widgets/battery_indicator.py`)
- [x] Create `BatteryIndicatorWidget(QWidget)`:
  - Accepts an optional `reader: UPSReader | None` (dependency injection for testing)
  - Uses a QTimer to poll the reader every 10 seconds
  - On first poll, if reader returns None or raises, calls `self.hide()` permanently
  - If available, shows:
    - A custom-painted battery icon (draws rounded rectangle outline + fill bar)
    - Battery percentage text below the icon
    - AC/charging indicator: a small lightning bolt symbol (drawn) or "AC" label when on mains power
  - Colour scheme matches app palette:
    - Green fill (>50%): `#00CC44`
    - Yellow fill (25-50%): `#FFD700`
    - Red fill (<25%): `#FF4444`
    - Text colour: `APP_TEXT_COLOR` (`#0000aa`) or white on dark bg
  - Widget is compact (~80px wide, auto height)
  - Uses `QPainter` for the battery graphic (no external image assets needed)
- [x] Type annotations on every function
- **Commit:** "T3: create BatteryIndicatorWidget"

---

### T4: Integrate into main layout
- [x] Modify `main.py`:
  - Import `BatteryIndicatorWidget` and `UPSReader`
  - Wrap clock + battery widget in a horizontal `QHBoxLayout` (clock on left, battery on right)
  - Add this row to `_main_layout` instead of just the clock alone
  - Battery reader instantiated once at startup; passed to widget via DI
- [x] Ensure the weather swapping container still fills remaining vertical space
- **Commit:** "T4: integrate battery indicator into main layout"

---

### T5: Add tests (`test/lib/ups/test_battery_reader.py`, `test/lib/ups/widgets/test_battery_indicator.py`)
- [x] `test_battery_reader.py`:
  - Test `is_available()` returns False when I2C probe fails (mock smbus2)
  - Test `read_status()` returns correct BatteryStatus with mocked I2C + GPIO
  - Test graceful failure (returns None on IOError)
- [x] `test_battery_indicator.py`:
  - Test widget hides itself when reader unavailable (mock returns None)
  - Test widget shows battery icon with correct fill level for given capacity
  - Test colour changes at 50% and 25% thresholds
  - Test AC indicator visibility
- [x] Uses `pytest-qt` (`qtbot`) per project conventions
- **Commit:** "T5: add UPS battery reader and widget tests"

---

### T6: Update documentation
- [ ] Update `REPOSITORY_GUIDE.md` to document the new `lib/ups/` module
- [ ] Add directory structure entry for `lib/ups/`
- **Commit:** "T6: update REPOSITORY_GUIDE.md with UPS module docs" (within same commit as final task)

---

## Assets Needed
**None.** The battery icon will be drawn programmatically using `QPainter` (rounded rect outline + coloured fill bar). No image files required.

If you'd prefer a different visual style (e.g. SVG icons, emoji-style battery, or custom PNG assets), let me know and I can adjust the plan.

---

## File Summary

| New/Modified | Path | Purpose |
|---|---|---|
| New | `lib/ups/__init__.py` | Package init |
| New | `lib/ups/battery_reader.py` | Hardware I2C/GPIO reader |
| New | `lib/ups/widgets/__init__.py` | Widgets package init |
| New | `lib/ups/widgets/battery_indicator.py` | PyQt6 battery widget |
| Modified | `pyproject.toml` | Add smbus2, gpiozero deps |
| Modified | `main.py` | Side-by-side clock + battery layout |
| New | `test/lib/ups/__init__.py` | Test package init |
| New | `test/lib/ups/test_battery_reader.py` | Reader tests |
| New | `test/lib/ups/widgets/__init__.py` | Widget test package init |
| New | `test/lib/ups/widgets/test_battery_indicator.py` | Widget tests |
| Modified | `REPOSITORY_GUIDE.md` | Document new module |

---

## Open Questions
1. **Charging detection:** The reference code toggles charging based on capacity thresholds (disables charging above 90%). Is there a direct GPIO/register read for "currently charging" on your UPS, or should we infer it from AC connected + capacity < 100%?
2. **Poll interval:** 10 seconds seems reasonable for a battery display - any preference?
3. **Widget size/placement:** ~80px wide beside the clock sounds right, or would you like it larger/smaller/differently positioned?