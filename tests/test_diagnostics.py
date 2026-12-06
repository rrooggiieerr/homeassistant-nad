"""Tests for the NAD diagnostics."""

import sys
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.diagnostics import get_diagnostics_for_config_entry
from pytest_homeassistant.typing import ClientSessionGenerator
from zeroconf import BadTypeInNameException

from custom_components.nad.const import CONF_BUILD, CONF_SERIAL_PORT, DOMAIN
from custom_components.nad.diagnostics import (
    _async_dhcp_service_infos,
    _async_get_zeroconf,
    _async_zeroconf_diagnostics,
    _dhcp_diagnostics,
    _redact_mac,
)
from homeassistant.components.diagnostics import REDACTED
from homeassistant.const import CONF_MAC, CONF_MODEL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo

from . import BUILD, MAC_ADDRESS, MODEL, SERIAL_NUMBER, URL, setup_integration

SETTING_VALUES = {
    "Main.Power": True,
    "Main.Volume": -30,
    "Main.Serial": "K25T757A12345",
    "UI.MAC.eth0": "90:56:82:AA:BB:CC",
}


@pytest.mark.usefixtures("mock_connect", "mock_no_platforms")
async def test_diagnostics(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    mock_network_config_entry: MockConfigEntry,
    mock_nad_device: MagicMock,
) -> None:
    """Test the diagnostics, with the serial number and MAC address redacted.

    Of the MAC address the first 3 bytes, of the manufacturer, are kept.
    """
    mock_nad_device.connected = True
    mock_nad_device.sends_updates = True
    mock_nad_device.supported_settings = list(SETTING_VALUES)
    mock_nad_device.get_setting_value.side_effect = SETTING_VALUES.get
    await setup_integration(hass, mock_network_config_entry)

    diagnostics = await get_diagnostics_for_config_entry(
        hass, hass_client, mock_network_config_entry
    )

    assert diagnostics["entry"]["unique_id"] == REDACTED
    assert diagnostics["entry"]["data"][CONF_SERIAL_PORT] == URL
    assert diagnostics["dhcp"] is None
    assert diagnostics["zeroconf"] is None
    assert diagnostics["entry"]["data"]["mac"] == "90:56:82:**:**:**"
    assert diagnostics["device"] == {
        "type": "MagicMock",
        "model": MODEL,
        "build": BUILD,
        "firmware_version": "1.0",
        "serial_number": REDACTED,
        "connected": True,
        "sends_updates": True,
        "zones": None,
    }
    assert diagnostics["settings"] == {
        "Main.Power": True,
        "Main.Volume": -30,
        "Main.Serial": REDACTED,
        "UI.MAC.eth0": "90:56:82:**:**:**",
    }


@pytest.mark.usefixtures("mock_connect", "mock_no_platforms")
async def test_diagnostics_hostname(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    mock_nad_device: MagicMock,
) -> None:
    """Test the part of a NAD hostname that comes from the MAC address is redacted.

    Of the hostname in the URL, and of what DHCP and Zeroconf discovery saw.
    """
    mock_nad_device.connected = True
    mock_nad_device.sends_updates = True
    mock_nad_device.supported_settings = []
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=f"NAD {MODEL}",
        unique_id=SERIAL_NUMBER,
        data={
            CONF_SERIAL_PORT: "socket://NAD1A2B3C.local:23",
            CONF_BUILD: BUILD,
            CONF_MODEL: MODEL,
            CONF_MAC: MAC_ADDRESS,
        },
        version=2,
    )
    hass.config.components.add("dhcp")
    hass.config.components.add("zeroconf")
    service_info = DhcpServiceInfo(
        ip="192.0.2.1", hostname="nadaabbcc", macaddress="905682aabbcc"
    )
    aiozc = MagicMock()
    aiozc.zeroconf.cache.async_all_by_details.return_value = [
        MagicMock(alias="NAD T 758 (nad1a2b3c)._telnet._tcp.local.")
    ]
    zeroconf_info = MagicMock()
    zeroconf_info.load_from_cache.return_value = True
    zeroconf_info.name = "NAD T 758 (nad1a2b3c)._telnet._tcp.local."
    zeroconf_info.server = "nad1a2b3c.local."
    zeroconf_info.port = 23
    zeroconf_info.parsed_addresses.return_value = ["192.0.2.1"]
    zeroconf_info.properties = {b"key": b"value"}
    await setup_integration(hass, entry)

    with (
        patch(
            "custom_components.nad.diagnostics._async_dhcp_service_infos",
            return_value=[service_info],
        ),
        patch(
            "custom_components.nad.diagnostics._async_get_zeroconf",
            return_value=aiozc,
        ),
        patch("zeroconf.asyncio.AsyncServiceInfo", return_value=zeroconf_info),
    ):
        diagnostics = await get_diagnostics_for_config_entry(hass, hass_client, entry)

    assert diagnostics["entry"]["data"][CONF_SERIAL_PORT] == (
        "socket://NAD******.local:23"
    )
    assert diagnostics["dhcp"] == {
        "hostname": "nad******",
        "macaddress": "90:56:82:**:**:**",
    }
    assert diagnostics["zeroconf"] == [
        {
            "name": "NAD T 758 (nad******)._telnet._tcp.local.",
            "server": "nad******.local.",
            "port": 23,
            "addresses": ["192.0.2.1"],
            "properties": {"key": "value"},
        }
    ]


