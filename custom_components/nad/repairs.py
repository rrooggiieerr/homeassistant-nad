"""Repairs for the NAD integration."""

from typing import Any

from homeassistant.components.repairs import RepairsFlow, RepairsFlowResult
from homeassistant.const import CONF_MODEL
from homeassistant.core import HomeAssistant

from .config_flow import MODEL_SCHEMA, normalize_model
from .const import CONF_BUILD


class ModelNotReportedRepairFlow(RepairsFlow):
    """Ask for the model of a configured device that doesn't report it."""

    def __init__(self, entry_id: str) -> None:
        """Initialize the repair flow."""
        self._entry_id = entry_id

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Handle the first step."""
        return await self.async_step_model()

    async def async_step_model(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Save the model, and set up the device with it."""
        if user_input is not None and (
            model := normalize_model(user_input[CONF_MODEL])
        ):
            entry = self.hass.config_entries.async_get_known_entry(self._entry_id)
            self.hass.config_entries.async_update_entry(
                entry,
                title=entry.title or f"NAD {model}",
                data={**entry.data, CONF_BUILD: model, CONF_MODEL: model},
            )
            self.hass.config_entries.async_schedule_reload(entry.entry_id)
            return self.async_create_entry(data={})

        return self.async_show_form(step_id="model", data_schema=MODEL_SCHEMA)


async def async_create_fix_flow(
    hass: HomeAssistant,
    issue_id: str,
    data: dict[str, str | int | float | None] | None,
) -> RepairsFlow:
    """Create the flow to fix an issue."""
    assert data
    return ModelNotReportedRepairFlow(str(data["entry_id"]))
