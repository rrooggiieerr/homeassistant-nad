"""Tests for the NAD coordinator."""

from unittest.mock import AsyncMock, MagicMock

from nad_serial.exceptions import NADConnectionError
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.core import HomeAssistant

from . import setup_integration


@pytest.mark.usefixtures("mock_connect", "mock_no_platforms")
async def test_update_requests_device_state(
    hass: HomeAssistant,
    mock_rs232_config_entry: MockConfigEntry,
    mock_nad_device: MagicMock,
) -> None:
    """Test a coordinator update requests the power and the device state."""
    mock_nad_device.connected = True
    mock_nad_device.async_request_is_on = AsyncMock(return_value=True)
    mock_nad_device.async_update_state = AsyncMock()
    await setup_integration(hass, mock_rs232_config_entry)
    coordinator = mock_rs232_config_entry.runtime_data

    await coordinator.async_refresh()

    assert coordinator.last_update_success
    mock_nad_device.async_request_is_on.assert_awaited_once()
    mock_nad_device.async_update_state.assert_awaited_once()


@pytest.mark.usefixtures("mock_connect", "mock_no_platforms")
async def test_update_reconnects(
    hass: HomeAssistant,
    mock_rs232_config_entry: MockConfigEntry,
    mock_nad_device: MagicMock,
) -> None:
    """Test a coordinator update reconnects before requesting the device state."""
    mock_nad_device.connected = False
    mock_nad_device.async_reconnect = AsyncMock()
    mock_nad_device.async_request_is_on = AsyncMock()
    mock_nad_device.async_update_state = AsyncMock()
    await setup_integration(hass, mock_rs232_config_entry)
    coordinator = mock_rs232_config_entry.runtime_data

    await coordinator.async_refresh()

    mock_nad_device.async_reconnect.assert_awaited_once()
    mock_nad_device.async_request_is_on.assert_not_awaited()
    mock_nad_device.async_update_state.assert_awaited_once()


@pytest.mark.usefixtures("mock_connect", "mock_no_platforms")
async def test_update_failed(
    hass: HomeAssistant,
    mock_rs232_config_entry: MockConfigEntry,
    mock_nad_device: MagicMock,
) -> None:
    """Test a failing device state request fails the update."""
    mock_nad_device.connected = True
    mock_nad_device.async_request_is_on = AsyncMock(return_value=True)
    mock_nad_device.async_update_state = AsyncMock(side_effect=NADConnectionError)
    await setup_integration(hass, mock_rs232_config_entry)
    coordinator = mock_rs232_config_entry.runtime_data

    await coordinator.async_refresh()

    assert not coordinator.last_update_success
