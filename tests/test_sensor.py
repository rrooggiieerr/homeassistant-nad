"""Tests for the NAD sensors."""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

from nad_serial import NADReceiver, NADTuner
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.nad.const import DOMAIN
from homeassistant.components.sensor import (
    ATTR_OPTIONS,
    DOMAIN as SENSOR_DOMAIN,
    SensorDeviceClass,
)
from homeassistant.const import ATTR_DEVICE_CLASS, STATE_UNKNOWN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import SERIAL_NUMBER, configure_device, push_update, setup_integration

SETTING_CONFIGS = {
    "dsp.version": {"operators": "?", "type": "string"},
    "tuner.fm.rdsname": {"operators": "?", "poll": True, "type": "string"},
}


@pytest.fixture(autouse=True)
def mock_sensor_platform() -> Generator[None]:
    """Only set up the sensor platform."""
    with patch("custom_components.nad.PLATFORMS", [Platform.SENSOR]):
        yield


@pytest.mark.usefixtures("mock_connect")
@pytest.mark.parametrize(
    ("device_class", "tuner_sensors"), [(NADReceiver, False), (NADTuner, True)]
)
async def test_tuner_sensors(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_rs232_config_entry: MockConfigEntry,
    mock_nad_device: MagicMock,
    device_class: type,
    tuner_sensors: bool,
) -> None:
    """Test the tuner sensors are only created for a tuner without media player.

    On a receiver the media player shows what the tuner plays.
    """
    mock_nad_device.__class__ = device_class
    mock_nad_device.get_setting_config.side_effect = lambda setting: (
        SETTING_CONFIGS.get(setting.lower())
    )
    mock_nad_device.get_setting_value.return_value = None
    mock_nad_device.sends_updates = True
    mock_nad_device.async_request_settings = AsyncMock()

    await setup_integration(hass, mock_rs232_config_entry)

    assert entity_registry.async_get_entity_id(
        SENSOR_DOMAIN, DOMAIN, f"{SERIAL_NUMBER}-dsp.version"
    )
    assert (
        entity_registry.async_get_entity_id(
            SENSOR_DOMAIN, DOMAIN, f"{SERIAL_NUMBER}-tuner.fm.rdsname"
        )
        is not None
    ) is tuner_sensors


@pytest.mark.usefixtures("mock_connect")
async def test_leftover_entities_removed(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_rs232_config_entry: MockConfigEntry,
    mock_nad_device: MagicMock,
) -> None:
    """Test entities that are no longer added are removed.

    Only those of the platforms that were set up.
    """
    mock_nad_device.__class__ = NADReceiver
    mock_nad_device.get_setting_config.side_effect = lambda setting: (
        SETTING_CONFIGS.get(setting.lower())
    )
    mock_nad_device.get_setting_value.return_value = None
    mock_nad_device.sends_updates = True
    mock_nad_device.async_request_settings = AsyncMock()
    mock_rs232_config_entry.add_to_hass(hass)
    leftover = entity_registry.async_get_or_create(
        SENSOR_DOMAIN,
        DOMAIN,
        f"{SERIAL_NUMBER}-tuner.fm.rdsname",
        config_entry=mock_rs232_config_entry,
    )
    other_platform = entity_registry.async_get_or_create(
        "switch",
        DOMAIN,
        f"{SERIAL_NUMBER}-main.speakera",
        config_entry=mock_rs232_config_entry,
    )

    assert await hass.config_entries.async_setup(mock_rs232_config_entry.entry_id)
    await hass.async_block_till_done()

    assert entity_registry.async_get(leftover.entity_id) is None
    assert entity_registry.async_get(other_platform.entity_id) is not None
    assert entity_registry.async_get_entity_id(
        SENSOR_DOMAIN, DOMAIN, f"{SERIAL_NUMBER}-dsp.version"
    )


@pytest.mark.usefixtures("mock_connect", "entity_registry_enabled_by_default")
async def test_state(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_rs232_config_entry: MockConfigEntry,
    mock_nad_device: MagicMock,
) -> None:
    """Test the sensor shows the value of the setting."""
    mock_nad_device.__class__ = NADReceiver
    mock_nad_device.get_setting_config.side_effect = lambda setting: (
        SETTING_CONFIGS.get(setting.lower())
    )
    mock_nad_device.get_setting_value.side_effect = lambda setting: (
        "1.2.3" if setting.lower() == "dsp.version" else None
    )
    mock_nad_device.sends_updates = True
    mock_nad_device.async_request_settings = AsyncMock()

    await setup_integration(hass, mock_rs232_config_entry)

    entity_id = entity_registry.async_get_entity_id(
        SENSOR_DOMAIN, DOMAIN, f"{SERIAL_NUMBER}-dsp.version"
    )
    assert entity_id
    assert (state := hass.states.get(entity_id))
    assert state.state == "1.2.3"


@pytest.mark.usefixtures("mock_connect", "entity_registry_enabled_by_default")
async def test_enum_state(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_rs232_config_entry: MockConfigEntry,
    mock_nad_device: MagicMock,
) -> None:
    """Test a read-only enum setting is a sensor, with slugified options."""
    setting = "Main.Video.Resolution"
    setting_values: dict[str, Any] = {setting.lower(): "1920x1080p24"}
    configure_device(
        mock_nad_device,
        {
            setting.lower(): {
                "operators": "?",
                "type": "enum",
                "values": ["1280x720p50", "1920x1080p24"],
            }
        },
        setting_values,
    )
    await setup_integration(hass, mock_rs232_config_entry)

    entity_id = entity_registry.async_get_entity_id(
        SENSOR_DOMAIN, DOMAIN, f"{SERIAL_NUMBER}-{setting.lower()}"
    )
    assert entity_id
    assert (state := hass.states.get(entity_id))
    assert state.state == "1920x1080p24"
    assert state.attributes[ATTR_DEVICE_CLASS] == SensorDeviceClass.ENUM
    assert state.attributes[ATTR_OPTIONS] == ["1280x720p50", "1920x1080p24"]

    # Without a value, and with one that isn't one of the values of the setting
    for value in (None, "640x480p60"):
        await push_update(hass, mock_nad_device, setting_values, setting, value)
        assert (state := hass.states.get(entity_id))
        assert state.state == STATE_UNKNOWN


@pytest.mark.usefixtures("mock_connect", "entity_registry_enabled_by_default")
async def test_number_with_text(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_rs232_config_entry: MockConfigEntry,
    mock_nad_device: MagicMock,
) -> None:
    """Test a sensor with a unit is unknown when the number setting has a text."""
    setting = "Main.Audio.Rate"
    setting_values: dict[str, Any] = {setting.lower(): 48}
    configure_device(
        mock_nad_device,
        {setting.lower(): {"operators": "?", "type": "number", "values": ["Auto"]}},
        setting_values,
    )
    await setup_integration(hass, mock_rs232_config_entry)

    entity_id = entity_registry.async_get_entity_id(
        SENSOR_DOMAIN, DOMAIN, f"{SERIAL_NUMBER}-{setting.lower()}"
    )
    assert entity_id
    assert (state := hass.states.get(entity_id))
    assert state.state == "48"

    await push_update(hass, mock_nad_device, setting_values, setting, "Auto")
    assert (state := hass.states.get(entity_id))
    assert state.state == STATE_UNKNOWN
