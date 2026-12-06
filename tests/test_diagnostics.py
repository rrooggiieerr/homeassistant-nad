"""Tests for the NAD diagnostics."""

from unittest.mock import MagicMock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.diagnostics import get_diagnostics_for_config_entry
from pytest_homeassistant.typing import ClientSessionGenerator

from custom_components.nad.const import CONF_BUILD, CONF_SERIAL_PORT, DOMAIN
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
