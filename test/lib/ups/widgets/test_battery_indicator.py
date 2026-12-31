"""Tests for lib.ups.widgets.battery_indicator - BatteryIndicatorWidget."""

from unittest.mock import MagicMock, patch

import pytest
from pytestqt.qtbot import QtBot

from lib.ups.battery_reader import BatteryStatus, UPSReader
from lib.ups.widgets.battery_indicator import BatteryIndicatorWidget


class TestBatteryIndicatorVisibility:
    """Widget hides itself when no UPS is detected."""

    @patch.object(UPSReader, "is_available", return_value=False)
    def test_hides_when_unavailable(self, _mock_available: MagicMock, qtbot: QtBot) -> None:
        widget = BatteryIndicatorWidget(reader=UPSReader())
        qtbot.addWidget(widget)
        assert widget.isHidden() is True

    @patch.object(UPSReader, "is_available", return_value=False)
    def test_stops_timer_when_unavailable(self, _mock_available: MagicMock, qtbot: QtBot) -> None:
        widget = BatteryIndicatorWidget(reader=UPSReader())
        qtbot.addWidget(widget)
        assert widget._timer.isActive() is False

    def test_hides_when_no_reader_provided(self, qtbot: QtBot) -> None:
        widget = BatteryIndicatorWidget(reader=None)
        qtbot.addWidget(widget)
        assert widget.isHidden() is True


class TestBatteryIndicatorUpdates:
    """Widget updates display when UPS reader returns valid status."""

    @patch.object(UPSReader, "read_status")
    @patch.object(UPSReader, "is_available", return_value=True)
    def test_shows_percentage(
        self,
        _mock_available: MagicMock,
        mock_read: MagicMock,
        qtbot: QtBot,
    ) -> None:
        mock_read.return_value = BatteryStatus(
            capacity_pct=75.0, ac_connected=True, charging=True
        )

        widget = BatteryIndicatorWidget(reader=UPSReader())
        qtbot.addWidget(widget)
        widget.show()

        assert widget._percent_label.text() == "75%"
        assert widget.isHidden() is False

    @patch.object(UPSReader, "read_status")
    @patch.object(UPSReader, "is_available", return_value=True)
    def test_updates_on_poll(
        self,
        _mock_available: MagicMock,
        mock_read: MagicMock,
        qtbot: QtBot,
    ) -> None:
        mock_read.return_value = BatteryStatus(
            capacity_pct=50.0, ac_connected=False, charging=False
        )

        widget = BatteryIndicatorWidget(reader=UPSReader())
        qtbot.addWidget(widget)

        assert widget._percent_label.text() == "50%"

    @patch.object(UPSReader, "read_status")
    @patch.object(UPSReader, "is_available", return_value=True)
    def test_hides_on_read_failure(
        self,
        _mock_available: MagicMock,
        mock_read: MagicMock,
        qtbot: QtBot,
    ) -> None:
        mock_read.return_value = None

        widget = BatteryIndicatorWidget(reader=UPSReader())
        qtbot.addWidget(widget)

        assert widget.isHidden() is True


class TestBatteryIconFillColors:
    """_BatteryIcon._fill_color_for_capacity returns correct colours."""

    def test_green_above_50_percent(self, qtbot: QtBot) -> None:
        from lib.ups.widgets.battery_indicator import _BatteryIcon

        icon = _BatteryIcon()
        qtbot.addWidget(icon)
        assert icon._fill_color_for_capacity(75.0).name() == "#00cc44"

    def test_yellow_25_to_50_percent(self, qtbot: QtBot) -> None:
        from lib.ups.widgets.battery_indicator import _BatteryIcon

        icon = _BatteryIcon()
        qtbot.addWidget(icon)
        assert icon._fill_color_for_capacity(30.0).name() == "#ffd700"

    def test_red_below_25_percent(self, qtbot: QtBot) -> None:
        from lib.ups.widgets.battery_indicator import _BatteryIcon

        icon = _BatteryIcon()
        qtbot.addWidget(icon)
        assert icon._fill_color_for_capacity(10.0).name() == "#ff4444"

    def test_boundary_exactly_50_is_yellow(self, qtbot: QtBot) -> None:
        from lib.ups.widgets.battery_indicator import _BatteryIcon

        icon = _BatteryIcon()
        qtbot.addWidget(icon)
        assert icon._fill_color_for_capacity(50.0).name() == "#ffd700"

    def test_boundary_exactly_25_is_red(self, qtbot: QtBot) -> None:
        from lib.ups.widgets.battery_indicator import _BatteryIcon

        icon = _BatteryIcon()
        qtbot.addWidget(icon)
        assert icon._fill_color_for_capacity(25.0).name() == "#ff4444"