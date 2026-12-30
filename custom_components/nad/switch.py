"""Creates Switch entities for the NAD Home Assistant integration."""

from datetime import timedelta
from typing import Any, override

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.components.switch.const import SwitchDeviceClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import NADCoordinator
from .entity import NADEntity, async_add_nad_entities, handle_nad_action_errors

SCAN_INTERVAL = timedelta(seconds=5)
PARALLEL_UPDATES = 1

# A number setting that can also be Auto on some devices
_DOLBY_DRC_AUTO_DESCRIPTION = SwitchEntityDescription(
    key="Main.Dolby.DRC",
    translation_key="main_dolby_drc_auto",
    entity_category=EntityCategory.CONFIG,
    entity_registry_enabled_default=False,
)

_ENTITY_DESCRIPTIONS = [
    SwitchEntityDescription(
        key="Main.Audyssey.DEQ",
        translation_key="main_audyssey_deq",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.AutoSense",
        translation_key="main_auto_sense",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.AutoStandby",
        translation_key="main_auto_standby",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.Bass",
        translation_key="main_bass",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.CEC.Audio",
        translation_key="main_cec_audio",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.CEC.Power",
        translation_key="main_cec_power",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.CEC.Switch",
        translation_key="main_cec_switch",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.ControlStandby",
        translation_key="main_control_standby",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.Dimmer",
        translation_key="main_dimmer",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.Dolby.CenterSpread",
        translation_key="main_dolby_center_spread",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.Dolby.Panorama",
        translation_key="main_dolby_panorama",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.EnhancedBass",
        translation_key="main_enhanced_bass",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.EnhancedStereo.Back",
        translation_key="main_enhanced_stereo_back",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.EnhancedStereo.Center",
        translation_key="main_enhanced_stereo_center",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.EnhancedStereo.Front",
        translation_key="main_enhanced_stereo_front",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.EnhancedStereo.Surround",
        translation_key="main_enhanced_stereo_surround",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.EQ",
        translation_key="main_eq",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.OSD.TempDisplay",
        translation_key="main_osd_temp_display",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.Speaker.Sub",
        translation_key="main_speaker_sub",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.SpeakerA",
        translation_key="main_speaker_a",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.SpeakerB",
        translation_key="main_speaker_b",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(key="Main.Tape1", translation_key="main_tape1"),
    SwitchEntityDescription(
        key="Main.ToneDefeat",
        translation_key="main_tone_defeat",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Tuner.FM.Mute",
        translation_key="tuner_fm_mute",
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.LCD.Display",
        translation_key="main_lcd_display",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SwitchEntityDescription(
        key="Main.Speaker",
        translation_key="main_speaker",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    *(
        SwitchEntityDescription(
            key=f"Source{i}.AnalogBypass",
            translation_key="source_analog_bypass",
            translation_placeholders={"source": str(i)},
            entity_category=EntityCategory.CONFIG,
            entity_registry_enabled_default=False,
        )
        for i in range(1, 17)
    ),
    *(
        SwitchEntityDescription(
            key=f"Source{i}.AutoSense",
            translation_key="source_auto_sense",
            translation_placeholders={"source": str(i)},
            entity_category=EntityCategory.CONFIG,
            entity_registry_enabled_default=False,
        )
        for i in range(1, 17)
    ),
    *(
        SwitchEntityDescription(
            key=f"Source{i}.Enabled",
            translation_key="source_enabled",
            translation_placeholders={"source": str(i)},
            entity_category=EntityCategory.CONFIG,
            entity_registry_enabled_default=False,
        )
        for i in range(1, 17)
    ),
]


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the NAD Switch entities."""
    coordinator: NADCoordinator = config_entry.runtime_data

    entities = [
        NADSwitch(coordinator, entity_description)
        for entity_description in _ENTITY_DESCRIPTIONS
        if (config := coordinator.device.get_setting_config(entity_description.key))
        and config["type"] == "boolean"
        and "?" in config["operators"]
        and "=" in config["operators"]
    ]
    if (
        (
            config := coordinator.device.get_setting_config(
                _DOLBY_DRC_AUTO_DESCRIPTION.key
            )
        )
        and config["type"] == "number"
        and "Auto" in config.get("values", [])
        and "?" in config["operators"]
        and "=" in config["operators"]
    ):
        entities.append(NADAutoSwitch(coordinator, _DOLBY_DRC_AUTO_DESCRIPTION))

    async_add_nad_entities(coordinator, Platform.SWITCH, async_add_entities, entities)


class NADSwitch(NADEntity, SwitchEntity):
    """NAD Switch."""

    _attr_has_entity_name = True
    _attr_device_class = SwitchDeviceClass.SWITCH

    _attr_is_on = None

    def __init__(
        self,
        coordinator: NADCoordinator,
        entity_description: SwitchEntityDescription,
    ) -> None:
        """Initialize the switch."""
        super().__init__(coordinator)

        self._attr_unique_id = (
            f"{coordinator.unique_id}-{entity_description.key.lower()}"
        )

        self.entity_description = entity_description

    @property
    @override
    def is_on(self) -> bool | None:
        """Return True if entity is on."""
        value = self._device.get_setting_value(self.entity_description.key)
        return bool(value) if value is not None else None

    @override
    @handle_nad_action_errors
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the entity on."""
        await self._device.async_change_setting(self.entity_description.key, True)

    @override
    @handle_nad_action_errors
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the entity off."""
        await self._device.async_change_setting(self.entity_description.key, False)


class NADAutoSwitch(NADSwitch):
    """NAD Switch that sets a number setting to Auto.

    The number entity of the setting is unknown while it's Auto.
    """

    _last_number: float | None = None

    @property
    @override
    def is_on(self) -> bool | None:
        """Return True if the setting is Auto."""
        value = self._device.get_setting_value(self.entity_description.key)
        if isinstance(value, int | float):
            self._last_number = value
        return value == "Auto" if value is not None else None

    @override
    @handle_nad_action_errors
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Set the setting to Auto."""
        await self._device.async_change_setting(self.entity_description.key, "Auto")

    @override
    @handle_nad_action_errors
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Set the setting to the last known number, or else to its maximum."""
        number = self._last_number
        if number is None:
            config = self._device.get_setting_config(self.entity_description.key)
            number = config["max"] if config else 0
        await self._device.async_change_setting(self.entity_description.key, number)
