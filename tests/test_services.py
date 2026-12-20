"""Tests for domain services."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from custom_components.kaeledyr_foder.const import (
    ATTR_ENTRY_ID,
    ATTR_GRAMS,
    ATTR_MEAL,
    ATTR_START_DATE,
    DOMAIN,
    MEAL_EVENING,
    SERVICE_LOG_FEEDING,
    SERVICE_REFILL_HOPPER,
    SERVICE_START_HEAT_CYCLE,
)
from tests.conftest import make_mock_entry


async def test_services_single_pet(hass: HomeAssistant) -> None:
    """Services automatically resolve the single configured pet when entry_id is omitted."""
    entry = make_mock_entry(entry_id="solo_pet", hopper_capacity_g=1000.0, enable_heat_cycle=True)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    coord = hass.data[DOMAIN][entry.entry_id]

    await hass.services.async_call(
        DOMAIN,
        SERVICE_LOG_FEEDING,
        {ATTR_GRAMS: 120, ATTR_MEAL: MEAL_EVENING},
        blocking=True,
    )
    assert coord.data.hopper_remaining_g == 880.0
    assert coord.data.fed_today_g == 120.0
    assert coord.data.feedings_today == 1

    await hass.services.async_call(DOMAIN, SERVICE_REFILL_HOPPER, {}, blocking=True)
    assert coord.data.hopper_remaining_g == 1000.0

    await hass.services.async_call(
        DOMAIN,
        SERVICE_START_HEAT_CYCLE,
        {ATTR_START_DATE: "2026-07-01"},
        blocking=True,
    )
    assert coord.data.heat_last_start_date == "2026-07-01"


async def test_services_multiple_pets_require_entry_id(hass: HomeAssistant) -> None:
    """When multiple pets exist, services require entry_id and validate it."""
    entry_1 = make_mock_entry(entry_id="pet_one", pet_name="Max")
    entry_2 = make_mock_entry(entry_id="pet_two", pet_name="Luna")
    entry_1.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry_1.entry_id)
    entry_2.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry_2.entry_id)
    await hass.async_block_till_done()

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, SERVICE_LOG_FEEDING, {ATTR_GRAMS: 50}, blocking=True)

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_LOG_FEEDING,
            {ATTR_ENTRY_ID: "does_not_exist", ATTR_GRAMS: 50},
            blocking=True,
        )

    await hass.services.async_call(
        DOMAIN,
        SERVICE_LOG_FEEDING,
        {ATTR_ENTRY_ID: "pet_two", ATTR_GRAMS: 75},
        blocking=True,
    )
    assert hass.data[DOMAIN]["pet_one"].data.fed_today_g == 0.0
    assert hass.data[DOMAIN]["pet_two"].data.fed_today_g == 75.0
