"""Tests for the NAD binary sensors."""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.nad.const import DOMAIN
from homeassistant.components.binary_sensor import DOMAIN as BINARY_SENSOR_DOMAIN
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNKNOWN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import SERIAL_NUMBER, configure_device, push_update, setup_integration

pytestmark = pytest.mark.usefixtures("entity_registry_enabled_by_default")


@pytest.fixture(autouse=True)
def mock_binary_sensor_platform() -> Generator[None]:
    """Only set up the binary sensor platform."""
    with patch("custom_components.nad.PLATFORMS", [Platform.BINARY_SENSOR]):
        yield


@pytest.fixture
def setting_configs() -> dict[str, dict[str, Any]]:
    """Return the setting configurations of the mocked device, by lowercase name."""
    return {
        "main.amp.overheat": {"operators": "?", "type": "boolean"},
        # Writable, a switch
        "main.audio.lock": {"operators": "=?", "type": "boolean"},
        # Not a boolean
        "main.video.hdr": {"operators": "?", "type": "string"},
    }


@pytest.fixture
def setting_values() -> dict[str, Any]:
    """Return the setting values of the mocked device, by lowercase name."""
    return {"main.amp.overheat": False}


@pytest.fixture
async def entity_id(
    hass: HomeAssistant,
    mock_connect: AsyncMock,
    mock_nad_device: MagicMock,
    mock_rs232_config_entry: MockConfigEntry,
    setting_configs: dict[str, dict[str, Any]],
    setting_values: dict[str, Any],
) -> str:
    """Set up the integration and return the amplifier overheat entity ID."""
    configure_device(mock_nad_device, setting_configs, setting_values)
    await setup_integration(hass, mock_rs232_config_entry)
    entity_id = er.async_get(hass).async_get_entity_id(
        BINARY_SENSOR_DOMAIN, DOMAIN, f"{SERIAL_NUMBER}-main.amp.overheat"
    )
    assert entity_id
    return entity_id


@pytest.mark.usefixtures("entity_id")
async def test_entities(
    entity_registry: er.EntityRegistry, mock_rs232_config_entry: MockConfigEntry
) -> None:
    """Test binary sensors are only created for read-only boolean settings."""
    entries = er.async_entries_for_config_entry(
        entity_registry, mock_rs232_config_entry.entry_id
    )
    assert [entry.unique_id for entry in entries] == [
        f"{SERIAL_NUMBER}-main.amp.overheat"
    ]


async def test_state(
    hass: HomeAssistant,
    entity_id: str,
    mock_nad_device: MagicMock,
    setting_values: dict[str, Any],
) -> None:
    """Test the binary sensor follows the setting."""
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_OFF

    await push_update(hass, mock_nad_device, setting_values, "Main.Amp.Overheat", True)
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_ON

    # Not a boolean
    await push_update(hass, mock_nad_device, setting_values, "Main.Amp.Overheat", "On")
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_UNKNOWN
