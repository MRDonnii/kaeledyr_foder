"""Config flow and options flow for Kæledyr & Foder."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_BIRTH_DATE,
    CONF_DAILY_RATION_G,
    CONF_ENABLE_HEAT_CYCLE,
    CONF_EVENING_TIME,
    CONF_FEEDER_MQTT_TOPIC,
    CONF_FEEDER_PORTION_WEIGHT_ENTITY,
    CONF_FEEDER_WEIGHT_ENTITY,
    CONF_FEEDING_GOAL,
    CONF_FEEDING_TOLERANCE_G,
    CONF_FOOD_TYPES,
    CONF_HEAT_CALENDAR_ENTITY,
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
    DEFAULT_DAILY_RATION_G,
    DEFAULT_ENABLE_HEAT_CYCLE,
    DEFAULT_EVENING_TIME,
    DEFAULT_FEEDING_GOAL,
    DEFAULT_FEEDING_TOLERANCE_G,
    DEFAULT_FOOD_TYPES_STR,
    DEFAULT_HEAT_DURATION_DAYS,
    DEFAULT_HEAT_INTERVAL_MONTHS,
    DEFAULT_HOPPER_CAPACITY_G,
    DEFAULT_KCAL_PER_100G,
    DEFAULT_LOW_FOOD_WARNING_G,
    DEFAULT_MIDDAY_TIME,
    DEFAULT_MORNING_TIME,
    DEFAULT_PET_SPECIES,
    DEFAULT_PET_WEIGHT_KG,
    DEFAULT_PORTION_WEIGHT_G,
    DEFAULT_PORTIONS_PER_MEAL,
    DEFAULT_TARGET_WEIGHT_KG,
    DOMAIN,
    FEEDING_GOALS,
    SPECIES_OPTIONS,
)
from .coordinator import parse_date_str

TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)(?::([0-5]\d))?$")


def _is_valid_time(value: str) -> bool:
    """Validate HH:MM or HH:MM:SS string."""
    return bool(TIME_RE.match((value or "").strip()))


def _is_valid_optional_date(value: str | None) -> bool:
    """Validate empty or ISO YYYY-MM-DD date string."""
    if not value or not str(value).strip():
        return True
    return parse_date_str(value) is not None


def _build_pet_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Step 1: Basic pet profile and hopper/ration settings."""
    return vol.Schema(
        {
            vol.Required(CONF_PET_NAME, default=defaults.get(CONF_PET_NAME, "")): selector.TextSelector(),
            vol.Required(
                CONF_PET_SPECIES, default=defaults.get(CONF_PET_SPECIES, DEFAULT_PET_SPECIES)
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=SPECIES_OPTIONS,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                    translation_key="pet_species",
                )
            ),
            vol.Optional(CONF_BIRTH_DATE, default=defaults.get(CONF_BIRTH_DATE, "")): selector.TextSelector(),
            vol.Required(
                CONF_HOPPER_CAPACITY_G,
                default=defaults.get(CONF_HOPPER_CAPACITY_G, DEFAULT_HOPPER_CAPACITY_G),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=100, max=20000, step=10, unit_of_measurement="g")
            ),
            vol.Required(
                CONF_LOW_FOOD_WARNING_G,
                default=defaults.get(CONF_LOW_FOOD_WARNING_G, DEFAULT_LOW_FOOD_WARNING_G),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=20, max=5000, step=10, unit_of_measurement="g")
            ),
            vol.Required(
                CONF_DAILY_RATION_G,
                default=defaults.get(CONF_DAILY_RATION_G, DEFAULT_DAILY_RATION_G),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=10, max=3000, step=5, unit_of_measurement="g")
            ),
            vol.Required(
                CONF_PET_WEIGHT_KG,
                default=defaults.get(CONF_PET_WEIGHT_KG, DEFAULT_PET_WEIGHT_KG),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=0.5, max=100.0, step=0.1, unit_of_measurement="kg")
            ),
            vol.Required(
                CONF_TARGET_WEIGHT_KG,
                default=defaults.get(CONF_TARGET_WEIGHT_KG, DEFAULT_TARGET_WEIGHT_KG),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=0.5, max=100.0, step=0.5, unit_of_measurement="kg")
            ),
            vol.Required(
                CONF_KCAL_PER_100G,
                default=defaults.get(CONF_KCAL_PER_100G, DEFAULT_KCAL_PER_100G),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=100, max=600, step=1, unit_of_measurement="kcal/100g")
            ),
            vol.Required(
                CONF_FEEDING_GOAL,
                default=defaults.get(CONF_FEEDING_GOAL, DEFAULT_FEEDING_GOAL),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=FEEDING_GOALS,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                    translation_key="feeding_goal",
                )
            ),
        }
    )


