"""Tests for config flow and options flow."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.kaeledyr_foder.const import (
    CONF_BIRTH_DATE,
    CONF_DAILY_RATION_G,
    CONF_ENABLE_HEAT_CYCLE,
    CONF_EVENING_TIME,
    CONF_FEEDING_GOAL,
    CONF_FEEDING_TOLERANCE_G,
    CONF_FOOD_TYPES,
    CONF_HEAT_DURATION_DAYS,
    CONF_HEAT_INTERVAL_MONTHS,
    CONF_HEAT_LAST_START,
    CONF_HOPPER_CAPACITY_G,
    CONF_KCAL_PER_100G,
    CONF_LOW_FOOD_WARNING_G,
    CONF_MIDDAY_TIME,
    CONF_MORNING_TIME,
    CONF_PET_NAME,
    CONF_PET_SPECIES,
    CONF_PET_WEIGHT_KG,
    CONF_PORTION_WEIGHT_G,
    CONF_PORTIONS_PER_MEAL,
    CONF_TARGET_WEIGHT_KG,
    DOMAIN,
    GOAL_MAINTAIN,
    SPECIES_CAT,
    SPECIES_DOG,
)
from tests.conftest import make_mock_entry


async def test_config_flow_without_heat_cycle(hass: HomeAssistant) -> None:
    """Test two-step config flow when heat cycle tracker is disabled."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_PET_NAME: "Milo",
            CONF_PET_SPECIES: SPECIES_CAT,
            CONF_BIRTH_DATE: "2024-03-15",
            CONF_HOPPER_CAPACITY_G: 800,
            CONF_LOW_FOOD_WARNING_G: 150,
            CONF_DAILY_RATION_G: 60,
            CONF_PET_WEIGHT_KG: 4.5,
            CONF_TARGET_WEIGHT_KG: 4.5,
            CONF_KCAL_PER_100G: 390,
            CONF_FEEDING_GOAL: GOAL_MAINTAIN,
        },
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "schedule"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_MORNING_TIME: "07:00",
            CONF_MIDDAY_TIME: "12:30",
            CONF_EVENING_TIME: "18:00",
            CONF_PORTIONS_PER_MEAL: 4,
            CONF_PORTION_WEIGHT_G: 5.0,
            CONF_FEEDING_TOLERANCE_G: 10,
            CONF_ENABLE_HEAT_CYCLE: False,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Milo"
    assert result["data"][CONF_PET_NAME] == "Milo"
    assert result["data"][CONF_ENABLE_HEAT_CYCLE] is False


