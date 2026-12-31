"""Tests for lib/ups/battery_reader.py.

All hardware interaction is mocked so the tests are runnable on any host.
The fuel gauge register is big-endian while smbus2 returns little-endian,
so a raw value of N (0 <= N <= 256) must be mocked as the little-endian
form of its big-endian encoding:

    raw 128 -> big-endian 0x0080 -> what read_word_data returns: 0x8000
"""

from unittest.mock import MagicMock, patch

import pytest

from lib.ups.battery_reader import BatteryStatus, UPSReader


@pytest.fixture
def mock_smbus_class() -> MagicMock:
    """Patch SMBus so no real I2C hardware is touched."""
    with patch("lib.ups.battery_reader.SMBus") as smbus_cls:
        yield smbus_cls


@pytest.fixture
def mock_input_device_class() -> MagicMock:
    """Patch InputDevice so no real GPIO pins are touched."""
    with patch("lib.ups.battery_reader.InputDevice") as input_cls:
        yield input_cls


@pytest.fixture
def reader() -> UPSReader:
    return UPSReader(bus_number=1, i2c_address=0x36, ac_gpio_pin=16)


class TestReadCapacity:
    """UPSReader._read_capacity() decodes the big-endian register value."""

    @patch("lib.ups.battery_reader.InputDevice")
    def test_decodes_full_scale(
        self,
        mock_input_device_class: MagicMock,
        reader: UPSReader,
        mock_smbus_class: MagicMock,
    ) -> None:
        # Raw 256 is full charge; big-endian 0x0100 is returned little-endian.
        bus_mock = MagicMock()
        bus_mock.read_word_data.return_value = 0x0001
        mock_smbus_class.return_value.__enter__.return_value = bus_mock

        assert reader._read_capacity() == pytest.approx(100.0)

    @patch("lib.ups.battery_reader.InputDevice")
    def test_decodes_half_scale(
        self,
        mock_input_device_class: MagicMock,
        reader: UPSReader,
        mock_smbus_class: MagicMock,
    ) -> None:
        # Raw 128 is half charge; little-endian form of big-endian 0x0080.
        bus_mock = MagicMock()
        bus_mock.read_word_data.return_value = 0x8000
        mock_smbus_class.return_value.__enter__.return_value = bus_mock

        assert reader._read_capacity() == pytest.approx(50.0)

    @patch("lib.ups.battery_reader.InputDevice")
    def test_reads_register_four(
        self,
        mock_input_device_class: MagicMock,
        reader: UPSReader,
        mock_smbus_class: MagicMock,
    ) -> None:
        """The capacity must be read from register 4, not another offset."""
        bus_mock = MagicMock()
        bus_mock.read_word_data.return_value = 0x8000
        mock_smbus_class.return_value.__enter__.return_value = bus_mock

        reader._read_capacity()

        bus_mock.read_word_data.assert_called_once_with(0x36, 4)

    @patch("lib.ups.battery_reader.InputDevice")
    def test_handles_zero_capacity(
        self,
        mock_input_device_class: MagicMock,
        reader: UPSReader,
        mock_smbus_class: MagicMock,
    ) -> None:
        bus_mock = MagicMock()
        bus_mock.read_word_data.return_value = 0x0000
        mock_smbus_class.return_value.__enter__.return_value = bus_mock

        assert reader._read_capacity() == pytest.approx(0.0)


class TestIsAvailable:
    """UPSReader.is_available() probes the I2C device."""

    def test_returns_true_when_device_responds(
        self, reader: UPSReader, mock_smbus_class: MagicMock
    ) -> None:
        bus_mock = MagicMock()
        bus_mock.write_quick.return_value = None
        mock_smbus_class.return_value.__enter__.return_value = bus_mock

        assert reader.is_available() is True

    def test_returns_false_on_os_error(self, reader: UPSReader) -> None:
        with patch("lib.ups.battery_reader.SMBus", side_effect=OSError):
            assert reader.is_available() is False