@pytest.mark.parametrize(
    ("mac", "expected"),
    [
        (None, None),
        ("", ""),
        ("90-56-82-AA-BB-CC", "90:56:82:**:**:**"),
        ("905682aabbcc", "90:56:82:**:**:**"),
        ("not a MAC address", REDACTED),
    ],
)
def test_redact_mac(mac: Any, expected: Any) -> None:
    """Test a MAC address is redacted, except for its first 3 bytes."""
    assert _redact_mac(mac) == expected


async def test_dhcp_diagnostics_not_discovered(hass: HomeAssistant) -> None:
    """Test there are no DHCP diagnostics when DHCP didn't see the device."""
    hass.config.components.add("dhcp")
    other = DhcpServiceInfo(ip="192.0.2.2", hostname="other", macaddress="001122334455")

    with patch(
        "custom_components.nad.diagnostics._async_dhcp_service_infos",
        return_value=[other],
    ):
        assert _dhcp_diagnostics(hass, MAC_ADDRESS) is None


async def test_zeroconf_diagnostics_without_host(hass: HomeAssistant) -> None:
    """Test there are no Zeroconf diagnostics for a URL without a host."""
    hass.config.components.add("zeroconf")

    assert await _async_zeroconf_diagnostics(hass, "/dev/ttyUSB1") is None


async def test_zeroconf_diagnostics_skips_other_services(hass: HomeAssistant) -> None:
    """Test services that can't be loaded or are of another device are skipped."""
    hass.config.components.add("zeroconf")
    aiozc = MagicMock()
    aiozc.zeroconf.cache.async_all_by_details.return_value = [
        MagicMock(alias=None),
        MagicMock(alias="bad"),
        MagicMock(alias="not cached"),
        MagicMock(alias="other device"),
    ]

    def _service_info(type_: str, name: str) -> MagicMock:
        if name == "bad":
            raise BadTypeInNameException
        info = MagicMock()
        info.load_from_cache.return_value = name != "not cached"
        info.server = "other.local."
        info.parsed_addresses.return_value = ["192.0.2.2"]
        return info

    with (
        patch(
            "custom_components.nad.diagnostics._async_get_zeroconf",
            return_value=aiozc,
        ),
        patch("zeroconf.asyncio.AsyncServiceInfo", side_effect=_service_info),
    ):
        assert await _async_zeroconf_diagnostics(hass, URL) == []


async def test_discovery_imports(hass: HomeAssistant) -> None:
    """Test the DHCP and Zeroconf helpers import from the loaded integrations."""
    aiozc = MagicMock()
    dhcp = MagicMock(async_discovered_service_info=MagicMock(return_value=[]))
    zeroconf = MagicMock(async_get_async_instance=AsyncMock(return_value=aiozc))

    with patch.dict(
        sys.modules,
        {
            "homeassistant.components.dhcp": dhcp,
            "homeassistant.components.zeroconf": zeroconf,
        },
    ):
        assert _async_dhcp_service_infos(hass) == []
        assert await _async_get_zeroconf(hass) is aiozc