async def test_config_flow_with_heat_cycle(hass: HomeAssistant) -> None:
    """Test three-step config flow when heat cycle tracker is enabled."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_PET_NAME: "Luna",
            CONF_PET_SPECIES: SPECIES_DOG,
            CONF_BIRTH_DATE: "",
            CONF_HOPPER_CAPACITY_G: 1500,
            CONF_LOW_FOOD_WARNING_G: 300,
            CONF_DAILY_RATION_G: 300,
            CONF_PET_WEIGHT_KG: 28.0,
            CONF_TARGET_WEIGHT_KG: 26.0,
            CONF_KCAL_PER_100G: 375,
            CONF_FEEDING_GOAL: GOAL_MAINTAIN,
        },
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_MORNING_TIME: "07:30",
            CONF_MIDDAY_TIME: "13:00",
            CONF_EVENING_TIME: "18:30",
            CONF_PORTIONS_PER_MEAL: 15,
            CONF_PORTION_WEIGHT_G: 6.5,
            CONF_FEEDING_TOLERANCE_G: 25,
            CONF_ENABLE_HEAT_CYCLE: True,
        },
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "heat_cycle"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_HEAT_LAST_START: "2026-06-01",
            CONF_HEAT_INTERVAL_MONTHS: 6.0,
            CONF_HEAT_DURATION_DAYS: 21,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Luna"
    assert result["data"][CONF_HEAT_LAST_START] == "2026-06-01"


async def test_config_flow_validation_errors(hass: HomeAssistant) -> None:
    """Test invalid name, date, and time validation."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_PET_NAME: "   ",
            CONF_PET_SPECIES: SPECIES_DOG,
            CONF_BIRTH_DATE: "",
            CONF_HOPPER_CAPACITY_G: 1200,
            CONF_LOW_FOOD_WARNING_G: 250,
            CONF_DAILY_RATION_G: 270,
            CONF_PET_WEIGHT_KG: 20.0,
            CONF_TARGET_WEIGHT_KG: 20.0,
            CONF_KCAL_PER_100G: 380,
            CONF_FEEDING_GOAL: GOAL_MAINTAIN,
        },
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_PET_NAME: "invalid_name"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_PET_NAME: "Bella",
            CONF_PET_SPECIES: SPECIES_DOG,
            CONF_BIRTH_DATE: "not-a-date",
            CONF_HOPPER_CAPACITY_G: 1200,
            CONF_LOW_FOOD_WARNING_G: 250,
            CONF_DAILY_RATION_G: 270,
            CONF_PET_WEIGHT_KG: 20.0,
            CONF_TARGET_WEIGHT_KG: 20.0,
            CONF_KCAL_PER_100G: 380,
            CONF_FEEDING_GOAL: GOAL_MAINTAIN,
        },
    )
    assert result["errors"] == {CONF_BIRTH_DATE: "invalid_date"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_PET_NAME: "Bella",
            CONF_PET_SPECIES: SPECIES_DOG,
            CONF_BIRTH_DATE: "2024-01-10",
            CONF_HOPPER_CAPACITY_G: 1200,
            CONF_LOW_FOOD_WARNING_G: 250,
            CONF_DAILY_RATION_G: 270,
            CONF_PET_WEIGHT_KG: 20.0,
            CONF_TARGET_WEIGHT_KG: 20.0,
            CONF_KCAL_PER_100G: 380,
            CONF_FEEDING_GOAL: GOAL_MAINTAIN,
        },
    )
    assert result["step_id"] == "schedule"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_MORNING_TIME: "25:99",
            CONF_MIDDAY_TIME: "13:00",
            CONF_EVENING_TIME: "18:30",
            CONF_PORTIONS_PER_MEAL: 15,
            CONF_PORTION_WEIGHT_G: 6.0,
            CONF_FEEDING_TOLERANCE_G: 30,
            CONF_ENABLE_HEAT_CYCLE: False,
        },
    )
    assert result["errors"] == {CONF_MORNING_TIME: "invalid_time"}


async def test_options_flow_enable_heat_cycle(hass: HomeAssistant) -> None:
    """Test updating options and enabling heat cycle."""
    entry = make_mock_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_BIRTH_DATE: "2024-02-01",
            CONF_FOOD_TYPES: "Dry, Wet, Light, Senior",
            CONF_KCAL_PER_100G: 360,
            CONF_MORNING_TIME: "08:00",
            CONF_MIDDAY_TIME: "13:00",
            CONF_EVENING_TIME: "19:00",
            CONF_PORTION_WEIGHT_G: 6.5,
            CONF_FEEDING_TOLERANCE_G: 25,
            CONF_ENABLE_HEAT_CYCLE: True,
        },
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "heat_cycle"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_HEAT_LAST_START: "2026-05-10",
            CONF_HEAT_INTERVAL_MONTHS: 6.5,
            CONF_HEAT_DURATION_DAYS: 21,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_ENABLE_HEAT_CYCLE] is True
    assert entry.options[CONF_FOOD_TYPES] == "Dry, Wet, Light, Senior"
    assert entry.options[CONF_MORNING_TIME] == "08:00"
    assert entry.options[CONF_HEAT_INTERVAL_MONTHS] == 6.5
