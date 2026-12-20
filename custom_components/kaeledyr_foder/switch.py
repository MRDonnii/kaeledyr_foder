"""Switch platform for Kæledyr & Foder."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, MEAL_EVENING, MEAL_MIDDAY, MEAL_MORNING
from .coordinator import PetCareCoordinator, PetCareSnapshot
from .entity import PetCareEntity


@dataclass(frozen=True, kw_only=True)
class PetCareSwitchDescription(SwitchEntityDescription):
    """Describe a Kæledyr & Foder switch entity."""

    value_fn: Callable[[PetCareSnapshot], bool]
    set_fn: Callable[[PetCareCoordinator, bool], Awaitable[None]]


SWITCH_DESCRIPTIONS: tuple[PetCareSwitchDescription, ...] = (
    PetCareSwitchDescription(
        key="schedule_enabled",
        icon="mdi:calendar-check",
        value_fn=lambda s: s.schedule_enabled,
        set_fn=lambda c, v: c.async_set_schedule_enabled(v),
    ),
    PetCareSwitchDescription(
        key="morning_enabled",
        icon="mdi:weather-sunset-up",
        value_fn=lambda s: s.meals_enabled.get(MEAL_MORNING, False),
        set_fn=lambda c, v: c.async_set_meal_enabled(MEAL_MORNING, v),
    ),
    PetCareSwitchDescription(
        key="midday_enabled",
        icon="mdi:white-balance-sunny",
        value_fn=lambda s: s.meals_enabled.get(MEAL_MIDDAY, False),
        set_fn=lambda c, v: c.async_set_meal_enabled(MEAL_MIDDAY, v),
    ),
    PetCareSwitchDescription(
        key="evening_enabled",
        icon="mdi:weather-sunset-down",
        value_fn=lambda s: s.meals_enabled.get(MEAL_EVENING, False),
        set_fn=lambda c, v: c.async_set_meal_enabled(MEAL_EVENING, v),
    ),
    PetCareSwitchDescription(
        key="skip_morning",
        icon="mdi:skip-next",
        value_fn=lambda s: s.meals_skipped_today.get(MEAL_MORNING, False),
        set_fn=lambda c, v: c.async_set_meal_skipped(MEAL_MORNING, v),
    ),
    PetCareSwitchDescription(
        key="skip_midday",
        icon="mdi:skip-next",
        value_fn=lambda s: s.meals_skipped_today.get(MEAL_MIDDAY, False),
        set_fn=lambda c, v: c.async_set_meal_skipped(MEAL_MIDDAY, v),
    ),
    PetCareSwitchDescription(
        key="skip_evening",
        icon="mdi:skip-next",
        value_fn=lambda s: s.meals_skipped_today.get(MEAL_EVENING, False),
        set_fn=lambda c, v: c.async_set_meal_skipped(MEAL_EVENING, v),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Kæledyr & Foder switches."""
    coordinator: PetCareCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([PetCareSwitch(coordinator, description) for description in SWITCH_DESCRIPTIONS])


class PetCareSwitch(PetCareEntity, SwitchEntity):
    """Representation of a Kæledyr & Foder switch."""

    entity_description: PetCareSwitchDescription

    def __init__(
        self,
        coordinator: PetCareCoordinator,
        description: PetCareSwitchDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        """Return switch state."""
        return self.entity_description.value_fn(self.coordinator.data)

    async def async_turn_on(self, **kwargs: object) -> None:
        """Turn the switch on."""
        await self.entity_description.set_fn(self.coordinator, True)

    async def async_turn_off(self, **kwargs: object) -> None:
        """Turn the switch off."""
        await self.entity_description.set_fn(self.coordinator, False)
