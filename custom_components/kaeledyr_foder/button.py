"""Button platform for Kæledyr & Foder."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import PetCareCoordinator
from .entity import PetCareEntity


@dataclass(frozen=True, kw_only=True)
class PetCareButtonDescription(ButtonEntityDescription):
    """Describe a Kæledyr & Foder button entity."""

    press_fn: Callable[[PetCareCoordinator], Awaitable[None]]
    requires_heat_cycle: bool = False


BUTTON_DESCRIPTIONS: tuple[PetCareButtonDescription, ...] = (
    PetCareButtonDescription(
        key="log_feeding",
        icon="mdi:bowl-mix-outline",
        press_fn=lambda c: c.async_log_feeding(source="button"),
    ),
    PetCareButtonDescription(
        key="refill_hopper",
        icon="mdi:cup-water",
        press_fn=lambda c: c.async_refill_hopper(),
    ),
    PetCareButtonDescription(
        key="start_heat_cycle",
        icon="mdi:paw",
        requires_heat_cycle=True,
        press_fn=lambda c: c.async_start_heat_cycle(),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Kæledyr & Foder button entities."""
    coordinator: PetCareCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        PetCareButton(coordinator, description)
        for description in BUTTON_DESCRIPTIONS
        if not description.requires_heat_cycle or coordinator.heat_cycle_enabled
    ]
    async_add_entities(entities)


class PetCareButton(PetCareEntity, ButtonEntity):
    """Representation of a Kæledyr & Foder button."""

    entity_description: PetCareButtonDescription

    def __init__(
        self,
        coordinator: PetCareCoordinator,
        description: PetCareButtonDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        """Execute button action."""
        await self.entity_description.press_fn(self.coordinator)
