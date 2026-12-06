"""Tests for the NAD custom integration."""

from typing import Any
from unittest.mock import AsyncMock, MagicMock

from pytest_homeassistant.common import MockConfigEntry

from homeassistant.core import HomeAssistant

SERIAL_NUMBER = "K25T757A12345"
BUILD = "T757_PG536M_DAB"
MODEL = "T757"
SERIAL_PORT = "/dev/ttyUSB1"
HOST = "192.0.2.1"
MAC_ADDRESS = "90:56:82:aa:bb:cc"
URL = f"socket://{HOST}:23"


async def setup_integration(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Set up the NAD integration for testing."""
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def configure_device(
    device: MagicMock,
    setting_configs: dict[str, dict[str, Any]],
    setting_values: dict[str, Any],
) -> None:
    """Configure the settings of a mocked NAD device, by lowercase name."""
    device.get_setting_config.side_effect = lambda setting: setting_configs.get(
        setting.lower()
    )
    device.supports_setting.side_effect = lambda setting: (
        setting.lower() in setting_configs
    )
    device.get_setting_value.side_effect = lambda setting: setting_values.get(
        setting.lower()
    )
    device.sends_updates = True
    device.is_on = True
    device.connected = True
    for method in (
        "async_change_setting",
        "async_request_is_on",
        "async_request_setting",
        "async_request_settings",
        "async_update_state",
    ):
        setattr(device, method, AsyncMock())


async def push_update(
    hass: HomeAssistant,
    device: MagicMock,
    setting_values: dict[str, Any],
    setting: str,
    value: Any,
) -> None:
    """Change a setting and call the callbacks the entities registered."""
    setting_values[setting.lower()] = value
    for call in device.add_callback.call_args_list:
        call.args[0](setting, value)
    await hass.async_block_till_done()
