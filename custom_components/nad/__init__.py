"""The NAD Device component."""

import logging
from typing import Any

from nad_serial import NADDevice
from nad_serial.exceptions import NADBaseError, NADModelNotReportedError

from homeassistant.config_entries import SOURCE_IMPORT
from homeassistant.const import CONF_HOST, CONF_MODEL, CONF_PORT, CONF_TYPE, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import slugify

from .const import CONF_BUILD, CONF_SERIAL_PORT, DOMAIN
from .coordinator import NADConfigEntry, NADCoordinator
from .services import async_setup_services

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.MEDIA_PLAYER,
    Platform.NUMBER,
    Platform.SWITCH,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.TEXT,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the NAD integration."""
    async_setup_services(hass)
    return True


@callback
def _async_migrate_to_serial_number(
    hass: HomeAssistant, entry: NADConfigEntry, serial: str
) -> None:
    """Move an entry, its entities and devices from entry_id to the serial number."""
    if any(
        other.unique_id == serial
        for other in hass.config_entries.async_entries(DOMAIN)
        if other.entry_id != entry.entry_id
    ):
        return

    old = entry.entry_id

    entity_registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(entity_registry, old):
        if entity.unique_id == old or entity.unique_id.startswith(
            (f"{old}-", f"{old}_")
        ):
            entity_registry.async_update_entity(
                entity.entity_id, new_unique_id=serial + entity.unique_id[len(old) :]
            )

    def _new_identifiers(identifiers: set[tuple[str, str]]) -> set[tuple[str, str]]:
        """Return the identifiers with the entry_id replaced by the serial number."""
        return {
            (domain, serial + ident[len(old) :])
            if domain == DOMAIN and ident.startswith(old)
            else (domain, ident)
            for domain, ident in identifiers
        }

    device_registry = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(device_registry, old):
        new_identifiers = _new_identifiers(device.identifiers)
        if new_identifiers != device.identifiers:
            device_registry.async_update_device(
                device.id, new_identifiers=new_identifiers
            )
    # The zones are child devices, which aren't among the entries above
    for child in dr.async_child_entries_for_config_entry(device_registry, old):
        new_identifiers = _new_identifiers(child.identifiers)
        if new_identifiers != child.identifiers:
            device_registry.async_update_child_device(
                child.id, new_identifiers=new_identifiers
            )

    hass.config_entries.async_update_entry(entry, unique_id=serial)


async def async_setup_entry(hass: HomeAssistant, entry: NADConfigEntry) -> None:
    """Set up NAD device from a config entry."""
    if entry.version == 1:
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="binary_protocol_not_supported",
        )

    url = entry.data[CONF_SERIAL_PORT]
    build = entry.data.get(CONF_BUILD)
    model = entry.data.get(CONF_MODEL)

    model_issue_id = f"model_not_reported_{entry.entry_id}"

    try:
        device = await NADDevice.async_connect(url, build_hint=build or model)
    except NADModelNotReportedError as ex:
        # The model isn't known either, let the user enter it
        ir.async_create_issue(
            hass,
            DOMAIN,
            model_issue_id,
            config_entry_id=entry.entry_id,
            data={"entry_id": entry.entry_id},
            is_fixable=True,
            issue_domain=DOMAIN,
            severity=ir.IssueSeverity.ERROR,
            translation_key="model_not_reported",
            translation_placeholders={"title": entry.title or "NAD"},
        )
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="model_not_reported",
        ) from ex
    except NADBaseError as ex:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="cannot_connect",
            translation_placeholders={"url": url},
        ) from ex

    ir.async_delete_issue(hass, DOMAIN, model_issue_id)

    if (
        (
            device.serial_number
            and entry.unique_id
            and device.serial_number != entry.unique_id
        )
        or (build and device.build != build)
        or (model and device.model != model)
    ):
        await device.async_disconnect()
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="not_same_device",
        )

    if entry.unique_id is None and (serial := device.serial_number):
        _async_migrate_to_serial_number(hass, entry, serial)

    if build is None or model is None:
        hass.config_entries.async_update_entry(
            entry,
            title=entry.title or device.name,
            data={**entry.data, CONF_BUILD: device.build, CONF_MODEL: device.model},
        )

    entry.runtime_data = NADCoordinator(hass, entry, device)

    if entry.source == SOURCE_IMPORT:
        er.async_get(hass).async_get_or_create(
            Platform.MEDIA_PLAYER,
            DOMAIN,
            entry.runtime_data.unique_id,
            config_entry=entry,
            suggested_object_id=slugify(entry.title),
        )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    _async_remove_leftover_entities(hass, entry)


@callback
def _async_remove_leftover_entities(hass: HomeAssistant, entry: NADConfigEntry) -> None:
    """Remove the entities that the platforms no longer add.

    E.g. when an entity is no longer created for the device model. Only entities of
    the platforms that were set up are removed: a platform that failed doesn't add
    its entities, which shouldn't be removed for that.
    """
    added_unique_ids = entry.runtime_data.added_unique_ids
    entity_registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(entity_registry, entry.entry_id):
        if (
            entity.platform == DOMAIN
            and entity.domain in added_unique_ids
            and entity.unique_id not in added_unique_ids[entity.domain]
        ):
            _LOGGER.debug("Removing %s, which is no longer provided", entity.entity_id)
            entity_registry.async_remove(entity.entity_id)


async def async_unload_entry(hass: HomeAssistant, entry: NADConfigEntry) -> None:
    """Unload a config entry."""
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)


async def async_migrate_entry(hass: HomeAssistant, entry: NADConfigEntry) -> None:
    """Migrate old config entries."""
    if entry.version > 2:
        # Downgrade from a future version
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="downgrade_not_supported",
        )

    if entry.version == 1:
        conf_type = entry.data.get(CONF_TYPE)

        if conf_type == "TCP":
            # Binary protocol, not supported
            ir.async_create_issue(
                hass,
                DOMAIN,
                f"binary_protocol_not_supported_{entry.entry_id}",
                config_entry_id=entry.entry_id,
                is_fixable=False,
                issue_domain=DOMAIN,
                severity=ir.IssueSeverity.ERROR,
                translation_key="binary_protocol_not_supported",
                translation_placeholders={"title": entry.title},
            )
            return

        if conf_type is None:
            # Data is already in the current format
            hass.config_entries.async_update_entry(entry, version=2, minor_version=2)
            return

        entry_id = entry.entry_id

        if conf_type == "Telnet":
            url = f"socket://{entry.data[CONF_HOST]}:{entry.data[CONF_PORT]}"
        else:
            url = entry.data[CONF_SERIAL_PORT]

        @callback
        def _migrate_entity(entity: er.RegistryEntry) -> dict[str, Any] | None:
            """Migrate the v1 media player unique ids."""
            if entity.unique_id == f"{entry_id}-mediaplayer-main":
                return {"new_unique_id": entry_id}
            if entity.unique_id.startswith(f"{entry_id}-mediaplayer-zone"):
                zone = entity.unique_id.removeprefix(f"{entry_id}-mediaplayer-zone")
                return {"new_unique_id": f"{entry_id}_zone{zone}"}
            # {entry_id}-{key} is unchanged
            return None

        await er.async_migrate_entries(hass, entry_id, _migrate_entity)

        # Drop the (nad, serial_port) identifier, keep (nad, entry_id)
        device_registry = dr.async_get(hass)
        if device := device_registry.async_get_device_by_identifier(
            (DOMAIN, entry_id), entry_id
        ):
            device_registry.async_update_device(
                device.id, new_identifiers={(DOMAIN, entry_id)}
            )

        hass.config_entries.async_update_entry(
            entry,
            data={CONF_SERIAL_PORT: url},
            options={},
            unique_id=None,
            version=2,
            minor_version=2,
        )
        return

    if entry.minor_version < 2:
        # Some devices, e.g. the T747, report Unknown as their build. Remove it, also
        # from the title. The setup stores the real build and model, and the title.
        data = {
            key: value
            for key, value in entry.data.items()
            if key not in (CONF_BUILD, CONF_MODEL) or value != "Unknown"
        }
        hass.config_entries.async_update_entry(
            entry,
            title="" if entry.title == "NAD Unknown" else entry.title,
            data=data,
            minor_version=2,
        )
