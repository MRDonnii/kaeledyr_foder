"""Tests for all entity platforms and multi-pet support."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.kaeledyr_foder.const import (
    CONF_BIRTH_DATE,
    CONF_ENABLE_HEAT_CYCLE,
    CONF_FOOD_TYPES,
    CONF_HEAT_LAST_START,
    CONF_PET_NAME,
    DOMAIN,
    GOAL_ACTIVE,
    MEAL_STATUS_SKIPPED,
)
from tests.conftest import make_mock_entry


async def test_entities_without_heat_cycle(hass: HomeAssistant) -> None:
    """Verify entity set and interactions when heat cycle is disabled."""
    entry = make_mock_entry(entry_id="pet_a", pet_name="Max", enable_heat_cycle=False)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    entries = er.async_entries_for_config_entry(registry, entry.entry_id)
    unique_ids = {e.unique_id for e in entries}

    # Core entities exist
    assert "pet_a_hopper_remaining" in unique_ids
    assert "pet_a_hopper_percent" in unique_ids
    assert "pet_a_hopper_status" in unique_ids
    assert "pet_a_days_remaining" in unique_ids
    assert "pet_a_fed_today" in unique_ids
    assert "pet_a_feedings_today" in unique_ids
    assert "pet_a_next_feeding" in unique_ids
    assert "pet_a_morning_meal_status" in unique_ids
    assert "pet_a_midday_meal_status" in unique_ids
    assert "pet_a_evening_meal_status" in unique_ids
    assert "pet_a_age_months" in unique_ids
    assert "pet_a_recommended_daily_ration" in unique_ids
    assert "pet_a_low_food" in unique_ids
    assert "pet_a_schedule_enabled" in unique_ids
    assert "pet_a_hopper_capacity" in unique_ids
    assert "pet_a_daily_ration" in unique_ids
    assert "pet_a_portions_per_meal" in unique_ids
    assert "pet_a_log_feeding" in unique_ids
    assert "pet_a_refill_hopper" in unique_ids
    assert "pet_a_feeding_goal" in unique_ids
    assert "pet_a_food_type" in unique_ids

    # Heat cycle entities must NOT be created when disabled
    assert "pet_a_heat_cycle_status" not in unique_ids
    assert "pet_a_days_until_next_heat" not in unique_ids
    assert "pet_a_heat_cycle_active" not in unique_ids
    assert "pet_a_start_heat_cycle" not in unique_ids

    # Test button press: log_feeding & refill_hopper
    log_btn = registry.async_get_entity_id("button", DOMAIN, "pet_a_log_feeding")
    refill_btn = registry.async_get_entity_id("button", DOMAIN, "pet_a_refill_hopper")
    rem_sensor = registry.async_get_entity_id("sensor", DOMAIN, "pet_a_hopper_remaining")
    assert log_btn and refill_btn and rem_sensor

    await hass.services.async_call("button", "press", {"entity_id": log_btn}, blocking=True)
    assert float(hass.states.get(rem_sensor).state) == 1110.0

    await hass.services.async_call("button", "press", {"entity_id": refill_btn}, blocking=True)
    assert float(hass.states.get(rem_sensor).state) == 1200.0

    # Test switch toggle: schedule_enabled
    sched_sw = registry.async_get_entity_id("switch", DOMAIN, "pet_a_schedule_enabled")
    assert sched_sw
    await hass.services.async_call("switch", "turn_off", {"entity_id": sched_sw}, blocking=True)
    assert hass.states.get(sched_sw).state == "off"

    # Test number update: daily_ration
    ration_num = registry.async_get_entity_id("number", DOMAIN, "pet_a_daily_ration")
    assert ration_num
    await hass.services.async_call("number", "set_value", {"entity_id": ration_num, "value": 300}, blocking=True)
    assert float(hass.states.get(ration_num).state) == 300.0

    # Test select update: feeding_goal & food_type
    goal_sel = registry.async_get_entity_id("select", DOMAIN, "pet_a_feeding_goal")
    food_sel = registry.async_get_entity_id("select", DOMAIN, "pet_a_food_type")
    assert goal_sel and food_sel
    await hass.services.async_call("select", "select_option", {"entity_id": goal_sel, "option": GOAL_ACTIVE}, blocking=True)
    assert hass.states.get(goal_sel).state == GOAL_ACTIVE

    assert hass.states.get(food_sel).state == "Standard"
    await hass.services.async_call("select", "select_option", {"entity_id": food_sel, "option": "Adult"}, blocking=True)
    assert hass.states.get(food_sel).state == "Adult"

    # Test skip switch overrides meal status sensor to skipped
    skip_morning = registry.async_get_entity_id("switch", DOMAIN, "pet_a_skip_morning")
    morning_status = registry.async_get_entity_id("sensor", DOMAIN, "pet_a_morning_meal_status")
    age_sensor = registry.async_get_entity_id("sensor", DOMAIN, "pet_a_age_months")
    assert skip_morning and morning_status and age_sensor
    assert hass.states.get(age_sensor).state == "unknown"

    await hass.services.async_call("switch", "turn_on", {"entity_id": skip_morning}, blocking=True)
    assert hass.states.get(morning_status).state == MEAL_STATUS_SKIPPED

    # Re-enable schedule and clear skip (returns to done from earlier log_btn press)
    await hass.services.async_call("switch", "turn_on", {"entity_id": sched_sw}, blocking=True)
    await hass.services.async_call("switch", "turn_off", {"entity_id": skip_morning}, blocking=True)
    assert hass.states.get(morning_status).state == "done"


async def test_age_months_and_custom_food_types(hass: HomeAssistant) -> None:
    """Verify age_months sensor with birth_date and custom food_types list."""
    entry = make_mock_entry(
        entry_id="pet_age",
        **{
            CONF_BIRTH_DATE: "2024-01-01",
            CONF_FOOD_TYPES: "Grain Free, Puppy, Senior",
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    age_sensor = registry.async_get_entity_id("sensor", DOMAIN, "pet_age_age_months")
    food_sel = registry.async_get_entity_id("select", DOMAIN, "pet_age_food_type")
    assert age_sensor and food_sel
    assert int(float(hass.states.get(age_sensor).state)) >= 24
    food_state = hass.states.get(food_sel)
    assert food_state.state == "Grain Free"
    assert food_state.attributes["options"] == ["Grain Free", "Puppy", "Senior"]


async def test_multiple_pets_with_heat_cycle(hass: HomeAssistant) -> None:
    """Verify multiple config entries coexist cleanly."""
    entry_1 = make_mock_entry(entry_id="pet_1", **{CONF_PET_NAME: "Max", CONF_ENABLE_HEAT_CYCLE: False})
    entry_2 = make_mock_entry(
        entry_id="pet_2",
        **{
            CONF_PET_NAME: "Luna",
            CONF_ENABLE_HEAT_CYCLE: True,
            CONF_HEAT_LAST_START: "2026-05-01",
        },
    )
    entry_1.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry_1.entry_id)
    entry_2.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry_2.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    heat_status_2 = registry.async_get_entity_id("sensor", DOMAIN, "pet_2_heat_cycle_status")
    heat_active_2 = registry.async_get_entity_id("binary_sensor", DOMAIN, "pet_2_heat_cycle_active")
    heat_btn_2 = registry.async_get_entity_id("button", DOMAIN, "pet_2_start_heat_cycle")
    assert heat_status_2 and heat_active_2 and heat_btn_2

    assert registry.async_get_entity_id("sensor", DOMAIN, "pet_1_heat_cycle_status") is None

    # Unload one entry keeps the other intact
    assert await hass.config_entries.async_unload(entry_1.entry_id)
    assert entry_2.entry_id in hass.data[DOMAIN]
    assert await hass.config_entries.async_unload(entry_2.entry_id)
    assert DOMAIN not in hass.data
