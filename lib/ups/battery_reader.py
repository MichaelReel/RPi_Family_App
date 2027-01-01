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

# The fuel gauge reports full charge as a raw reading of 256, not 100.
_FULL_SCALE_RAW: Final[int] = 256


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
        """Read battery capacity percentage from the fuel gauge I2C register."""
        
        # DEBUG: Try multiple possible register offsets and log results.
        for reg_addr in [0, 1, 2, 3, 4]:
            with SMBus(self._bus_number) as bus:
                raw = bus.read_word_data(self._i2c_address, reg_addr)
            
            print(f"UPS debug - reg {reg_addr}: raw={raw} (0x{raw & 0xFFFF:04X})", flush=True)
        
        # Also check if this device uses a different full-scale constant.
        with SMBus(self._bus_number) as bus:
            capacity_raw = bus.read_word_data(self._i2c_address, 4)

        print(f"UPS debug - using reg 4 value: {capacity_raw}", flush=True)

        # smbus2 returns little-endian; swap to big-endian.
        capacity_swapped = struct.unpack("<H", struct.pack(">H", capacity_raw))[0]

        # Try different scale factors on the swapped value.
        pct_swap_256 = capacity_swapped * 100.0 / _FULL_SCALE_RAW      # Original: likely wrong (gives ~9750%)
        pct_noswap_256 = capacity_raw * 100.0 / _FULL_SCALE_RAW         # No byte-swap with same scaling
        pct_swap_65k = capacity_swapped * 100.0 / 65536                 # Maybe full-scale is 65,536?
        
        print(f"UPS debug - after swap + /256: {pct_swap_256:.4f}%", flush=True)
        print(f"UPS debug - no swap + /256:   {pct_noswap_256:.4f}%", flush=True)
        print(f"UPS debug - after swap + /65k:{pct_swap_65k:.4f}%", flush=True)
        
        # Return the one that gives sensible percentage (~0-100 range).
        return pct_noswap_256  # For now, just pick something so we can continue.

    def _read_ac_state(self) -> bool:
        """Read AC power state from the GPIO pin.

        The X120x drives this pin low when AC mains is connected and
        high (pull-up) when running on battery backup.

        Returns ``True`` if AC power is connected, ``False`` otherwise.
        """
        ac_pin = InputDevice(self._ac_gpio_pin, pull_up=True)
        # Pin reads low (0 / not active) when AC is connected.
        return not ac_pin.is_active