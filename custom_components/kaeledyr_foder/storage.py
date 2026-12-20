"""Persistent storage helper for Kæledyr & Foder."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN, STORAGE_VERSION


class PetCareStorage:
    """Wrapper around Home Assistant's Store for a single pet config entry."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store: Store[dict[str, Any]] = Store(
            hass,
            STORAGE_VERSION,
            f"{DOMAIN}_{entry_id}",
        )

    async def async_load(self) -> dict[str, Any]:
        """Load persisted state for this pet."""
        data = await self._store.async_load()
        return dict(data) if isinstance(data, dict) else {}

    async def async_save(self, data: dict[str, Any]) -> None:
        """Persist state for this pet."""
        await self._store.async_save(data)

    async def async_remove(self) -> None:
        """Delete stored state when config entry is removed."""
        await self._store.async_remove()
