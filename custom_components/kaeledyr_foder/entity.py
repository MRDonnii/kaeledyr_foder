"""Base entity for Kæledyr & Foder."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PetCareCoordinator


class PetCareEntity(CoordinatorEntity[PetCareCoordinator]):
    """Common base entity linked to a pet device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: PetCareCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{key}"
        self._attr_translation_key = key

    @property
    def device_info(self) -> DeviceInfo:
        """Return device metadata for this pet."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.entry.entry_id)},
            name=self.coordinator.pet_name,
            manufacturer="Kæledyr & Foder",
            model=self.coordinator.pet_species.capitalize(),
            entry_type=DeviceEntryType.SERVICE,
        )
