"""Tests for the NAD numbers."""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.nad.const import DOMAIN
from homeassistant.components.number import (
    ATTR_MAX,
    ATTR_MIN,
    ATTR_STEP,
    ATTR_VALUE,
    DOMAIN as NUMBER_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_UNKNOWN,
    Platform,
    UnitOfSoundPressure,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import SERIAL_NUMBER, configure_device, push_update, setup_integration

pytestmark = pytest.mark.usefixtures("entity_registry_enabled_by_default")


@pytest.fixture(autouse=True)
def mock_number_platform() -> Generator[None]:
    """Only set up the number platform."""
    with patch("custom_components.nad.PLATFORMS", [Platform.NUMBER]):
        yield


@pytest.fixture
def setting_configs() -> dict[str, dict[str, Any]]:
    """Return the setting configurations of the mocked device, by lowercase name."""
    return {
        "main.bass": {
            "max": 10,
            "min": -10,
            "operators": "=+-?",
            "step": 0.5,
            "type": "number",
        },
        # Read-only
        "main.brightness": {"operators": "?", "type": "number"},
        # Not a number
        "main.centerdialog": {"operators": "=?", "type": "boolean"},
    }


@pytest.fixture
def setting_values() -> dict[str, Any]:
    """Return the setting values of the mocked device, by lowercase name."""
    return {"main.bass": 2}


@pytest.fixture
async def entity_id(
    hass: HomeAssistant,
    mock_connect: AsyncMock,
    mock_nad_device: MagicMock,
    mock_rs232_config_entry: MockConfigEntry,
    setting_configs: dict[str, dict[str, Any]],
    setting_values: dict[str, Any],
) -> str:
    """Set up the integration and return the bass entity ID."""
    configure_device(mock_nad_device, setting_configs, setting_values)
    await setup_integration(hass, mock_rs232_config_entry)
    entity_id = er.async_get(hass).async_get_entity_id(
        NUMBER_DOMAIN, DOMAIN, f"{SERIAL_NUMBER}-main.bass"
    )
    assert entity_id
    return entity_id


@pytest.mark.usefixtures("entity_id")
async def test_entities(
    entity_registry: er.EntityRegistry, mock_rs232_config_entry: MockConfigEntry
) -> None:
    """Test numbers are only created for writable number settings."""
    entries = er.async_entries_for_config_entry(
        entity_registry, mock_rs232_config_entry.entry_id
    )
    assert [entry.unique_id for entry in entries] == [f"{SERIAL_NUMBER}-main.bass"]


async def test_state(
    hass: HomeAssistant,
    entity_id: str,
    mock_nad_device: MagicMock,
    setting_values: dict[str, Any],
) -> None:
    """Test the number follows the setting and the range of the device."""
    assert (state := hass.states.get(entity_id))
    assert state.state == "2.0"
    assert state.attributes[ATTR_MIN] == -10
    assert state.attributes[ATTR_MAX] == 10
    assert state.attributes[ATTR_STEP] == 0.5
    assert state.attributes[ATTR_UNIT_OF_MEASUREMENT] == UnitOfSoundPressure.DECIBEL

    await push_update(hass, mock_nad_device, setting_values, "Main.Bass", -3.5)
    assert (state := hass.states.get(entity_id))
    assert state.state == "-3.5"

    # Not a number
    await push_update(hass, mock_nad_device, setting_values, "Main.Bass", "Off")
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_UNKNOWN


async def test_set_value(
    hass: HomeAssistant, entity_id: str, mock_nad_device: MagicMock
) -> None:
    """Test setting the value changes the setting."""
    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: entity_id, ATTR_VALUE: 4.5},
        blocking=True,
    )

    mock_nad_device.async_change_setting.assert_awaited_once_with("Main.Bass", 4.5)


@pytest.fixture
async def balance_entity_id(
    hass: HomeAssistant,
    mock_connect: AsyncMock,
    mock_nad_device: MagicMock,
    mock_rs232_config_entry: MockConfigEntry,
    setting_values: dict[str, Any],
) -> str:
    """Set up the integration and return the balance entity ID."""
    values = [f"-{i}L" for i in range(7, 0, -1)] + ["0"]
    values += [f"-{i}R" for i in range(1, 8)]
    configure_device(
        mock_nad_device,
        {"main.balance": {"operators": "=+-?", "type": "enum", "values": values}},
        setting_values,
    )
    await setup_integration(hass, mock_rs232_config_entry)
    entity_id = er.async_get(hass).async_get_entity_id(
        NUMBER_DOMAIN, DOMAIN, f"{SERIAL_NUMBER}-main.balance"
    )
    assert entity_id
    return entity_id


async def test_balance_state(
    hass: HomeAssistant,
    balance_entity_id: str,
    mock_nad_device: MagicMock,
    setting_values: dict[str, Any],
) -> None:
    """Test the balance is a number, negative is left and positive is right."""
    assert (state := hass.states.get(balance_entity_id))
    assert state.state == STATE_UNKNOWN
    assert state.attributes[ATTR_MIN] == -7
    assert state.attributes[ATTR_MAX] == 7
    assert state.attributes[ATTR_STEP] == 1

    for value, balance in (("-7L", -7), ("0", 0), ("-3R", 3), ("-1.0L", -1)):
        await push_update(hass, mock_nad_device, setting_values, "Main.Balance", value)
        assert (state := hass.states.get(balance_entity_id))
        assert float(state.state) == balance

    # Not a balance
    await push_update(hass, mock_nad_device, setting_values, "Main.Balance", "Off")
    assert (state := hass.states.get(balance_entity_id))
    assert state.state == STATE_UNKNOWN


@pytest.mark.parametrize(
    ("balance", "value"), [(-7, "-7L"), (0, "0"), (7, "-7R"), (2.2, "-2R")]
)
async def test_balance_set_value(
    hass: HomeAssistant,
    balance_entity_id: str,
    mock_nad_device: MagicMock,
    balance: float,
    value: str,
) -> None:
    """Test setting the balance changes the setting to the matching value."""
    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: balance_entity_id, ATTR_VALUE: balance},
        blocking=True,
    )

    mock_nad_device.async_change_setting.assert_awaited_once_with("Main.Balance", value)
