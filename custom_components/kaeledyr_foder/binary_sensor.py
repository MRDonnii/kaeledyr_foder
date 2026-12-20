"""Binary sensor platform for Kæledyr & Foder."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import PetCareCoordinator, PetCareSnapshot
from .entity import PetCareEntity


@dataclass(frozen=True, kw_only=True)
class PetCareBinarySensorDescription(BinarySensorEntityDescription):
    """Describe a Kæledyr & Foder binary sensor."""

    value_fn: Callable[[PetCareSnapshot], bool]
    attrs_fn: Callable[[PetCareSnapshot], dict[str, Any]] | None = None
    requires_heat_cycle: bool = False


BINARY_SENSOR_DESCRIPTIONS: tuple[PetCareBinarySensorDescription, ...] = (
    PetCareBinarySensorDescription(
        key="low_food",
        icon="mdi:bell-alert-outline",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda s: s.low_food,
        attrs_fn=lambda s: {
            "remaining_g": s.hopper_remaining_g,
            "warning_threshold_g": s.low_food_warning_g,
            "percent": s.hopper_percent,
        },
    ),
    PetCareBinarySensorDescription(
        key="heat_cycle_active",
        icon="mdi:paw",
        requires_heat_cycle=True,
        value_fn=lambda s: s.heat_active,
        attrs_fn=lambda s: {
            "phase": s.heat_phase,
            "day_in_cycle": s.heat_day_in_cycle,
            "expected_end_date": s.heat_expected_end_date,
        },
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Kæledyr & Foder binary sensors."""
    coordinator: PetCareCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        PetCareBinarySensor(coordinator, description)
        for description in BINARY_SENSOR_DESCRIPTIONS
        if not description.requires_heat_cycle or coordinator.heat_cycle_enabled
    ]
    async_add_entities(entities)


class PetCareBinarySensor(PetCareEntity, BinarySensorEntity):
    """Representation of a Kæledyr & Foder binary sensor."""

    entity_description: PetCareBinarySensorDescription

    def __init__(
        self,
        coordinator: PetCareCoordinator,
        description: PetCareBinarySensorDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        """Return true if the binary sensor is on."""
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return additional state attributes."""
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data)
