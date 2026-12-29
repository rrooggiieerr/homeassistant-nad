"""Tests for the NAD config entry setup and migration."""

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

from nad_serial.exceptions import NADConnectionError
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.nad.const import CONF_BUILD, CONF_SERIAL_PORT, DOMAIN
from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntryState
from homeassistant.const import CONF_MODEL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)

from . import (
    BUILD,
    HOST,
    MODEL,
    SERIAL_NUMBER,
    SERIAL_PORT,
    URL,
    configure_device,
    setup_integration,
)

# The settings of each source of a C368, by lowercase name, with their platform
SOURCE_SETTINGS: dict[str, tuple[Platform, dict[str, Any]]] = {
    "enabled": (Platform.SWITCH, {"operators": "=+-?", "type": "boolean"}),
    "input": (Platform.SENSOR, {"operators": "?", "type": "string"}),
    "name": (Platform.TEXT, {"operators": "=?", "type": "string"}),
    "slot": (Platform.SENSOR, {"operators": "?", "type": "number"}),
    "volumecontrol": (
        Platform.SELECT,
        {"operators": "=+-?", "type": "enum", "values": ["Variable", "Fixed"]},
    ),
    "volumefixed": (
        Platform.NUMBER,
        {"max": 12, "min": -80, "operators": "=+-?", "step": 0.5, "type": "number"},
    ),
}


