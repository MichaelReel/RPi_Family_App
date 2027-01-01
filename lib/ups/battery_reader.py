"""Reads battery capacity and AC power state from an X120x UPS HAT.

Uses I2C (``smbus2``) for battery capacity and GPIO (``gpiozero``) for
AC power detection. All hardware errors are caught gracefully so the
caller can decide whether to hide or retry.
"""

import struct
from dataclasses import dataclass
from logging import Logger, getLogger
from typing import Final

from gpiozero import InputDevice
from smbus2 import SMBus

_LOGGER: Final[Logger] = getLogger(__name__)

# The fuel gauge reports battery capacity as a raw ADC value in range [0, 65535].
_FULL_SCALE_RAW: Final[int] = 65536


@dataclass(frozen=True)
class BatteryStatus:
    """Snapshot of UPS battery state at a point in time."""

    capacity_pct: float
    ac_connected: bool
    charging: bool


class UPSReader:
    """Reads battery capacity and AC power state from an X120x UPS HAT.

    Parameters
    ----------
    bus_number : int
        I2C bus number (default 1).
    i2c_address : int
        I2C device address of the UPS fuel gauge (default ``0x36``).
    ac_gpio_pin : int
        BCM GPIO pin that goes low when AC power is connected (default 16).
    """

    def __init__(
        self,
        bus_number: int = 1,
        i2c_address: int = 0x36,
        ac_gpio_pin: int = 16,
    ) -> None:
        self._bus_number: int = bus_number
        self._i2c_address: int = i2c_address
        self._ac_gpio_pin: int = ac_gpio_pin

    def is_available(self) -> bool:
        """Probe the I2C device to check if a UPS is present.

        Returns ``True`` if the fuel gauge responds on the I2C bus,
        ``False`` otherwise. This is safe to call repeatedly.
        """
        try:
            with SMBus(self._bus_number) as bus:
                # A zero-length write to any register proves the device exists.
                bus.write_quick(self._i2c_address)
            return True
        except OSError:
            return False

    def read_status(self) -> BatteryStatus | None:
        """Read battery capacity and AC power state in one call.

        Returns a ``BatteryStatus`` on success, or ``None`` if any
        hardware read fails (I2C error, GPIO unavailable, etc.).
        """
        try:
            capacity_pct = self._read_capacity()
            ac_connected = self._read_ac_state()
            # Infer charging: AC connected and battery not yet full.
            charging = ac_connected and capacity_pct < 100.0

            return BatteryStatus(
                capacity_pct=capacity_pct,
                ac_connected=ac_connected,
                charging=charging,
            )
        except (OSError, ValueError) as read_error:
            _LOGGER.warning("UPS read failed: %s", read_error)
            return None

    def _read_capacity(self) -> float:
        """Read battery capacity percentage from the fuel gauge I2C register.

        Register 4 holds a 16-bit little-endian raw ADC value in range [0, 65535].
        Byte-swap to big-endian and scale to percent using full-scale of 65536.
        """
        with SMBus(self._bus_number) as bus:
            raw = bus.read_word_data(self._i2c_address, 4)

        # smbus2 returns little-endian; swap to big-endian for the fuel gauge.
        capacity_swapped: int = struct.unpack("<H", struct.pack(">H", raw))[0]

        return capacity_swapped * 100.0 / _FULL_SCALE_RAW

    def _read_ac_state(self) -> bool:
        """Read AC power state from the GPIO pin.

        The X120x drives this pin low when AC mains is connected and
        high (pull-up) when running on battery backup.

        Returns ``True`` if AC power is connected, ``False`` otherwise.
        """
        ac_pin = InputDevice(self._ac_gpio_pin, pull_up=True)
        # Pin reads low (0 / not active) when AC is connected.
        return not ac_pin.is_active
