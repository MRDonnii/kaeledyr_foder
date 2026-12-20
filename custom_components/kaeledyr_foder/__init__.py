"""The Kæledyr & Foder integration."""

from __future__ import annotations

import logging

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import (
    ATTR_ENTRY_ID,
    ATTR_GRAMS,
    ATTR_MEAL,
    ATTR_START_DATE,
    ATTR_STATUS,
    DOMAIN,
    MEAL_ORDER,
    MEAL_STATUS_OPTIONS,
    PLATFORMS,
    SERVICE_LOG_FEEDING,
    SERVICE_REFILL_HOPPER,
    SERVICE_SET_MEAL_STATUS,
    SERVICE_START_HEAT_CYCLE,
)
from .coordinator import PetCareCoordinator

_LOGGER = logging.getLogger(__name__)

SERVICE_LOG_FEEDING_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY_ID): cv.string,
        vol.Optional(ATTR_GRAMS): vol.All(vol.Coerce(float), vol.Range(min=1, max=5000)),
        vol.Optional(ATTR_MEAL): vol.In([*MEAL_ORDER, "manual"]),
    }
)

SERVICE_REFILL_HOPPER_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY_ID): cv.string,
        vol.Optional(ATTR_GRAMS): vol.All(vol.Coerce(float), vol.Range(min=1, max=20000)),
    }
)

SERVICE_START_HEAT_CYCLE_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY_ID): cv.string,
        vol.Optional(ATTR_START_DATE): cv.string,
    }
)

SERVICE_SET_MEAL_STATUS_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY_ID): cv.string,
        vol.Required(ATTR_MEAL): vol.In(MEAL_ORDER),
        vol.Required(ATTR_STATUS): vol.In(MEAL_STATUS_OPTIONS),
    }
)


def _resolve_coordinator(hass: HomeAssistant, entry_id: str | None) -> PetCareCoordinator:
    """Resolve target PetCareCoordinator from entry_id or single active entry."""
    coordinators: dict[str, PetCareCoordinator] = hass.data.get(DOMAIN, {})
    if not coordinators:
        raise ServiceValidationError("No Kæledyr & Foder entries are currently loaded.")

    if entry_id:
        coordinator = coordinators.get(entry_id)
        if coordinator is None:
            raise ServiceValidationError(f"Unknown entry_id: {entry_id}")
        return coordinator

    if len(coordinators) == 1:
        return next(iter(coordinators.values()))

    raise ServiceValidationError(
        "Multiple pets are configured. Please specify 'entry_id' in the service call."
    )


def _register_services(hass: HomeAssistant) -> None:
    """Register domain services once."""
    if hass.services.has_service(DOMAIN, SERVICE_LOG_FEEDING):
        return

    async def handle_log_feeding(call: ServiceCall) -> None:
        coordinator = _resolve_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        await coordinator.async_log_feeding(
            grams=call.data.get(ATTR_GRAMS),
            meal=call.data.get(ATTR_MEAL),
            source="service",
        )

    async def handle_refill_hopper(call: ServiceCall) -> None:
        coordinator = _resolve_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        await coordinator.async_refill_hopper(grams=call.data.get(ATTR_GRAMS))

    async def handle_start_heat_cycle(call: ServiceCall) -> None:
        coordinator = _resolve_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        await coordinator.async_start_heat_cycle(start_date=call.data.get(ATTR_START_DATE))

    async def handle_set_meal_status(call: ServiceCall) -> None:
        coordinator = _resolve_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        await coordinator.async_set_meal_status(
            meal=call.data[ATTR_MEAL],
            status=call.data[ATTR_STATUS],
        )

    hass.services.async_register(
        DOMAIN,
        SERVICE_LOG_FEEDING,
        handle_log_feeding,
        schema=SERVICE_LOG_FEEDING_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_REFILL_HOPPER,
        handle_refill_hopper,
        schema=SERVICE_REFILL_HOPPER_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_START_HEAT_CYCLE,
        handle_start_heat_cycle,
        schema=SERVICE_START_HEAT_CYCLE_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_MEAL_STATUS,
        handle_set_meal_status,
        schema=SERVICE_SET_MEAL_STATUS_SCHEMA,
    )


def _unregister_services(hass: HomeAssistant) -> None:
    """Unregister domain services when no entries remain."""
    for service in (
        SERVICE_LOG_FEEDING,
        SERVICE_REFILL_HOPPER,
        SERVICE_START_HEAT_CYCLE,
        SERVICE_SET_MEAL_STATUS,
    ):
        if hass.services.has_service(DOMAIN, service):
            hass.services.async_remove(DOMAIN, service)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Kæledyr & Foder from a config entry."""
    hass.data.setdefault(DOMAIN, {})

    coordinator = PetCareCoordinator(hass, entry)
    await coordinator.async_initialize()
    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _register_services(hass)

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Kæledyr & Foder config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator: PetCareCoordinator | None = hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
        if coordinator is not None:
            coordinator.async_shutdown_listeners()
        if not hass.data.get(DOMAIN):
            _unregister_services(hass)
            hass.data.pop(DOMAIN, None)
    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Clean up persisted storage when a config entry is deleted."""
    from .storage import PetCareStorage

    await PetCareStorage(hass, entry.entry_id).async_remove()
