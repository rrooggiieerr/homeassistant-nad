"""Diagnostics support for the NAD integration."""

import re
from typing import Any
from urllib.parse import urlsplit

from nad_serial import NADMultiZoneAmplifier

from homeassistant.components.diagnostics import REDACTED, async_redact_data
from homeassistant.const import CONF_MAC
from homeassistant.core import HomeAssistant
from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo

from .const import CONF_SERIAL_PORT
from .coordinator import NADConfigEntry

# The serial number is also the unique id of the config entry
TO_REDACT = {"serial_number", "unique_id", "Main.Serial", "Main.SerialNumber"}
# Of a MAC address only the manufacturer part, the first 3 bytes, is kept, to debug
# the DHCP discovery of the manifest
MAC_SETTINGS = ("UI.MAC.eth0", "UI.MAC.wlan0")
# NAD devices use a name like nad1a2b3c, of which the hexadecimal digits are the end
# of the MAC address. The manifest matches on nad and these digits.
NAD_NAME_PATTERN = re.compile(r"\b(nad)[0-9a-f]{6}", re.IGNORECASE)

# The service type of the Zeroconf discovery in the manifest
ZEROCONF_TYPE = "_telnet._tcp.local."
CLASS_IN = 1
TYPE_PTR = 12


def _redact_mac(mac: Any) -> Any:
    """Redact a MAC address, except for its first 3 bytes."""
    if not isinstance(mac, str) or not mac:
        return mac
    digits = re.sub(r"[^0-9a-f]", "", mac.lower())
    if len(digits) != 12:
        return REDACTED
    return ":".join([digits[0:2], digits[2:4], digits[4:6], "**", "**", "**"])


def _redact_nad_names(text: str) -> str:
    """Redact the part of NAD names, like nad1a2b3c, from the MAC address.

    E.g. in a hostname, URL or Zeroconf service name. Other names are kept as they
    are.
    """
    return NAD_NAME_PATTERN.sub(r"\1******", text)


def _async_dhcp_service_infos(hass: HomeAssistant) -> list[DhcpServiceInfo]:
    """Return the devices DHCP discovery saw.

    Imported here, the DHCP integration and its requirements are only available
    when it's loaded.
    """
    from homeassistant.components.dhcp import async_discovered_service_info  # noqa: PLC0415

    return async_discovered_service_info(hass)


async def _async_get_zeroconf(hass: HomeAssistant) -> Any:
    """Return the shared Zeroconf instance.

    Imported here, the Zeroconf integration and its requirements are only available
    when it's loaded.
    """
    from homeassistant.components.zeroconf import async_get_async_instance  # noqa: PLC0415

    return await async_get_async_instance(hass)


def _dhcp_diagnostics(hass: HomeAssistant, mac: str) -> dict[str, Any] | None:
    """Return what DHCP discovery saw of the device, to debug the manifest."""
    if "dhcp" not in hass.config.components:
        return None
    digits = re.sub(r"[^0-9a-f]", "", mac.lower())
    for service_info in _async_dhcp_service_infos(hass):
        if re.sub(r"[^0-9a-f]", "", service_info.macaddress.lower()) == digits:
            return {
                "hostname": _redact_nad_names(service_info.hostname),
                "macaddress": _redact_mac(service_info.macaddress),
            }
    return None


async def _async_zeroconf_diagnostics(
    hass: HomeAssistant, url: str
) -> list[dict[str, Any]] | None:
    """Return what Zeroconf discovery saw of the device, to debug the manifest.

    Only the services in the Zeroconf cache, nothing is sent on the network.
    """
    if "zeroconf" not in hass.config.components:
        return None
    if not (host := urlsplit(url).hostname):
        return None

    # The Zeroconf integration is loaded, so its requirements are available
    from zeroconf import BadTypeInNameException  # noqa: PLC0415
    from zeroconf.asyncio import AsyncServiceInfo  # noqa: PLC0415

    aiozc = await _async_get_zeroconf(hass)
    services = []
    for record in aiozc.zeroconf.cache.async_all_by_details(
        ZEROCONF_TYPE, TYPE_PTR, CLASS_IN
    ):
        # The records are pointers to the service names
        if not isinstance(alias := getattr(record, "alias", None), str):
            continue
        try:
            info = AsyncServiceInfo(ZEROCONF_TYPE, alias)
        except BadTypeInNameException:
            continue
        if not info.load_from_cache(aiozc.zeroconf):
            continue
        server = (info.server or "").rstrip(".").lower()
        if host not in info.parsed_addresses() and host != server:
            continue
        services.append(
            {
                "name": _redact_nad_names(info.name),
                "server": _redact_nad_names(info.server) if info.server else None,
                "port": info.port,
                "addresses": info.parsed_addresses(),
                "properties": {
                    key.decode(errors="replace"): (
                        value.decode(errors="replace") if value is not None else None
                    )
                    for key, value in info.properties.items()
                },
            }
        )
    return services


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: NADConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    device = entry.runtime_data.device
    zones = device.zones if isinstance(device, NADMultiZoneAmplifier) else None

    diagnostics: dict[str, Any] = async_redact_data(
        {
            "entry": entry.as_dict(),
            "device": {
                "type": type(device).__name__,
                "model": device.model,
                "build": device.build,
                "firmware_version": device.firmware_version,
                "serial_number": device.serial_number,
                "connected": device.connected,
                "sends_updates": device.sends_updates,
                "zones": [zone.zone_number for zone in zones] if zones else None,
            },
            "settings": {
                setting: device.get_setting_value(setting)
                for setting in device.supported_settings
            },
        },
        TO_REDACT,
    )
    entry_data = diagnostics["entry"]["data"]
    if isinstance(url := entry.data.get(CONF_SERIAL_PORT), str):
        entry_data[CONF_SERIAL_PORT] = _redact_nad_names(url)
        diagnostics["zeroconf"] = await _async_zeroconf_diagnostics(hass, url)
    if mac := entry.data.get(CONF_MAC):
        entry_data[CONF_MAC] = _redact_mac(mac)
        diagnostics["dhcp"] = _dhcp_diagnostics(hass, mac)
    settings = diagnostics["settings"]
    for setting in MAC_SETTINGS:
        if setting in settings:
            settings[setting] = _redact_mac(settings[setting])

    return diagnostics
