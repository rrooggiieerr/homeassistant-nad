"""Tests for the NAD texts."""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.nad.const import DOMAIN
from homeassistant.components.text import (
    ATTR_VALUE,
    DOMAIN as TEXT_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNKNOWN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import SERIAL_NUMBER, configure_device, push_update, setup_integration

pytestmark = pytest.mark.usefixtures("entity_registry_enabled_by_default")


@pytest.fixture(autouse=True)
def mock_text_platform() -> Generator[None]:
    """Only set up the text platform."""
    with patch("custom_components.nad.PLATFORMS", [Platform.TEXT]):
        yield


@pytest.fixture
def setting_configs() -> dict[str, dict[str, Any]]:
    """Return the setting configurations of the mocked device, by lowercase name."""
    return {
        "source1.name": {"operators": "=?", "type": "string"},
        # Read-only
        "main.bt.name": {"operators": "?", "type": "string"},
        # Not a string
        "source2.name": {"operators": "=?", "type": "number"},
    }


@pytest.fixture
def setting_values() -> dict[str, Any]:
    """Return the setting values of the mocked device, by lowercase name."""
    return {"source1.name": "CD"}


@pytest.fixture
async def entity_id(
    hass: HomeAssistant,
    mock_connect: AsyncMock,
    mock_nad_device: MagicMock,
    mock_rs232_config_entry: MockConfigEntry,
    setting_configs: dict[str, dict[str, Any]],
    setting_values: dict[str, Any],
) -> str:
    """Set up the integration and return the source 1 name entity ID."""
    configure_device(mock_nad_device, setting_configs, setting_values)
    await setup_integration(hass, mock_rs232_config_entry)
    entity_id = er.async_get(hass).async_get_entity_id(
        TEXT_DOMAIN, DOMAIN, f"{SERIAL_NUMBER}-source1.name"
    )
    assert entity_id
    return entity_id


@pytest.mark.usefixtures("entity_id")
async def test_entities(
    entity_registry: er.EntityRegistry, mock_rs232_config_entry: MockConfigEntry
) -> None:
    """Test texts are only created for writable string settings."""
    entries = er.async_entries_for_config_entry(
        entity_registry, mock_rs232_config_entry.entry_id
    )
    assert [entry.unique_id for entry in entries] == [f"{SERIAL_NUMBER}-source1.name"]


async def test_state(
    hass: HomeAssistant,
    entity_id: str,
    mock_nad_device: MagicMock,
    setting_values: dict[str, Any],
) -> None:
    """Test the text follows the setting."""
    assert (state := hass.states.get(entity_id))
    assert state.state == "CD"

    await push_update(hass, mock_nad_device, setting_values, "Source1.Name", "Vinyl")
    assert (state := hass.states.get(entity_id))
    assert state.state == "Vinyl"

    await push_update(hass, mock_nad_device, setting_values, "Source1.Name", None)
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_UNKNOWN


async def test_set_value(
    hass: HomeAssistant, entity_id: str, mock_nad_device: MagicMock
) -> None:
    """Test setting the value changes the setting."""
    await hass.services.async_call(
        TEXT_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: entity_id, ATTR_VALUE: "Blu-ray"},
        blocking=True,
    )

    mock_nad_device.async_change_setting.assert_awaited_once_with(
        "Source1.Name", "Blu-ray"
    )
