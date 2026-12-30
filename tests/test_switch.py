"""Tests for the NAD switches.

The action errors and the polling are handled by the base entity, so they're
tested here once for all platforms.
"""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

from nad_serial.exceptions import NADBaseError, NADConnectionError, NADTimeoutError
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.nad.const import DOMAIN
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    Platform,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_component import async_update_entity

from . import SERIAL_NUMBER, configure_device, push_update, setup_integration

pytestmark = pytest.mark.usefixtures("entity_registry_enabled_by_default")


@pytest.fixture(autouse=True)
def mock_switch_platform() -> Generator[None]:
    """Only set up the switch platform."""
    with patch("custom_components.nad.PLATFORMS", [Platform.SWITCH]):
        yield


@pytest.fixture
def setting_configs() -> dict[str, dict[str, Any]]:
    """Return the setting configurations of the mocked device, by lowercase name."""
    return {
        "main.speakera": {"operators": "=?", "type": "boolean"},
        # Read-only, a binary sensor
        "main.tonedefeat": {"operators": "?", "type": "boolean"},
        # Not a boolean
        "main.autostandby": {"operators": "=?", "type": "number"},
    }


@pytest.fixture
def setting_values() -> dict[str, Any]:
    """Return the setting values of the mocked device, by lowercase name."""
    return {"main.speakera": True}


@pytest.fixture
async def entity_id(
    hass: HomeAssistant,
    mock_connect: AsyncMock,
    mock_nad_device: MagicMock,
    mock_rs232_config_entry: MockConfigEntry,
    setting_configs: dict[str, dict[str, Any]],
    setting_values: dict[str, Any],
) -> str:
    """Set up the integration and return the speaker A switch entity ID."""
    configure_device(mock_nad_device, setting_configs, setting_values)
    await setup_integration(hass, mock_rs232_config_entry)
    entity_id = er.async_get(hass).async_get_entity_id(
        SWITCH_DOMAIN, DOMAIN, f"{SERIAL_NUMBER}-main.speakera"
    )
    assert entity_id
    return entity_id


async def _call(hass: HomeAssistant, service: str, entity_id: str) -> None:
    await hass.services.async_call(
        SWITCH_DOMAIN, service, {ATTR_ENTITY_ID: entity_id}, blocking=True
    )


@pytest.mark.usefixtures("entity_id")
async def test_entities(
    entity_registry: er.EntityRegistry, mock_rs232_config_entry: MockConfigEntry
) -> None:
    """Test switches are only created for writable boolean settings."""
    entries = er.async_entries_for_config_entry(
        entity_registry, mock_rs232_config_entry.entry_id
    )
    assert [entry.unique_id for entry in entries] == [f"{SERIAL_NUMBER}-main.speakera"]


async def test_state(
    hass: HomeAssistant,
    entity_id: str,
    mock_nad_device: MagicMock,
    setting_values: dict[str, Any],
) -> None:
    """Test the switch follows the setting."""
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_ON

    await push_update(hass, mock_nad_device, setting_values, "Main.SpeakerA", False)
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_OFF

    await push_update(hass, mock_nad_device, setting_values, "Main.SpeakerA", None)
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_UNKNOWN


@pytest.mark.parametrize(
    ("service", "value"), [(SERVICE_TURN_ON, True), (SERVICE_TURN_OFF, False)]
)
async def test_actions(
    hass: HomeAssistant,
    entity_id: str,
    mock_nad_device: MagicMock,
    service: str,
    value: bool,
) -> None:
    """Test turning the switch on and off changes the setting."""
    await _call(hass, service, entity_id)

    mock_nad_device.async_change_setting.assert_awaited_once_with(
        "Main.SpeakerA", value
    )


@pytest.mark.parametrize(
    ("error", "translation_key", "refresh"),
    [
        (NADConnectionError, "communication_error", True),
        (NADTimeoutError, "timeout_error", False),
        (NADBaseError("Boom"), "unknown_error", False),
    ],
)
async def test_action_errors(
    hass: HomeAssistant,
    entity_id: str,
    mock_nad_device: MagicMock,
    mock_rs232_config_entry: MockConfigEntry,
    error: Exception | type[Exception],
    translation_key: str,
    refresh: bool,
) -> None:
    """Test device errors during an action are translated.

    A connection error also refreshes the coordinator, to reconnect.
    """
    mock_nad_device.async_change_setting.side_effect = error
    coordinator = mock_rs232_config_entry.runtime_data

    with (
        patch.object(coordinator, "async_request_refresh") as mock_refresh,
        pytest.raises(HomeAssistantError) as exc_info,
    ):
        await _call(hass, SERVICE_TURN_ON, entity_id)

    assert exc_info.value.translation_key == translation_key
    assert mock_refresh.called is refresh


async def test_no_polling_when_device_sends_updates(
    hass: HomeAssistant, entity_id: str, mock_nad_device: MagicMock
) -> None:
    """Test the setting isn't requested when the device reports changes."""
    await async_update_entity(hass, entity_id)

    mock_nad_device.async_request_setting.assert_not_awaited()


async def test_polling(
    hass: HomeAssistant, entity_id: str, mock_nad_device: MagicMock
) -> None:
    """Test the setting is requested when the device doesn't report changes."""
    mock_nad_device.sends_updates = False

    await async_update_entity(hass, entity_id)

    mock_nad_device.async_request_setting.assert_awaited_once_with("Main.SpeakerA")


