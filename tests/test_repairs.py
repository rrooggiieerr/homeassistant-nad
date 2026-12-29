"""Tests for the NAD repairs."""

from unittest.mock import AsyncMock, MagicMock

from nad_serial.exceptions import NADModelNotReportedError
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.repairs import (
    process_repair_fix_flow,
    start_repair_fix_flow,
)
from pytest_homeassistant.typing import ClientSessionGenerator

from custom_components.nad.const import CONF_BUILD, CONF_SERIAL_PORT, DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_MODEL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component

from . import BUILD, MODEL, SERIAL_PORT


@pytest.fixture
def unknown_config_entry() -> MockConfigEntry:
    """Return a config entry that was saved with an Unknown build."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="NAD Unknown",
        data={
            CONF_SERIAL_PORT: SERIAL_PORT,
            CONF_BUILD: "Unknown",
            CONF_MODEL: "Unknown",
        },
        version=2,
        minor_version=1,
    )


@pytest.fixture
async def issue_id(
    hass: HomeAssistant,
    issue_registry: ir.IssueRegistry,
    mock_connect: AsyncMock,
    unknown_config_entry: MockConfigEntry,
) -> str:
    """Set up a device that doesn't report its model, and return the issue ID."""
    mock_connect.side_effect = NADModelNotReportedError
    unknown_config_entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(unknown_config_entry.entry_id)
    await hass.async_block_till_done()

    assert unknown_config_entry.state is ConfigEntryState.SETUP_RETRY
    issue_id = f"model_not_reported_{unknown_config_entry.entry_id}"
    issue = issue_registry.async_get_issue(DOMAIN, issue_id)
    assert issue
    assert issue.is_fixable
    assert issue.translation_placeholders == {"title": "NAD"}
    return issue_id


@pytest.mark.usefixtures("mock_no_platforms")
async def test_model_not_reported(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    issue_registry: ir.IssueRegistry,
    mock_connect: AsyncMock,
    mock_nad_device: MagicMock,
    unknown_config_entry: MockConfigEntry,
    issue_id: str,
) -> None:
    """Test entering the model fixes the issue and sets up the device."""
    mock_nad_device.build = mock_nad_device.model = "T747"
    mock_connect.side_effect = None

    assert await async_setup_component(hass, "repairs", {})
    client = await hass_client()
    result = await start_repair_fix_flow(client, DOMAIN, issue_id)
    assert result["type"] == "form"
    assert result["step_id"] == "model"

    # Without a model it's asked again
    result = await process_repair_fix_flow(
        client, result["flow_id"], {CONF_MODEL: "NAD"}
    )
    assert result["type"] == "form"
    assert result["step_id"] == "model"

    result = await process_repair_fix_flow(
        client, result["flow_id"], {CONF_MODEL: "nad t747"}
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()

    assert unknown_config_entry.state is ConfigEntryState.LOADED
    assert unknown_config_entry.title == "NAD T747"
    assert unknown_config_entry.data == {
        CONF_SERIAL_PORT: SERIAL_PORT,
        CONF_BUILD: "T747",
        CONF_MODEL: "T747",
    }
    mock_connect.assert_awaited_with(SERIAL_PORT, build_hint="T747")
    assert not issue_registry.async_get_issue(DOMAIN, issue_id)


@pytest.mark.usefixtures("mock_no_platforms")
async def test_model_reported_later(
    hass: HomeAssistant,
    issue_registry: ir.IssueRegistry,
    mock_connect: AsyncMock,
    unknown_config_entry: MockConfigEntry,
    issue_id: str,
) -> None:
    """Test the issue is removed when the device reports its model after all."""
    mock_connect.side_effect = None

    assert await hass.config_entries.async_reload(unknown_config_entry.entry_id)

    assert unknown_config_entry.data[CONF_BUILD] == BUILD
    assert unknown_config_entry.data[CONF_MODEL] == MODEL
    assert not issue_registry.async_get_issue(DOMAIN, issue_id)