def _add_v1_config_entry(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
    data: dict,
    unique_id: str,
) -> tuple[MockConfigEntry, str, str]:
    """Add a v1 config entry with a device and entities."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=1,
        minor_version=1,
        title=f"NAD {MODEL}",
        unique_id=unique_id,
        data=data,
        options={"min_volume": -92, "max_volume": -20, "volume_step": 4},
    )
    entry.add_to_hass(hass)

    identifiers = {(DOMAIN, entry.entry_id)}
    if CONF_SERIAL_PORT in data:
        identifiers.add((DOMAIN, data[CONF_SERIAL_PORT]))
    device_registry.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers=identifiers
    )

    media_player = entity_registry.async_get_or_create(
        "media_player",
        DOMAIN,
        f"{entry.entry_id}-mediaplayer-main",
        config_entry=entry,
    )
    switch = entity_registry.async_get_or_create(
        "switch", DOMAIN, f"{entry.entry_id}-main.speakera", config_entry=entry
    )
    return entry, media_player.entity_id, switch.entity_id


@pytest.mark.usefixtures("mock_connect", "mock_no_platforms")
@pytest.mark.parametrize(
    ("data", "old_unique_id", "expected_url"),
    [
        ({"type": "RS232", "serial_port": SERIAL_PORT}, SERIAL_PORT, SERIAL_PORT),
        (
            {"type": "Telnet", "host": HOST, "port": 23},
            HOST,
            URL,
        ),
    ],
)
async def test_migrate_v1(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
    data: dict,
    old_unique_id: str,
    expected_url: str,
) -> None:
    """Test migrating a v1 config entry for a device with serial number."""
    entry, media_player_id, switch_id = _add_v1_config_entry(
        hass, device_registry, entity_registry, data, old_unique_id
    )

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert entry.version == 2
    assert entry.minor_version == 2
    assert entry.unique_id == SERIAL_NUMBER
    assert entry.data == {
        CONF_SERIAL_PORT: expected_url,
        CONF_BUILD: BUILD,
        CONF_MODEL: MODEL,
    }
    assert entry.options == {}

    # Same entity_ids, new unique ids
    assert entity_registry.async_get(media_player_id).unique_id == SERIAL_NUMBER
    assert (
        entity_registry.async_get(switch_id).unique_id
        == f"{SERIAL_NUMBER}-main.speakera"
    )

    # One device, identified by the serial number
    devices = dr.async_entries_for_config_entry(device_registry, entry.entry_id)
    assert len(devices) == 1
    assert devices[0].identifiers == {(DOMAIN, SERIAL_NUMBER)}


@pytest.mark.usefixtures("mock_connect", "mock_no_platforms")
async def test_migrate_v1_no_serial_number(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
    mock_nad_device: MagicMock,
) -> None:
    """Test migrating a v1 config entry for a device without a serial number."""
    mock_nad_device.serial_number = None
    entry, media_player_id, switch_id = _add_v1_config_entry(
        hass,
        device_registry,
        entity_registry,
        {"type": "RS232", "serial_port": SERIAL_PORT},
        SERIAL_PORT,
    )

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.version == 2
    assert entry.minor_version == 2
    assert entry.unique_id is None
    assert entity_registry.async_get(media_player_id).unique_id == entry.entry_id
    assert (
        entity_registry.async_get(switch_id).unique_id
        == f"{entry.entry_id}-main.speakera"
    )
    devices = dr.async_entries_for_config_entry(device_registry, entry.entry_id)
    assert devices[0].identifiers == {(DOMAIN, entry.entry_id)}


@pytest.mark.usefixtures("mock_no_platforms")
async def test_migrate_v1_tcp(
    hass: HomeAssistant,
    issue_registry: ir.IssueRegistry,
    mock_connect: AsyncMock,
) -> None:
    """Test that a v1 config entry stays at v1 and raises an issue when type is TCP."""
    data = {"type": "TCP", "host": HOST}
    entry = MockConfigEntry(
        domain=DOMAIN, version=1, minor_version=1, unique_id=HOST, data=data
    )
    entry.add_to_hass(hass)

    assert not await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert entry.version == 1
    assert entry.data == data
    mock_connect.assert_not_awaited()

    issue_id = f"binary_protocol_not_supported_{entry.entry_id}"
    issue = issue_registry.async_get_issue(DOMAIN, issue_id)
    assert issue
    assert issue.config_entry_id == entry.entry_id

    # Removing the entry removes the issue, as it belongs to the entry
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert not issue_registry.async_get_issue(DOMAIN, issue_id)


async def test_migrate_future_version(hass: HomeAssistant) -> None:
    """Test that a configuration entry from a future version is not set up."""
    entry = MockConfigEntry(
        domain=DOMAIN, version=3, data={CONF_SERIAL_PORT: SERIAL_PORT}
    )
    entry.add_to_hass(hass)

    assert not await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.MIGRATION_ERROR


@pytest.mark.usefixtures("mock_connect", "mock_no_platforms")
async def test_migrate_to_serial_number_with_zones(
    hass: HomeAssistant, device_registry: dr.DeviceRegistry
) -> None:
    """Test the zone devices move to the serial number with the main device."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=2,
        title=f"NAD {MODEL}",
        unique_id=None,
        data={CONF_SERIAL_PORT: SERIAL_PORT, CONF_BUILD: BUILD, CONF_MODEL: MODEL},
    )
    entry.add_to_hass(hass)
    parent = device_registry.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, entry.entry_id)}
    )
    zone = device_registry.async_get_or_create_child(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, f"{entry.entry_id}_zone2")},
        parent_device_id=parent.id,
        name="Zone 2",
    )

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.unique_id == SERIAL_NUMBER
    assert device_registry.async_get(parent.id).identifiers == {(DOMAIN, SERIAL_NUMBER)}
    migrated_zone = device_registry.async_get_child_device_by_identifier(
        (DOMAIN, f"{SERIAL_NUMBER}_zone2"), entry.entry_id
    )
    assert migrated_zone is not None
    assert migrated_zone.id == zone.id