async def test_polling_device_off(
    hass: HomeAssistant, entity_id: str, mock_nad_device: MagicMock
) -> None:
    """Test the setting isn't requested while the device is off."""
    mock_nad_device.sends_updates = False
    mock_nad_device.is_on = False

    await async_update_entity(hass, entity_id)

    mock_nad_device.async_request_setting.assert_not_awaited()


@pytest.mark.parametrize(
    "setting_configs",
    [{"main.speakera": {"operators": "=?", "type": "boolean", "poll": True}}],
)
async def test_polling_poll_setting(
    hass: HomeAssistant, entity_id: str, mock_nad_device: MagicMock
) -> None:
    """Test a setting configured to be polled is requested.

    Also when the device reports changes to other settings on its own.
    """
    await async_update_entity(hass, entity_id)

    mock_nad_device.async_request_setting.assert_awaited_once_with("Main.SpeakerA")


async def test_polling_timeout(
    hass: HomeAssistant, entity_id: str, mock_nad_device: MagicMock
) -> None:
    """Test the entity is unavailable while the device times out."""
    mock_nad_device.sends_updates = False
    mock_nad_device.async_request_setting.side_effect = NADTimeoutError

    await async_update_entity(hass, entity_id)
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_UNAVAILABLE

    mock_nad_device.async_request_setting.side_effect = None
    await async_update_entity(hass, entity_id)
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_ON


async def test_polling_connection_error(
    hass: HomeAssistant,
    entity_id: str,
    mock_nad_device: MagicMock,
    mock_rs232_config_entry: MockConfigEntry,
) -> None:
    """Test a connection error while polling refreshes the coordinator, to reconnect."""
    mock_nad_device.sends_updates = False
    mock_nad_device.async_request_setting.side_effect = NADConnectionError
    coordinator = mock_rs232_config_entry.runtime_data

    with patch.object(coordinator, "async_request_refresh") as mock_refresh:
        await async_update_entity(hass, entity_id)

    mock_refresh.assert_called_once()


async def test_polling_unknown_error(
    hass: HomeAssistant,
    entity_id: str,
    mock_nad_device: MagicMock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Test an unknown device error while polling is translated and logged.

    Home Assistant logs the errors of an update, instead of raising them.
    """
    mock_nad_device.sends_updates = False
    mock_nad_device.async_request_setting.side_effect = NADBaseError("Boom")

    await async_update_entity(hass, entity_id)

    assert "Unknown error: Boom" in caplog.text


async def test_entity_id_changed(
    hass: HomeAssistant, entity_registry: er.EntityRegistry, entity_id: str
) -> None:
    """Test the entity keeps working when its entity_id is changed."""
    entity_registry.async_update_entity(entity_id, new_entity_id="switch.speakers")
    await hass.async_block_till_done()

    assert hass.states.get(entity_id) is None
    assert (state := hass.states.get("switch.speakers"))
    assert state.state == STATE_ON


@pytest.mark.parametrize(
    ("first_value", "first_state", "number"),
    [(75, STATE_OFF, 75), ("Auto", STATE_ON, 100), (None, STATE_UNKNOWN, 100)],
)
async def test_auto(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_connect: AsyncMock,
    mock_nad_device: MagicMock,
    mock_rs232_config_entry: MockConfigEntry,
    first_value: float | str | None,
    first_state: str,
    number: float,
) -> None:
    """Test the switch of a number setting that can also be Auto.

    Turning it off sets the last known number, or else the maximum.
    """
    setting = "Main.Dolby.DRC"
    setting_values = {setting.lower(): first_value}
    configure_device(
        mock_nad_device,
        {
            setting.lower(): {
                "max": 100,
                "min": 25,
                "operators": "=+-?",
                "step": 25,
                "type": "number",
                "values": ["Auto"],
            }
        },
        setting_values,
    )
    await setup_integration(hass, mock_rs232_config_entry)
    entity_id = entity_registry.async_get_entity_id(
        SWITCH_DOMAIN, DOMAIN, f"{SERIAL_NUMBER}-{setting.lower()}"
    )
    assert entity_id
    assert (state := hass.states.get(entity_id))
    assert state.state == first_state

    await _call(hass, SERVICE_TURN_ON, entity_id)
    mock_nad_device.async_change_setting.assert_awaited_once_with(setting, "Auto")

    await push_update(hass, mock_nad_device, setting_values, setting, "Auto")
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_ON

    await _call(hass, SERVICE_TURN_OFF, entity_id)
    mock_nad_device.async_change_setting.assert_awaited_with(setting, number)


async def test_no_auto(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_connect: AsyncMock,
    mock_nad_device: MagicMock,
    mock_rs232_config_entry: MockConfigEntry,
) -> None:
    """Test there is no switch when the setting can't be Auto."""
    configure_device(
        mock_nad_device,
        {"main.dolby.drc": {"operators": "=+-?", "type": "number"}},
        {"main.dolby.drc": 75},
    )
    await setup_integration(hass, mock_rs232_config_entry)

    assert not er.async_entries_for_config_entry(
        entity_registry, mock_rs232_config_entry.entry_id
    )
