"""Creates Select entities for the NAD Home Assistant integration."""

from datetime import timedelta
from typing import Any, override

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import slugify

from .coordinator import NADCoordinator
from .entity import NADEntity, async_add_nad_entities, handle_nad_action_errors

SCAN_INTERVAL = timedelta(seconds=5)
PARALLEL_UPDATES = 1

_ENTITY_DESCRIPTIONS = [
    SelectEntityDescription(
        key="Main.AutoTrigger",
        translation_key="main_auto_trigger",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.BT.Mode",
        translation_key="main_bt_mode",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.IR.LearningDevice",
        translation_key="main_ir_learning_device",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.ListeningMode.Analog",
        translation_key="main_listening_mode_analog",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.ListeningMode.Dolby.Stereo",
        translation_key="main_listening_mode_dolby_stereo",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.ListeningMode.Dolby.Surround",
        translation_key="main_listening_mode_dolby_surround",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.ListeningMode.DTS.Stereo",
        translation_key="main_listening_mode_dts_stereo",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.ListeningMode.DTS.Surround",
        translation_key="main_listening_mode_dts_surround",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.ListeningMode.PCM.Stereo",
        translation_key="main_listening_mode_pcm_stereo",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.ListeningMode.PCM.Surround",
        translation_key="main_listening_mode_pcm_surround",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.Speaker.Back.Config2",
        translation_key="main_speaker_back_config2",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.Speaker.Center.Config",
        translation_key="main_speaker_center_config",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.Speaker.Front.Config",
        translation_key="main_speaker_front_config",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.Speaker.Surround.Config",
        translation_key="main_speaker_surround_config",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.Trigger1.Out",
        translation_key="main_trigger1_out",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.Trigger2.Out",
        translation_key="main_trigger2_out",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.Trigger3.Out",
        translation_key="main_trigger3_out",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.VFD.Display",
        translation_key="main_vfd_display",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.VFD.Line1",
        translation_key="main_vfd_line1",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.VFD.Line2",
        translation_key="main_vfd_line2",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.Video.Aspect.Mode",
        translation_key="main_video_aspect_mode",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.Video.Aspect.Ratio",
        translation_key="main_video_aspect_ratio",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.Video.Rate",
        translation_key="main_video_rate",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.Video.Resolution",
        translation_key="main_video_resolution",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.VideoMode",
        translation_key="main_video_mode",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(key="Tuner.Band", translation_key="tuner_band"),
    SelectEntityDescription(
        key="Main.Balance",
        translation_key="main_balance",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.Display",
        translation_key="main_display",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    SelectEntityDescription(
        key="Main.VolumeDisplayMode",
        translation_key="main_volume_display_mode",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    *(
        SelectEntityDescription(
            key=f"Source{i}.VolumeControl",
            translation_key="source_volume_control",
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
    """Set up the NAD Select entities."""
    coordinator: NADCoordinator = config_entry.runtime_data

    async_add_nad_entities(
        coordinator,
        Platform.SELECT,
        async_add_entities,
        [
            NADSelect(coordinator, entity_description, config)
            for entity_description in _ENTITY_DESCRIPTIONS
            if (config := coordinator.device.get_setting_config(entity_description.key))
            and config["type"] == "enum"
            and "?" in config["operators"]
            and "=" in config["operators"]
        ],
    )


class NADSelect(NADEntity, SelectEntity):
    """NAD Select."""

    _attr_has_entity_name = True

    _attr_current_option = None

    def __init__(
        self,
        coordinator: NADCoordinator,
        entity_description: SelectEntityDescription,
        config: dict[str, Any],
    ) -> None:
        """Initialize the select."""
        super().__init__(coordinator)

        self._attr_unique_id = (
            f"{coordinator.unique_id}-{entity_description.key.lower()}"
        )

        self.entity_description = entity_description

        # Options are slugified so they can be translated, map them to the values
        self._values = {slugify(value): value for value in config.get("values", [])}
        self._attr_options = list(self._values)

    @property
    @override
    def current_option(self) -> str | None:
        """Return the selected entity option to represent the entity state."""
        value = self._device.get_setting_value(self.entity_description.key)
        return slugify(str(value)) if value else None

    @override
    @handle_nad_action_errors
    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        await self._device.async_change_setting(
            self.entity_description.key, self._values[option]
        )