@pytest.mark.usefixtures("mock_no_platforms")
async def test_setup_cannot_connect(
    hass: HomeAssistant,
    mock_rs232_config_entry: MockConfigEntry,
    mock_connect: AsyncMock,
) -> None:
    """Test setup is retried when the device can't be reached."""
    mock_connect.side_effect = NADConnectionError
    mock_rs232_config_entry.add_to_hass(hass)

    assert not await hass.config_entries.async_setup(mock_rs232_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_rs232_config_entry.state is ConfigEntryState.SETUP_RETRY


@pytest.mark.usefixtures("mock_connect", "mock_no_platforms")
@pytest.mark.parametrize(
    ("attribute", "value"),
    [("serial_number", "K25T757A99999"), ("build", "T757_OTHER"), ("model", "T758")],
)
async def test_setup_not_same_device(
    hass: HomeAssistant,
    mock_rs232_config_entry: MockConfigEntry,
    mock_nad_device: MagicMock,
    attribute: str,
    value: str,
) -> None:
    """Test setup is retried when another device answers on the port."""
    setattr(mock_nad_device, attribute, value)
    mock_rs232_config_entry.add_to_hass(hass)

    assert not await hass.config_entries.async_setup(mock_rs232_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_rs232_config_entry.state is ConfigEntryState.SETUP_RETRY
    mock_nad_device.async_disconnect.assert_awaited_once()


@pytest.mark.usefixtures("mock_connect", "mock_no_platforms")
async def test_setup_import_keeps_entity_id(
    hass: HomeAssistant, entity_registry: er.EntityRegistry
) -> None:
    """Test the media player of an imported entry gets an entity_id from the title.

    Like the entity_id it had in the YAML configuration.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=2,
        title="Living room",
        source=SOURCE_IMPORT,
        unique_id=SERIAL_NUMBER,
        data={CONF_SERIAL_PORT: SERIAL_PORT, CONF_BUILD: BUILD, CONF_MODEL: MODEL},
    )
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert (
        entity_registry.async_get_entity_id("media_player", DOMAIN, SERIAL_NUMBER)
        == "media_player.living_room"
    )


@pytest.mark.usefixtures("mock_connect", "mock_no_platforms")
async def test_migrate_to_serial_number_already_used(
    hass: HomeAssistant, mock_network_config_entry: MockConfigEntry
) -> None:
    """Test an entry isn't moved to a serial number another entry already has."""
    mock_network_config_entry.add_to_hass(hass)
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=2,
        title=f"NAD {MODEL}",
        unique_id=None,
        data={CONF_SERIAL_PORT: SERIAL_PORT, CONF_BUILD: BUILD, CONF_MODEL: MODEL},
    )
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.unique_id is None


@pytest.mark.usefixtures("mock_connect", "mock_no_platforms")
async def test_migrate_v1_current_format(hass: HomeAssistant) -> None:
    """Test a v1 config entry that already has the current data only gets v2."""
    data = {CONF_SERIAL_PORT: SERIAL_PORT, CONF_BUILD: BUILD, CONF_MODEL: MODEL}
    entry = MockConfigEntry(
        domain=DOMAIN, version=1, minor_version=1, unique_id=SERIAL_NUMBER, data=data
    )
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert entry.version == 2
    assert entry.minor_version == 2
    assert entry.data == data


@pytest.mark.usefixtures("mock_connect", "mock_no_platforms")
async def test_migrate_v1_zones(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test migrating the unique ids of the zone media players of a v1 entry."""
    entry, _, _ = _add_v1_config_entry(
        hass,
        device_registry,
        entity_registry,
        {"type": "RS232", "serial_port": SERIAL_PORT},
        SERIAL_PORT,
    )
    zone = entity_registry.async_get_or_create(
        "media_player",
        DOMAIN,
        f"{entry.entry_id}-mediaplayer-zone2",
        config_entry=entry,
    )

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entity_registry.async_get(zone.entity_id).unique_id == (
        f"{SERIAL_NUMBER}_zone2"
    )


@pytest.mark.usefixtures("mock_connect")
async def test_only_own_sources(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_rs232_config_entry: MockConfigEntry,
    mock_nad_device: MagicMock,
) -> None:
    """Test only the sources the device has get entities.

    A C368 without MDC cards reports Main.Sources=8. The library then only has the
    settings of the first 8 of the 16 sources. The entities of the other sources,
    added by an earlier version, are removed.
    """

    def add_sources(sources: int) -> None:
        """Give the mocked device the settings of a number of sources."""
        configs = {
            f"source{i}.{setting}": config
            for i in range(1, sources + 1)
            for setting, (_, config) in SOURCE_SETTINGS.items()
        }
        configure_device(
            mock_nad_device,
            {"main.sources": {"operators": "?", "type": "number"}, **configs},
            {"main.sources": sources},
        )

    def entities() -> set[tuple[str, str]]:
        """Return the domain and unique ID of the entities."""
        return {
            (entity.domain, entity.unique_id)
            for entity in er.async_entries_for_config_entry(
                entity_registry, mock_rs232_config_entry.entry_id
            )
        }

    def expected(sources: int) -> set[tuple[str, str]]:
        """Return the domain and unique ID of the entities of a number of sources."""
        return {
            (platform, f"{SERIAL_NUMBER}-source{i}.{setting}")
            for i in range(1, sources + 1)
            for setting, (platform, _) in SOURCE_SETTINGS.items()
        }

    platforms = sorted({platform for platform, _ in SOURCE_SETTINGS.values()})
    with patch("custom_components.nad.PLATFORMS", platforms):
        add_sources(16)
        await setup_integration(hass, mock_rs232_config_entry)
        assert entities() == expected(16)

        add_sources(8)
        assert await hass.config_entries.async_reload(mock_rs232_config_entry.entry_id)
        await hass.async_block_till_done()
        assert entities() == expected(8)


@pytest.mark.usefixtures("mock_connect", "mock_no_platforms")
@pytest.mark.parametrize(
    ("title", "new_title"),
    [("NAD Unknown", f"NAD {MODEL}"), ("Living room", "Living room")],
)
async def test_migrate_unknown_build(
    hass: HomeAssistant, title: str, new_title: str
) -> None:
    """Test a saved Unknown build is replaced with the real build and model."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=2,
        minor_version=1,
        title=title,
        data={
            CONF_SERIAL_PORT: SERIAL_PORT,
            CONF_BUILD: "Unknown",
            CONF_MODEL: "Unknown",
        },
    )

    await setup_integration(hass, entry)

    assert entry.state is ConfigEntryState.LOADED
    assert entry.minor_version == 2
    assert entry.title == new_title
    assert entry.data == {
        CONF_SERIAL_PORT: SERIAL_PORT,
        CONF_BUILD: BUILD,
        CONF_MODEL: MODEL,
    }


@pytest.mark.usefixtures("mock_no_platforms")
async def test_migrate_keeps_build(
    hass: HomeAssistant,
    mock_connect: AsyncMock,
    mock_rs232_config_entry: MockConfigEntry,
) -> None:
    """Test migrating keeps a known build and model."""
    data = dict(mock_rs232_config_entry.data)

    await setup_integration(hass, mock_rs232_config_entry)

    assert mock_rs232_config_entry.state is ConfigEntryState.LOADED
    assert mock_rs232_config_entry.minor_version == 2
    assert mock_rs232_config_entry.data == data
    mock_connect.assert_awaited_once_with(SERIAL_PORT, build_hint=BUILD)


@pytest.mark.usefixtures("mock_no_platforms")
async def test_migrate_unknown_build_keeps_model(
    hass: HomeAssistant, mock_connect: AsyncMock
) -> None:
    """Test a known model is kept, and used as hint, when only the build is Unknown."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=2,
        minor_version=1,
        data={
            CONF_SERIAL_PORT: SERIAL_PORT,
            CONF_BUILD: "Unknown",
            CONF_MODEL: MODEL,
        },
    )

    await setup_integration(hass, entry)

    assert entry.state is ConfigEntryState.LOADED
    assert entry.data == {
        CONF_SERIAL_PORT: SERIAL_PORT,
        CONF_BUILD: BUILD,
        CONF_MODEL: MODEL,
    }
    mock_connect.assert_awaited_once_with(SERIAL_PORT, build_hint=MODEL)
