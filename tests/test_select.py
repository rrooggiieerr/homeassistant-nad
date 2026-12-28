"""Tests for the NAD selects."""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.nad.const import DOMAIN
from homeassistant.components.select import (
    ATTR_OPTION,
    ATTR_OPTIONS,
    DOMAIN as SELECT_DOMAIN,
    SERVICE_SELECT_OPTION,
)
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNKNOWN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import SERIAL_NUMBER, configure_device, push_update, setup_integration

pytestmark = pytest.mark.usefixtures("entity_registry_enabled_by_default")


@pytest.fixture(autouse=True)
def mock_select_platform() -> Generator[None]:
    """Only set up the select platform."""
    with patch("custom_components.nad.PLATFORMS", [Platform.SELECT]):
        yield


@pytest.fixture
def setting_configs() -> dict[str, dict[str, Any]]:
    """Return the setting configurations of the mocked device, by lowercase name."""
    return {
        "main.listeningmode.analog": {
            "operators": "=+-?",
            "type": "enum",
            "values": ["Stereo", "Enhanced Stereo"],
        },
        # Read-only
        "main.listeningmode.dolby.stereo": {
            "operators": "?",
            "type": "enum",
            "values": ["Stereo", "Dolby"],
        },
        # Not an enum
        "main.autotrigger": {"operators": "=?", "type": "boolean"},
    }


@pytest.fixture
def setting_values() -> dict[str, Any]:
    """Return the setting values of the mocked device, by lowercase name."""
    return {"main.listeningmode.analog": "Stereo"}


@pytest.fixture
async def entity_id(
    hass: HomeAssistant,
    mock_connect: AsyncMock,
    mock_nad_device: MagicMock,
    mock_rs232_config_entry: MockConfigEntry,
    setting_configs: dict[str, dict[str, Any]],
    setting_values: dict[str, Any],
) -> str:
    """Set up the integration and return the analog listening mode entity ID."""
    configure_device(mock_nad_device, setting_configs, setting_values)
    await setup_integration(hass, mock_rs232_config_entry)
    entity_id = er.async_get(hass).async_get_entity_id(
        SELECT_DOMAIN, DOMAIN, f"{SERIAL_NUMBER}-main.listeningmode.analog"
    )
    assert entity_id
    return entity_id


@pytest.mark.usefixtures("entity_id")
async def test_entities(
    entity_registry: er.EntityRegistry, mock_rs232_config_entry: MockConfigEntry
) -> None:
    """Test selects are only created for writable enum settings."""
    entries = er.async_entries_for_config_entry(
        entity_registry, mock_rs232_config_entry.entry_id
    )
    assert [entry.unique_id for entry in entries] == [
        f"{SERIAL_NUMBER}-main.listeningmode.analog"
    ]


async def test_state(
    hass: HomeAssistant,
    entity_id: str,
    mock_nad_device: MagicMock,
    setting_values: dict[str, Any],
) -> None:
    """Test the select follows the setting, with slugified options."""
    assert (state := hass.states.get(entity_id))
    assert state.state == "stereo"
    assert state.attributes[ATTR_OPTIONS] == ["stereo", "enhanced_stereo"]

    await push_update(
        hass,
        mock_nad_device,
        setting_values,
        "Main.ListeningMode.Analog",
        "Enhanced Stereo",
    )
    assert (state := hass.states.get(entity_id))
    assert state.state == "enhanced_stereo"

    # Not one of the values of the setting
    await push_update(
        hass, mock_nad_device, setting_values, "Main.ListeningMode.Analog", "Dolby"
    )
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_UNKNOWN


async def test_select_option(
    hass: HomeAssistant, entity_id: str, mock_nad_device: MagicMock
) -> None:
    """Test selecting an option changes the setting to the matching value."""
    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {ATTR_ENTITY_ID: entity_id, ATTR_OPTION: "enhanced_stereo"},
        blocking=True,
    )

    mock_nad_device.async_change_setting.assert_awaited_once_with(
        "Main.ListeningMode.Analog", "Enhanced Stereo"
    )


async def test_similar_values(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_connect: AsyncMock,
    mock_nad_device: MagicMock,
    mock_rs232_config_entry: MockConfigEntry,
) -> None:
    """Test values that only differ in a > are different options."""
    configure_device(
        mock_nad_device,
        {
            "main.speakercompensation": {
                "operators": "=+-?",
                "type": "enum",
                "values": ["8ohms", ">8ohms"],
            }
        },
        {"main.speakercompensation": ">8ohms"},
    )
    await setup_integration(hass, mock_rs232_config_entry)
    entity_id = entity_registry.async_get_entity_id(
        SELECT_DOMAIN, DOMAIN, f"{SERIAL_NUMBER}-main.speakercompensation"
    )
    assert entity_id
    assert (state := hass.states.get(entity_id))
    assert state.state == "over_8ohms"
    assert state.attributes[ATTR_OPTIONS] == ["8ohms", "over_8ohms"]

    for option, value in (("8ohms", "8ohms"), ("over_8ohms", ">8ohms")):
        await hass.services.async_call(
            SELECT_DOMAIN,
            SERVICE_SELECT_OPTION,
            {ATTR_ENTITY_ID: entity_id, ATTR_OPTION: option},
            blocking=True,
        )
        mock_nad_device.async_change_setting.assert_awaited_with(
            "Main.SpeakerCompensation", value
        )