def _build_schedule_feeder_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Step 2: Meal times, portions, optional smart feeder, and optional heat cycle."""
    return vol.Schema(
        {
            vol.Required(
                CONF_MORNING_TIME, default=defaults.get(CONF_MORNING_TIME, DEFAULT_MORNING_TIME)
            ): selector.TextSelector(),
            vol.Required(
                CONF_MIDDAY_TIME, default=defaults.get(CONF_MIDDAY_TIME, DEFAULT_MIDDAY_TIME)
            ): selector.TextSelector(),
            vol.Required(
                CONF_EVENING_TIME, default=defaults.get(CONF_EVENING_TIME, DEFAULT_EVENING_TIME)
            ): selector.TextSelector(),
            vol.Required(
                CONF_PORTIONS_PER_MEAL,
                default=defaults.get(CONF_PORTIONS_PER_MEAL, DEFAULT_PORTIONS_PER_MEAL),
            ): selector.NumberSelector(selector.NumberSelectorConfig(min=1, max=50, step=1)),
            vol.Required(
                CONF_PORTION_WEIGHT_G,
                default=defaults.get(CONF_PORTION_WEIGHT_G, DEFAULT_PORTION_WEIGHT_G),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=1.0, max=100.0, step=0.5, unit_of_measurement="g")
            ),
            vol.Required(
                CONF_FEEDING_TOLERANCE_G,
                default=defaults.get(CONF_FEEDING_TOLERANCE_G, DEFAULT_FEEDING_TOLERANCE_G),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=0, max=150, step=1, unit_of_measurement="g")
            ),
            vol.Optional(
                CONF_FEEDER_WEIGHT_ENTITY,
                description={"suggested_value": defaults.get(CONF_FEEDER_WEIGHT_ENTITY, "")},
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")),
            vol.Optional(
                CONF_FEEDER_PORTION_WEIGHT_ENTITY,
                description={"suggested_value": defaults.get(CONF_FEEDER_PORTION_WEIGHT_ENTITY, "")},
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain=["number", "sensor"])),
            vol.Optional(
                CONF_FEEDER_MQTT_TOPIC,
                default=defaults.get(CONF_FEEDER_MQTT_TOPIC, ""),
            ): selector.TextSelector(),
            vol.Required(
                CONF_ENABLE_HEAT_CYCLE,
                default=defaults.get(CONF_ENABLE_HEAT_CYCLE, DEFAULT_ENABLE_HEAT_CYCLE),
            ): selector.BooleanSelector(),
        }
    )


def _build_heat_cycle_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Step 3 (optional): Heat cycle configuration."""
    return vol.Schema(
        {
            vol.Optional(CONF_HEAT_LAST_START, default=defaults.get(CONF_HEAT_LAST_START, "")): selector.TextSelector(),
            vol.Required(
                CONF_HEAT_INTERVAL_MONTHS,
                default=defaults.get(CONF_HEAT_INTERVAL_MONTHS, DEFAULT_HEAT_INTERVAL_MONTHS),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=3.0, max=12.0, step=0.5, unit_of_measurement="mdr")
            ),
            vol.Required(
                CONF_HEAT_DURATION_DAYS,
                default=defaults.get(CONF_HEAT_DURATION_DAYS, DEFAULT_HEAT_DURATION_DAYS),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=10, max=35, step=1, unit_of_measurement="dage")
            ),
            vol.Optional(
                CONF_HEAT_CALENDAR_ENTITY,
                description={"suggested_value": defaults.get(CONF_HEAT_CALENDAR_ENTITY, "")},
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="calendar")),
        }
    )


class PetCareConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Kæledyr & Foder."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Handle step 1: Pet profile and hopper basics."""
        errors: dict[str, str] = {}
        if user_input is not None:
            pet_name = str(user_input.get(CONF_PET_NAME, "")).strip()
            if not pet_name:
                errors[CONF_PET_NAME] = "invalid_name"
            elif not _is_valid_optional_date(user_input.get(CONF_BIRTH_DATE)):
                errors[CONF_BIRTH_DATE] = "invalid_date"
            else:
                self._data.update(user_input)
                self._data[CONF_PET_NAME] = pet_name
                return await self.async_step_schedule()

        return self.async_show_form(
            step_id="user",
            data_schema=_build_pet_schema(user_input or self._data),
            errors=errors,
        )

    async def async_step_schedule(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Handle step 2: Feeding schedule, smart feeder, and heat cycle toggle."""
        errors: dict[str, str] = {}
        if user_input is not None:
            for field in (CONF_MORNING_TIME, CONF_MIDDAY_TIME, CONF_EVENING_TIME):
                if not _is_valid_time(str(user_input.get(field, ""))):
                    errors[field] = "invalid_time"

            if not errors:
                self._data.update(user_input)
                if self._data.get(CONF_ENABLE_HEAT_CYCLE):
                    return await self.async_step_heat_cycle()
                return self.async_create_entry(title=self._data[CONF_PET_NAME], data=self._data)

        return self.async_show_form(
            step_id="schedule",
            data_schema=_build_schedule_feeder_schema(user_input or self._data),
            errors=errors,
        )

    async def async_step_heat_cycle(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Handle step 3: Optional heat cycle tracker settings."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if not _is_valid_optional_date(user_input.get(CONF_HEAT_LAST_START)):
                errors[CONF_HEAT_LAST_START] = "invalid_date"
            else:
                self._data.update(user_input)
                return self.async_create_entry(title=self._data[CONF_PET_NAME], data=self._data)

        return self.async_show_form(
            step_id="heat_cycle",
            data_schema=_build_heat_cycle_schema(user_input or self._data),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Create the options flow."""
        return PetCareOptionsFlow(config_entry)


class PetCareOptionsFlow(OptionsFlow):
    """Handle options flow for Kæledyr & Foder."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._config_entry = config_entry
        self._options: dict[str, Any] = {**config_entry.data, **config_entry.options}

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Step 1 of options: Schedule, feeder, nutrition, and heat cycle toggle."""
        errors: dict[str, str] = {}
        if user_input is not None:
            for field in (CONF_MORNING_TIME, CONF_MIDDAY_TIME, CONF_EVENING_TIME):
                if not _is_valid_time(str(user_input.get(field, ""))):
                    errors[field] = "invalid_time"
            if not _is_valid_optional_date(user_input.get(CONF_BIRTH_DATE)):
                errors[CONF_BIRTH_DATE] = "invalid_date"

            if not errors:
                self._options.update(user_input)
                if self._options.get(CONF_ENABLE_HEAT_CYCLE):
                    return await self.async_step_heat_cycle()
                return self.async_create_entry(title="", data=self._options)

        defaults = user_input or self._options
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_BIRTH_DATE, default=defaults.get(CONF_BIRTH_DATE, "")
                ): selector.TextSelector(),
                vol.Optional(
                    CONF_FOOD_TYPES,
                    default=defaults.get(CONF_FOOD_TYPES) or DEFAULT_FOOD_TYPES_STR,
                ): selector.TextSelector(),
                vol.Required(
                    CONF_KCAL_PER_100G,
                    default=defaults.get(CONF_KCAL_PER_100G, DEFAULT_KCAL_PER_100G),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=100, max=600, step=1, unit_of_measurement="kcal/100g")
                ),
                vol.Required(
                    CONF_MORNING_TIME, default=defaults.get(CONF_MORNING_TIME, DEFAULT_MORNING_TIME)
                ): selector.TextSelector(),
                vol.Required(
                    CONF_MIDDAY_TIME, default=defaults.get(CONF_MIDDAY_TIME, DEFAULT_MIDDAY_TIME)
                ): selector.TextSelector(),
                vol.Required(
                    CONF_EVENING_TIME, default=defaults.get(CONF_EVENING_TIME, DEFAULT_EVENING_TIME)
                ): selector.TextSelector(),
                vol.Required(
                    CONF_PORTION_WEIGHT_G,
                    default=defaults.get(CONF_PORTION_WEIGHT_G, DEFAULT_PORTION_WEIGHT_G),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=1.0, max=100.0, step=0.5, unit_of_measurement="g")
                ),
                vol.Required(
                    CONF_FEEDING_TOLERANCE_G,
                    default=defaults.get(CONF_FEEDING_TOLERANCE_G, DEFAULT_FEEDING_TOLERANCE_G),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0, max=150, step=1, unit_of_measurement="g")
                ),
                vol.Optional(
                    CONF_FEEDER_WEIGHT_ENTITY,
                    description={"suggested_value": defaults.get(CONF_FEEDER_WEIGHT_ENTITY, "")},
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")),
                vol.Optional(
                    CONF_FEEDER_PORTION_WEIGHT_ENTITY,
                    description={"suggested_value": defaults.get(CONF_FEEDER_PORTION_WEIGHT_ENTITY, "")},
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain=["number", "sensor"])),
                vol.Optional(
                    CONF_FEEDER_MQTT_TOPIC,
                    default=defaults.get(CONF_FEEDER_MQTT_TOPIC, ""),
                ): selector.TextSelector(),
                vol.Required(
                    CONF_ENABLE_HEAT_CYCLE,
                    default=defaults.get(CONF_ENABLE_HEAT_CYCLE, DEFAULT_ENABLE_HEAT_CYCLE),
                ): selector.BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)

    async def async_step_heat_cycle(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Step 2 of options: Heat cycle settings."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if not _is_valid_optional_date(user_input.get(CONF_HEAT_LAST_START)):
                errors[CONF_HEAT_LAST_START] = "invalid_date"
            else:
                self._options.update(user_input)
                return self.async_create_entry(title="", data=self._options)

        return self.async_show_form(
            step_id="heat_cycle",
            data_schema=_build_heat_cycle_schema(user_input or self._options),
            errors=errors,
        )
