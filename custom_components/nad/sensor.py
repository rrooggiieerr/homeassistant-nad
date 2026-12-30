"""Creates Sensor entities for the NAD Home Assistant integration."""

from datetime import timedelta
from typing import Any, override

from nad_serial import NADAmplifier

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    EntityCategory,
    Platform,
    UnitOfFrequency,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import slugify

from .coordinator import NADCoordinator
from .entity import NADEntity, async_add_nad_entities

SCAN_INTERVAL = timedelta(seconds=5)
PARALLEL_UPDATES = 1

_ENTITY_DESCRIPTIONS = [
    *(
        SensorEntityDescription(
            key=f"Dirac{i}.Name",
            translation_key="dirac_name",
            translation_placeholders={"filter": str(i)},
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
        )
        for i in range(1, 6)
    ),
    *(
        SensorEntityDescription(
            key=f"Dirac{i}.State",
            translation_key="dirac_state",
            translation_placeholders={"filter": str(i)},
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
        )
        for i in range(1, 6)
    ),
    SensorEntityDescription(
        key="DSP.Version",
        translation_key="dsp_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Main.Audio.Channels",
        translation_key="main_audio_channels",
    ),
    SensorEntityDescription(
        key="Main.Audio.CODEC",
        translation_key="main_audio_codec",
    ),
    SensorEntityDescription(
        key="Main.Audio.Rate",
        translation_key="main_audio_rate",
        device_class=SensorDeviceClass.FREQUENCY,
        native_unit_of_measurement=UnitOfFrequency.KILOHERTZ,
        suggested_display_precision=0,
    ),
    SensorEntityDescription(
        key="Main.Video.Bits",
        translation_key="main_video_bits",
    ),
    SensorEntityDescription(
        key="Main.Video.Color",
        translation_key="main_video_color",
    ),
    SensorEntityDescription(
        key="Main.Video.Resolution",
        translation_key="main_video_resolution",
    ),
    SensorEntityDescription(
        key="Tuner.DAB.DLS",
        translation_key="tuner_dab_dls",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Tuner.DAB.Service",
        translation_key="tuner_dab_service",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Tuner.FM.RDSName",
        translation_key="tuner_fm_rdsname",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Tuner.FM.RDSText",
        translation_key="tuner_fm_rdstext",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Tuner.XM.ChannelName",
        translation_key="tuner_xm_channel_name",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Tuner.XM.Name",
        translation_key="tuner_xm_name",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Tuner.XM.Title",
        translation_key="tuner_xm_title",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="UART.Version",
        translation_key="uart_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="FPGA.Version",
        translation_key="fpga_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Main.BT.Codec",
        translation_key="main_bt_codec",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Main.BT.Device",
        translation_key="main_bt_device",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Main.BT.SinkDevice",
        translation_key="main_bt_sink_device",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Main.BT.Status",
        translation_key="main_bt_status",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Main.BT.Version",
        translation_key="main_bt_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Main.BT.WorkMode",
        translation_key="main_bt_work_mode",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Main.Temp.Amp.Left",
        translation_key="main_temp_amp_left",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Main.Temp.Amp.Right",
        translation_key="main_temp_amp_right",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="Main.VFD.Version",
        translation_key="main_vfd_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    *(
        SensorEntityDescription(
            key=f"Source{i}.Input",
            translation_key="source_input",
            translation_placeholders={"source": str(i)},
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
        )
        for i in range(1, 17)
    ),
    *(
        SensorEntityDescription(
            key=f"Source{i}.Slot",
            translation_key="source_slot",
            translation_placeholders={"source": str(i)},
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
        )
        for i in range(1, 17)
    ),
    SensorEntityDescription(
        key="UI.IP",
        translation_key="ui_ip",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="UI.LCDVersion",
        translation_key="ui_lcd_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="UI.MAC.eth0",
        translation_key="ui_mac_eth0",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="UI.MAC.wlan0",
        translation_key="ui_mac_wlan0",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="UI.VERSION",
        translation_key="ui_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
]


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the NAD Sensor entities."""
    coordinator: NADCoordinator = config_entry.runtime_data
    device = coordinator.device
    # On an amplifier with a tuner, i.e. a receiver, the media player shows what the
    # tuner plays. A tuner on its own has no media player.
    has_media_player = isinstance(device, NADAmplifier)

    async_add_nad_entities(
        coordinator,
        Platform.SENSOR,
        async_add_entities,
        [
            NADSensor(coordinator, entity_description, config)
            for entity_description in _ENTITY_DESCRIPTIONS
            if not (has_media_player and entity_description.key.startswith("Tuner."))
            and (config := device.get_setting_config(entity_description.key))
            and config["type"] in ("enum", "number", "string")
            and "?" in config["operators"]
            and "=" not in config["operators"]
        ],
    )


class NADSensor(NADEntity, SensorEntity):
    """NAD Sensor."""

    _attr_has_entity_name = True
    _attr_native_value = None

    def __init__(
        self,
        coordinator: NADCoordinator,
        entity_description: SensorEntityDescription,
        config: dict[str, Any],
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)

        self._attr_unique_id = (
            f"{coordinator.unique_id}-{entity_description.key.lower()}"
        )

        self.entity_description = entity_description

        if config["type"] == "enum":
            # Options are slugified so they can be translated
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = [slugify(value) for value in config.get("values", [])]

    @property
    @override
    def native_value(self) -> Any:
        """Return the value reported by the sensor."""
        value = self._device.get_setting_value(self.entity_description.key)
        if self.options is None:
            if self.native_unit_of_measurement and not isinstance(value, int | float):
                # A number setting can also have a text, e.g. Auto
                return None
            return value
        option = slugify(str(value)) if value else None
        return option if option in self.options else None