class TestReadACState:
    """UPSReader._read_ac_state() inverts the GPIO pin sense."""

    def test_returns_true_when_ac_connected(
        self, reader: UPSReader, mock_input_device_class: MagicMock
    ) -> None:
        # Pin low / not pressed means AC mains is connected.
        pin_mock = MagicMock()
        pin_mock.is_pressed = False
        mock_input_device_class.return_value = pin_mock

        assert reader._read_ac_state() is True

    def test_returns_false_when_on_battery(
        self, reader: UPSReader, mock_input_device_class: MagicMock
    ) -> None:
        # Pin high / pressed means running on battery.
        pin_mock = MagicMock()
        pin_mock.is_pressed = True
        mock_input_device_class.return_value = pin_mock

        assert reader._read_ac_state() is False


class TestReadStatus:
    """UPSReader.read_status() combines capacity and AC state."""

    @patch("lib.ups.battery_reader.InputDevice")
    def test_returns_status_when_both_succeed(
        self,
        mock_input_device_class: MagicMock,
        reader: UPSReader,
        mock_smbus_class: MagicMock,
    ) -> None:
        bus_mock = MagicMock()
        # Raw 128 (little-endian form of big-endian 0x0080) is half charge.
        bus_mock.read_word_data.return_value = 0x8000
        mock_smbus_class.return_value.__enter__.return_value = bus_mock

        pin_mock = MagicMock()
        # Pin not pressed means AC mains connected.
        pin_mock.is_pressed = False
        mock_input_device_class.return_value = pin_mock

        status = reader.read_status()

        assert isinstance(status, BatteryStatus)
        assert status.capacity_pct == pytest.approx(50.0, abs=1.0)
        assert status.ac_connected is True
        # AC connected at 50% charge means the battery is charging.
        assert status.charging is True

    @patch("lib.ups.battery_reader.InputDevice")
    def test_charging_false_when_on_battery(
        self,
        mock_input_device_class: MagicMock,
        reader: UPSReader,
        mock_smbus_class: MagicMock,
    ) -> None:
        bus_mock = MagicMock()
        bus_mock.read_word_data.return_value = 0x8000
        mock_smbus_class.return_value.__enter__.return_value = bus_mock

        pin_mock = MagicMock()
        # Pin pressed means on battery, so not charging.
        pin_mock.is_pressed = True
        mock_input_device_class.return_value = pin_mock

        status = reader.read_status()

        assert isinstance(status, BatteryStatus)
        assert status.ac_connected is False
        assert status.charging is False

    @patch("lib.ups.battery_reader.InputDevice")
    def test_charging_false_when_battery_full(
        self,
        mock_input_device_class: MagicMock,
        reader: UPSReader,
        mock_smbus_class: MagicMock,
    ) -> None:
        bus_mock = MagicMock()
        # Raw 256 is full charge while still on AC mains.
        bus_mock.read_word_data.return_value = 0x0001
        mock_smbus_class.return_value.__enter__.return_value = bus_mock

        pin_mock = MagicMock()
        pin_mock.is_pressed = False
        mock_input_device_class.return_value = pin_mock

        status = reader.read_status()

        assert isinstance(status, BatteryStatus)
        assert status.charging is False

    def test_returns_none_on_i2c_failure(
        self, reader: UPSReader, mock_smbus_class: MagicMock
    ) -> None:
        """An I2C read failure yields None rather than raising."""
        with patch("lib.ups.battery_reader.SMBus", side_effect=OSError):
            assert reader.read_status() is None

    def test_returns_none_on_gpio_failure(
        self, reader: UPSReader, mock_smbus_class: MagicMock
    ) -> None:
        """A GPIO read failure yields None rather than raising."""
        bus_mock = MagicMock()
        bus_mock.read_word_data.return_value = 0x8000
        mock_smbus_class.return_value.__enter__.return_value = bus_mock

        with patch(
            "lib.ups.battery_reader.InputDevice",
            side_effect=OSError("GPIO unavailable"),
        ):
            assert reader.read_status() is None