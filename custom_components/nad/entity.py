"""NAD Entity."""

from collections.abc import Callable, Coroutine, Sequence
import contextlib
import functools
import logging
from typing import Any, cast, override

from nad_serial import NADDevice
from nad_serial.exceptions import NADBaseError, NADConnectionError, NADTimeoutError

from homeassistant.const import Platform
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import NADCoordinator

_LOGGER = logging.getLogger(__name__)


@callback
def async_add_nad_entities(
    coordinator: NADCoordinator,
    platform: Platform,
    async_add_entities: AddConfigEntryEntitiesCallback,
    entities: Sequence[Entity],
) -> None:
    """Add the entities of a platform, and remember them.

    After setup, the entities of the platform that weren't added are removed.
    """
    coordinator.added_unique_ids.setdefault(platform, set()).update(
        entity.unique_id for entity in entities if entity.unique_id
    )
    async_add_entities(entities)


def handle_nad_action_errors[**P](
    func: Callable[P, Coroutine[Any, Any, None]],
) -> Callable[P, Coroutine[Any, Any, None]]:
    """Handles NAD errors for actions."""

    @functools.wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> None:
        entity = cast(NADEntity, args[0])
        try:
            await func(*args, **kwargs)
        except NADConnectionError as ex:
            await entity.coordinator.async_request_refresh()
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="communication_error",
                translation_placeholders={"name": entity._device.name},  # ruff: ignore[SLF001]
            ) from ex
        except NADTimeoutError as ex:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="timeout_error",
                translation_placeholders={"name": entity._device.name},  # ruff: ignore[SLF001]
            ) from ex
        except NADBaseError as ex:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="unknown_error",
                translation_placeholders={"error": str(ex)},
            ) from ex
        entity.async_write_ha_state()

    return wrapper


def handle_nad_update_errors[EntityT: NADEntity](
    func: Callable[[EntityT], Coroutine[Any, Any, None]],
) -> Callable[[EntityT], Coroutine[Any, Any, None]]:
    """Handles NAD errors for updates."""

    @functools.wraps(func)
    async def wrapper(self: EntityT) -> None:
        try:
            await func(self)
            self._attr_available = True
        except NADConnectionError:
            await self.coordinator.async_request_refresh()
        except NADTimeoutError:
            self._attr_available = False
        except NADBaseError as ex:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="unknown_error",
                translation_placeholders={"error": str(ex)},
            ) from ex
        self.async_write_ha_state()

    return wrapper


class NADEntity(CoordinatorEntity[NADCoordinator]):
    """Base NAD entity."""

    _attr_available: bool = False

    _device: NADDevice

    coordinator: NADCoordinator

    def __init__(
        self,
        coordinator: NADCoordinator,
        device: NADDevice | None = None,
    ) -> None:
        """Initialize the NAD entity."""
        super().__init__(coordinator)

        if device:
            self._device = device
        else:
            self._device = coordinator.device
            self._attr_device_info = coordinator.device_info

    @property
    @override
    def available(self) -> bool:
        """Return if entity is available."""
        return self._attr_available and self.coordinator.last_update_success

    @property
    def _poll_setting(self) -> bool:
        """Return True if the entity's setting is configured to be polled.

        The device doesn't report changes to such a setting, e.g. the FM RDS name,
        also when it reports changes to other settings on its own.
        """
        if not hasattr(self, "entity_description"):
            return False
        config = self._device.get_setting_config(self.entity_description.key)
        return bool(config and config.get("poll"))

    @property
    @override
    def should_poll(self) -> bool:
        """Return True if entity has to be polled for state."""
        return not self.coordinator.device.sends_updates or self._poll_setting

    @override
    async def async_added_to_hass(self) -> None:
        """Run when the entity has been added to hass."""
        await super().async_added_to_hass()
        self.async_on_remove(self._device.add_callback(self._async_nad_callback))
        self._attr_available = True

        if hasattr(self, "entity_description"):
            with contextlib.suppress(NADConnectionError):
                await self._device.async_request_settings([self.entity_description.key])

    @override
    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Run when the entity_id has been changed in the entity registry.

        Nothing of the entity depends on its entity_id. Defining this lets Home
        Assistant change the entity_id in place, instead of removing and adding the
        entity again.
        """
        super().async_entity_id_changed(old_entity_id)

    @callback
    def _async_nad_callback(self, setting: str, value: Any) -> None:
        """Handle settings pushed by the device."""
        if (
            not hasattr(self, "entity_description")
            or setting.lower() == self.entity_description.key.lower()
        ):
            _LOGGER.debug("%s changed to %s", setting, value)
            self.async_write_ha_state()

    @override
    @handle_nad_update_errors
    async def async_update(self) -> None:
        """Update the entity."""
        if (
            not hasattr(self, "entity_description")
            or (self._device.sends_updates and not self._poll_setting)
            or not self._device.is_on
        ):
            return

        await self._device.async_request_setting(self.entity_description.key)
