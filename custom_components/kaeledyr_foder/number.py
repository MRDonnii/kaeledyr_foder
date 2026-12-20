"""Number platform for Kæledyr & Foder."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfMass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import PetCareCoordinator, PetCareSnapshot
from .entity import PetCareEntity


@dataclass(frozen=True, kw_only=True)
class PetCareNumberDescription(NumberEntityDescription):
    """Describe a Kæledyr & Foder number entity."""

    state_key: str
    value_fn: Callable[[PetCareSnapshot], float]


NUMBER_DESCRIPTIONS: tuple[PetCareNumberDescription, ...] = (
    PetCareNumberDescription(
        key="hopper_capacity",
        state_key="hopper_capacity_g",
        icon="mdi:cup",
        device_class=NumberDeviceClass.WEIGHT,
        native_unit_of_measurement=UnitOfMass.GRAMS,
        native_min_value=100,
        native_max_value=20000,
        native_step=10,
        mode=NumberMode.BOX,
        value_fn=lambda s: s.hopper_capacity_g,
    ),
    PetCareNumberDescription(
        key="daily_ration",
        state_key="daily_ration_g",
        icon="mdi:bowl-mix",
        device_class=NumberDeviceClass.WEIGHT,
        native_unit_of_measurement=UnitOfMass.GRAMS,
        native_min_value=10,
        native_max_value=3000,
        native_step=5,
        mode=NumberMode.BOX,
        value_fn=lambda s: s.daily_ration_g,
    ),
    PetCareNumberDescription(
        key="portions_per_meal",
        state_key="portions_per_meal",
        icon="mdi:silverware-fork-knife",
        native_min_value=1,
        native_max_value=50,
        native_step=1,
        mode=NumberMode.BOX,
        value_fn=lambda s: float(s.portions_per_meal),
    ),
    PetCareNumberDescription(
        key="low_food_warning",
        state_key="low_food_warning_g",
        icon="mdi:bell-alert-outline",
        device_class=NumberDeviceClass.WEIGHT,
        native_unit_of_measurement=UnitOfMass.GRAMS,
        native_min_value=20,
        native_max_value=5000,
        native_step=10,
        mode=NumberMode.BOX,
        value_fn=lambda s: s.low_food_warning_g,
    ),
    PetCareNumberDescription(
        key="pet_weight",
        state_key="pet_weight_kg",
        icon="mdi:scale-bathroom",
        device_class=NumberDeviceClass.WEIGHT,
        native_unit_of_measurement=UnitOfMass.KILOGRAMS,
        native_min_value=0.5,
        native_max_value=100.0,
        native_step=0.1,
        mode=NumberMode.BOX,
        value_fn=lambda s: s.pet_weight_kg,
    ),
    PetCareNumberDescription(
        key="target_weight",
        state_key="target_weight_kg",
        icon="mdi:flag-checkered",
        device_class=NumberDeviceClass.WEIGHT,
        native_unit_of_measurement=UnitOfMass.KILOGRAMS,
        native_min_value=0.5,
        native_max_value=100.0,
        native_step=0.5,
        mode=NumberMode.BOX,
        value_fn=lambda s: s.target_weight_kg,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Kæledyr & Foder number entities."""
    coordinator: PetCareCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([PetCareNumber(coordinator, description) for description in NUMBER_DESCRIPTIONS])


class PetCareNumber(PetCareEntity, NumberEntity):
    """Representation of a Kæledyr & Foder number entity."""

    entity_description: PetCareNumberDescription

    def __init__(
        self,
        coordinator: PetCareCoordinator,
        description: PetCareNumberDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float:
        """Return the current numeric value."""
        return self.entity_description.value_fn(self.coordinator.data)

    async def async_set_native_value(self, value: float) -> None:
        """Persist and apply a new numeric value."""
        await self.coordinator.async_set_number(self.entity_description.state_key, value)
