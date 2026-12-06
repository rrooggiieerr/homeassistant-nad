"""The NAD Data Update Coordinator."""

from datetime import timedelta
import logging
from typing import Final, override

from nad_serial import NADDevice
from nad_serial.exceptions import NADBaseError, NADConnectionError, NADTimeoutError

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_MAC
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
    UpdateFailedUnreachable,
)

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

type NADConfigEntry = ConfigEntry[NADCoordinator]

UPDATE_INTERVAL = timedelta(seconds=5)


class NADCoordinator(DataUpdateCoordinator[None]):
    """NAD Data Update Coordinator."""

    config_entry: NADConfigEntry

    device: Final[NADDevice]
    unique_id: str
    device_info: Final[DeviceInfo]

    def __init__(
        self, hass: HomeAssistant, config_entry: NADConfigEntry, device: NADDevice
    ) -> None:
        """Initialize NAD Data Update Coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
            always_update=False,
        )

        self.device = device
        self.unique_id = config_entry.unique_id or config_entry.entry_id
        # The unique ids of the entities the platforms added, by platform
        self.added_unique_ids: dict[str, set[str]] = {}
        mac = config_entry.data.get(CONF_MAC)

        self.device_info = DeviceInfo(
            identifiers={(DOMAIN, self.unique_id)},
            connections={(dr.CONNECTION_NETWORK_MAC, mac)} if mac else set(),
            manufacturer="NAD",
            model=device.model,
            name=device.name,
            serial_number=device.serial_number,
            sw_version=device.firmware_version,
        )

        device_registry = dr.async_get(hass)
        device_registry.async_get_or_create_from_info(
            config_entry_id=config_entry.entry_id, device_info=self.device_info
        )

    @override
    async def async_shutdown(self) -> None:
        """Disconnect from the NAD device."""
        await super().async_shutdown()
        await self.device.async_disconnect()

    @override
    async def _async_update_data(self) -> None:
        """Fetch the latest data from the source."""
        try:
            if not self.device.connected:
                await self.device.async_reconnect()
            else:
                await self.device.async_request_is_on()
            # The settings of Main, the zones and the tuner, as far as they need
            # polling. Changed values reach the entities through the device callbacks.
            await self.device.async_update_state()
        except (NADConnectionError, NADTimeoutError) as ex:
            # E.g. the device is turned off at the mains or the network is down
            raise UpdateFailedUnreachable(
                translation_domain=DOMAIN,
                translation_key="unreachable",
                translation_placeholders={"name": self.device.name},
            ) from ex
        except NADBaseError as ex:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="communication_error",
                translation_placeholders={"name": self.device.name},
            ) from ex
