"""Unit and integration tests for PetCareCoordinator logic."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from homeassistant.core import HomeAssistant, ServiceCall

from custom_components.kaeledyr_foder.const import (
    DOMAIN,
    GOAL_ACTIVE,
    GOAL_LOSE_WEIGHT,
    HEAT_PHASE_ESTRUS,
    HEAT_PHASE_INACTIVE,
    HEAT_PHASE_LATE,
    HEAT_PHASE_PROESTRUS,
    HOPPER_STATUS_CRITICAL,
    HOPPER_STATUS_GOOD,
    HOPPER_STATUS_LOW,
    MEAL_EVENING,
    MEAL_MIDDAY,
    MEAL_MORNING,
    MEAL_STATUS_DONE,
    MEAL_STATUS_MISSED,
    MEAL_STATUS_PENDING,
    MEAL_STATUS_SKIPPED,
)
from custom_components.kaeledyr_foder.coordinator import (
    PetCareCoordinator,
    add_months_fractional,
    calculate_age_months,
    parse_food_types,
)
from tests.conftest import make_mock_entry


async def test_hopper_levels_and_refill(hass: HomeAssistant) -> None:
    """Test hopper depletion, status thresholds, low-food flag, and refill."""
    entry = make_mock_entry(hopper_capacity_g=1000.0, low_food_warning_g=200.0)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    coord: PetCareCoordinator = hass.data[DOMAIN][entry.entry_id]
    assert coord.data.hopper_remaining_g == 1000.0
    assert coord.data.hopper_percent == 100.0
    assert coord.data.hopper_status == HOPPER_STATUS_GOOD
    assert coord.data.low_food is False

    # Log 820 g -> 180 g left (18%, <= 200 g warning)
    await coord.async_log_feeding(grams=820.0, meal=MEAL_MORNING)
    assert coord.data.hopper_remaining_g == 180.0
    assert coord.data.hopper_percent == 18.0
    assert coord.data.hopper_status == HOPPER_STATUS_LOW
    assert coord.data.low_food is True

    # Log another 100 g -> 80 g left (8%, critical)
    await coord.async_log_feeding(grams=100.0, meal=MEAL_MIDDAY)
    assert coord.data.hopper_remaining_g == 80.0
    assert coord.data.hopper_status == HOPPER_STATUS_CRITICAL

    # Partial refill +200 g
    await coord.async_refill_hopper(grams=200.0)
    assert coord.data.hopper_remaining_g == 280.0
    assert coord.data.low_food is False

    # Full refill
    await coord.async_refill_hopper()
    assert coord.data.hopper_remaining_g == 1000.0
    assert coord.data.hopper_percent == 100.0


async def test_next_feeding_and_meal_statuses(hass: HomeAssistant) -> None:
    """Test next feeding computation and meal status transitions."""
    entry = make_mock_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    coord: PetCareCoordinator = hass.data[DOMAIN][entry.entry_id]

    # At 09:00 with 0 feedings -> morning missed, midday pending and next
    snap_morning = coord.build_snapshot(now=datetime(2026, 5, 1, 9, 0, tzinfo=UTC))
    assert snap_morning.meal_statuses[MEAL_MORNING] == MEAL_STATUS_MISSED
    assert snap_morning.meal_statuses[MEAL_MIDDAY] == MEAL_STATUS_PENDING
    assert snap_morning.next_feeding_meal == MEAL_MIDDAY
    assert snap_morning.next_feeding_time_str == "13:00"
    assert snap_morning.next_feeding_tomorrow is False

    # Log morning feeding -> morning becomes done
    await coord.async_log_feeding(grams=90.0, meal=MEAL_MORNING)
    snap_after = coord.build_snapshot(now=datetime(2026, 5, 1, 9, 5, tzinfo=UTC))
    assert snap_after.meal_statuses[MEAL_MORNING] == MEAL_STATUS_DONE

    # Skip midday -> evening becomes next
    await coord.async_set_meal_skipped(MEAL_MIDDAY, True)
    snap_skip = coord.build_snapshot(now=datetime(2026, 5, 1, 9, 10, tzinfo=UTC))
    assert snap_skip.meal_statuses[MEAL_MIDDAY] == MEAL_STATUS_SKIPPED
    assert snap_skip.next_feeding_meal == MEAL_EVENING

    # Late at 21:00 -> next feeding rolls over to tomorrow morning
    snap_night = coord.build_snapshot(now=datetime(2026, 5, 1, 21, 0, tzinfo=UTC))
    assert snap_night.next_feeding_meal == MEAL_MORNING
    assert snap_night.next_feeding_tomorrow is True


async def test_nutrition_rer_calculations(hass: HomeAssistant) -> None:
    """Test RER calorie & gram recommendation across feeding goals."""
    entry = make_mock_entry(pet_weight_kg=30.0, target_weight_kg=25.0, kcal_per_100g=380.0)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    coord: PetCareCoordinator = hass.data[DOMAIN][entry.entry_id]
    maintain_grams = coord.data.recommended_grams_per_day
    assert maintain_grams is not None and maintain_grams > 0

    await coord.async_set_feeding_goal(GOAL_LOSE_WEIGHT)
    lose_grams = coord.data.recommended_grams_per_day
    assert lose_grams is not None and lose_grams < maintain_grams

    await coord.async_set_feeding_goal(GOAL_ACTIVE)
    active_grams = coord.data.recommended_grams_per_day
    assert active_grams is not None and active_grams > maintain_grams


async def test_smart_feeder_weight_tracking_and_mqtt_publish(hass: HomeAssistant) -> None:
    """Test automatic hopper deduction from feeder weight sensor and MQTT schedule sync."""
    mqtt_calls: list[dict] = []

    async def fake_mqtt_publish(call: ServiceCall) -> None:
        mqtt_calls.append(dict(call.data))

    hass.services.async_register("mqtt", "publish", fake_mqtt_publish)
    hass.states.async_set("sensor.feeder_weight_today", "0")
    hass.states.async_set("number.feeder_portion_weight", "7.0")

    entry = make_mock_entry(
        hopper_capacity_g=1200.0,
        feeder_weight_entity="sensor.feeder_weight_today",
        feeder_portion_weight_entity="number.feeder_portion_weight",
        feeder_mqtt_topic="zigbee2mqtt/PetFeeder/set",
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    coord: PetCareCoordinator = hass.data[DOMAIN][entry.entry_id]
    assert coord.data.portion_weight_g == 7.0

    # Valid feeder increase of 105 g -> deducted automatically
    hass.states.async_set("sensor.feeder_weight_today", "105")
    await hass.async_block_till_done()
    assert coord.data.hopper_remaining_g == 1095.0
    assert coord.data.fed_today_g == 105.0
    assert coord.data.feedings_today == 1

    # Implausible spike of +900 g -> ignored
    hass.states.async_set("sensor.feeder_weight_today", "1005")
    await hass.async_block_till_done()
    assert coord.data.hopper_remaining_g == 1095.0

    # Changing skip_midday publishes updated schedule over MQTT
    await coord.async_set_meal_skipped(MEAL_MIDDAY, True)
    await hass.async_block_till_done()
    assert len(mqtt_calls) == 1
    assert mqtt_calls[0]["topic"] == "zigbee2mqtt/PetFeeder/set"
    payload = json.loads(mqtt_calls[0]["payload"])
    assert len(payload["schedule"]) == 2
    assert payload["schedule"][0]["hour"] == 7
    assert payload["schedule"][1]["hour"] == 18

    # Midnight reset clears daily counters and skip flags
    await coord.async_reset_daily_counters()
    await hass.async_block_till_done()
    assert coord.data.fed_today_g == 0.0
    assert coord.data.feedings_today == 0
    assert coord.data.meals_skipped_today[MEAL_MIDDAY] is False


async def test_heat_cycle_phases_and_calendar_events(hass: HomeAssistant) -> None:
    """Test heat cycle phase calculation and optional calendar event creation."""
    cal_calls: list[dict] = []

    async def fake_calendar_create(call: ServiceCall) -> None:
        cal_calls.append(dict(call.data))

    hass.services.async_register("calendar", "create_event", fake_calendar_create)

    entry = make_mock_entry(
        pet_name="Nova",
        enable_heat_cycle=True,
        heat_last_start="2026-05-01",
        heat_interval_months=6.0,
        heat_duration_days=21,
        heat_calendar_entity="calendar.pet_heat",
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    coord: PetCareCoordinator = hass.data[DOMAIN][entry.entry_id]

    snap_day3 = coord.build_snapshot(now=datetime(2026, 5, 3, 12, 0, tzinfo=UTC))
    assert snap_day3.heat_active is True
    assert snap_day3.heat_day_in_cycle == 3
    assert snap_day3.heat_phase == HEAT_PHASE_PROESTRUS

    snap_day11 = coord.build_snapshot(now=datetime(2026, 5, 11, 12, 0, tzinfo=UTC))
    assert snap_day11.heat_active is True
    assert snap_day11.heat_phase == HEAT_PHASE_ESTRUS

    snap_day18 = coord.build_snapshot(now=datetime(2026, 5, 18, 12, 0, tzinfo=UTC))
    assert snap_day18.heat_active is True
    assert snap_day18.heat_phase == HEAT_PHASE_LATE

    snap_after = coord.build_snapshot(now=datetime(2026, 6, 1, 12, 0, tzinfo=UTC))
    assert snap_after.heat_active is False
    assert snap_after.heat_phase == HEAT_PHASE_INACTIVE
    assert snap_after.heat_next_estimated_date == "2026-11-01"

    # Triggering start_heat_cycle creates 4 calendar events
    await coord.async_start_heat_cycle(start_date="2026-06-10")
    await hass.async_block_till_done()
    assert coord.data.heat_last_start_date == "2026-06-10"
    assert len(cal_calls) == 4
    assert all(c["entity_id"] == "calendar.pet_heat" for c in cal_calls)


def test_add_months_fractional_clamps_month_end() -> None:
    """Test fractional month addition handles month-end clamping safely."""
    from datetime import date

    assert add_months_fractional(date(2026, 1, 31), 1.0) == date(2026, 2, 28)
    assert add_months_fractional(date(2026, 5, 1), 6.5) == date(2026, 11, 16)


def test_age_months_and_food_type_helpers() -> None:
    """Test age in months calculation and comma-separated food type parsing."""
    from datetime import date

    assert calculate_age_months(None, date(2026, 5, 1)) is None
    assert calculate_age_months(date(2026, 6, 1), date(2026, 5, 1)) is None
    assert calculate_age_months(date(2024, 5, 15), date(2026, 5, 10)) == 23
    assert calculate_age_months(date(2024, 5, 15), date(2026, 5, 15)) == 24

    assert parse_food_types(None) == ["Standard", "Puppy", "Adult", "Light", "Senior"]
    assert parse_food_types("") == ["Standard", "Puppy", "Adult", "Light", "Senior"]
    assert parse_food_types(" Dry, Wet , Light, Dry ") == ["Dry", "Wet", "Light"]


async def test_meal_status_persistence_and_midnight_reset(hass: HomeAssistant) -> None:
    """Test meal status persistence across reload, log_feeding sync, and midnight reset."""
    entry = make_mock_entry(entry_id="persist_pet", food_types="Standard, Sensitive, Senior")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    coord: PetCareCoordinator = hass.data[DOMAIN][entry.entry_id]
    await coord.async_set_meal_status(MEAL_MORNING, MEAL_STATUS_PENDING)
    await coord.async_log_feeding(grams=90.0, meal=MEAL_EVENING)
    await coord.async_set_food_type("Sensitive")

    assert coord.data.meal_statuses[MEAL_MORNING] == MEAL_STATUS_PENDING
    assert coord.data.meal_statuses[MEAL_EVENING] == MEAL_STATUS_DONE
    assert coord.data.food_type == "Sensitive"

    # Reload config entry -> state must be restored from persistent storage
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    reloaded: PetCareCoordinator = hass.data[DOMAIN][entry.entry_id]
    assert reloaded.data.meal_statuses[MEAL_MORNING] == MEAL_STATUS_PENDING
    assert reloaded.data.meal_statuses[MEAL_EVENING] == MEAL_STATUS_DONE
    assert reloaded.data.food_type == "Sensitive"

    # Midnight reset brings all meal statuses back to pending
    await reloaded.async_reset_daily_counters()
    snap = reloaded.build_snapshot(now=datetime(2026, 5, 1, 6, 0, tzinfo=UTC))
    assert snap.meal_statuses[MEAL_MORNING] == MEAL_STATUS_PENDING
    assert snap.meal_statuses[MEAL_MIDDAY] == MEAL_STATUS_PENDING
    assert snap.meal_statuses[MEAL_EVENING] == MEAL_STATUS_PENDING


async def test_feeder_feeding_marks_only_one_meal_done(hass: HomeAssistant) -> None:
    """One automatic feeding must complete exactly one meal, not two."""
    hass.states.async_set("sensor.feeder_weight_today", "0")
    entry = make_mock_entry(hopper_capacity_g=1200.0, feeder_weight_entity="sensor.feeder_weight_today")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coord: PetCareCoordinator = hass.data[DOMAIN][entry.entry_id]
    grams = coord._effective_grams_per_meal()

    for number, meal in enumerate((MEAL_MORNING, MEAL_MIDDAY, MEAL_EVENING), start=1):
        hass.states.async_set("sensor.feeder_weight_today", str(grams * number))
        await hass.async_block_till_done()
        statuses = coord.build_snapshot(datetime(2026, 12, 25, 0, 5, tzinfo=UTC)).meal_statuses
        assert [s for s in statuses.values()].count(MEAL_STATUS_DONE) == number
        assert statuses[meal] == MEAL_STATUS_DONE
        assert coord.data.feeding_log_today[-1]["meal"] == meal
