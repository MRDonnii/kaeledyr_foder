"""Select platform for Kæledyr & Foder."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, FEEDING_GOALS
from .coordinator import PetCareCoordinator
from .entity import PetCareEntity

FEEDING_GOAL_DESCRIPTION = SelectEntityDescription(
    key="feeding_goal",
    icon="mdi:target",
    options=FEEDING_GOALS,
)

FOOD_TYPE_DESCRIPTION = SelectEntityDescription(
    key="food_type",
    icon="mdi:food-variant",
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Kæledyr & Foder select entities."""
    coordinator: PetCareCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            PetCareFeedingGoalSelect(coordinator),
            PetCareFoodTypeSelect(coordinator),
        ]
    )


class PetCareFeedingGoalSelect(PetCareEntity, SelectEntity):
    """Select entity for the pet's nutrition goal."""

    entity_description = FEEDING_GOAL_DESCRIPTION

    def __init__(self, coordinator: PetCareCoordinator) -> None:
        super().__init__(coordinator, FEEDING_GOAL_DESCRIPTION.key)

    @property
    def current_option(self) -> str:
        """Return currently selected feeding goal."""
        return self.coordinator.data.feeding_goal

    async def async_select_option(self, option: str) -> None:
        """Change the feeding goal."""
        await self.coordinator.async_set_feeding_goal(option)


class PetCareFoodTypeSelect(PetCareEntity, SelectEntity):
    """Select entity for the pet's active food type."""

    entity_description = FOOD_TYPE_DESCRIPTION

    def __init__(self, coordinator: PetCareCoordinator) -> None:
        super().__init__(coordinator, FOOD_TYPE_DESCRIPTION.key)

    @property
    def options(self) -> list[str]:
        """Return available food types."""
        return self.coordinator.data.food_type_options

    @property
    def current_option(self) -> str:
        """Return currently selected food type."""
        return self.coordinator.data.food_type

    async def async_select_option(self, option: str) -> None:
        """Change the active food type."""
        await self.coordinator.async_set_food_type(option)
