"""Tests for domain services."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er

from custom_components.kaeledyr_foder.const import (
    ATTR_ENTRY_ID,
    ATTR_GRAMS,
    ATTR_MEAL,
    ATTR_START_DATE,
    ATTR_STATUS,
    DOMAIN,
    MEAL_EVENING,
    MEAL_MIDDAY,
    MEAL_MORNING,
    MEAL_STATUS_DONE,
    MEAL_STATUS_MISSED,
    MEAL_STATUS_PENDING,
    MEAL_STATUS_SKIPPED,
    SERVICE_LOG_FEEDING,
    SERVICE_REFILL_HOPPER,
    SERVICE_SET_MEAL_STATUS,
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

    # log_feeding with meal=evening automatically sets evening_meal_status to done
    registry = er.async_get(hass)
    evening_sensor = registry.async_get_entity_id("sensor", DOMAIN, "solo_pet_evening_meal_status")
    morning_sensor = registry.async_get_entity_id("sensor", DOMAIN, "solo_pet_morning_meal_status")
    midday_sensor = registry.async_get_entity_id("sensor", DOMAIN, "solo_pet_midday_meal_status")
    assert evening_sensor and morning_sensor and midday_sensor
    assert hass.states.get(evening_sensor).state == MEAL_STATUS_DONE

    # set_meal_status updates status directly (single pet auto-resolves entry_id)
    for status in (MEAL_STATUS_PENDING, MEAL_STATUS_MISSED, MEAL_STATUS_SKIPPED, MEAL_STATUS_DONE):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_SET_MEAL_STATUS,
            {ATTR_MEAL: MEAL_MORNING, ATTR_STATUS: status},
            blocking=True,
        )
        assert hass.states.get(morning_sensor).state == status

    await hass.services.async_call(
        DOMAIN,
        SERVICE_SET_MEAL_STATUS,
        {ATTR_MEAL: MEAL_MIDDAY, ATTR_STATUS: MEAL_STATUS_PENDING},
        blocking=True,
    )
    assert hass.states.get(midday_sensor).state == MEAL_STATUS_PENDING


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

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_SET_MEAL_STATUS,
            {ATTR_MEAL: MEAL_MORNING, ATTR_STATUS: MEAL_STATUS_DONE},
            blocking=True,
        )

    await hass.services.async_call(
        DOMAIN,
        SERVICE_SET_MEAL_STATUS,
        {ATTR_ENTRY_ID: "pet_one", ATTR_MEAL: MEAL_MIDDAY, ATTR_STATUS: MEAL_STATUS_DONE},
        blocking=True,
    )
    assert hass.data[DOMAIN]["pet_one"].data.meal_statuses[MEAL_MIDDAY] == MEAL_STATUS_DONE
