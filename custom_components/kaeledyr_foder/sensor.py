"""Sensor platform for Kæledyr & Foder."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfMass, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    HEAT_PHASE_OPTIONS,
    HOPPER_STATUS_OPTIONS,
    MEAL_EVENING,
    MEAL_MIDDAY,
    MEAL_MORNING,
    MEAL_STATUS_OPTIONS,
)
from .coordinator import PetCareCoordinator, PetCareSnapshot
from .entity import PetCareEntity


@dataclass(frozen=True, kw_only=True)
class PetCareSensorDescription(SensorEntityDescription):
    """Describe a Kæledyr & Foder sensor entity."""

    value_fn: Callable[[PetCareSnapshot], Any]
    attrs_fn: Callable[[PetCareSnapshot], dict[str, Any]] | None = None
    requires_heat_cycle: bool = False


def _meal_status_value(snapshot: PetCareSnapshot, meal: str) -> str | None:
    """Return meal status enum value or None if the meal is disabled."""
    status = snapshot.meal_statuses.get(meal)
    return status if status in MEAL_STATUS_OPTIONS else None


def _meal_status_attrs(snapshot: PetCareSnapshot, meal: str) -> dict[str, Any]:
    """Return meal schedule metadata for a meal status sensor."""
    return {
        "meal_time": snapshot.meal_times.get(meal),
        "enabled": snapshot.meals_enabled.get(meal, False),
        "skipped_today": snapshot.meals_skipped_today.get(meal, False),
        "schedule_enabled": snapshot.schedule_enabled,
    }


SENSOR_DESCRIPTIONS: tuple[PetCareSensorDescription, ...] = (
    PetCareSensorDescription(
        key="hopper_remaining",
        icon="mdi:food-drumstick",
        device_class=SensorDeviceClass.WEIGHT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfMass.GRAMS,
        suggested_display_precision=0,
        value_fn=lambda s: s.hopper_remaining_g,
        attrs_fn=lambda s: {
            "capacity_g": s.hopper_capacity_g,
            "percent": s.hopper_percent,
            "status": s.hopper_status,
            "low_food_warning_g": s.low_food_warning_g,
        },
    ),
    PetCareSensorDescription(
        key="hopper_percent",
        icon="mdi:gauge",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=1,
        value_fn=lambda s: s.hopper_percent,
        attrs_fn=lambda s: {
            "remaining_g": s.hopper_remaining_g,
            "capacity_g": s.hopper_capacity_g,
            "status": s.hopper_status,
        },
    ),
    PetCareSensorDescription(
        key="hopper_status",
        icon="mdi:cup",
        device_class=SensorDeviceClass.ENUM,
        options=HOPPER_STATUS_OPTIONS,
        value_fn=lambda s: s.hopper_status,
        attrs_fn=lambda s: {
            "remaining_g": s.hopper_remaining_g,
            "percent": s.hopper_percent,
        },
    ),
    PetCareSensorDescription(
        key="days_remaining",
        icon="mdi:calendar-clock",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.DAYS,
        suggested_display_precision=1,
        value_fn=lambda s: s.days_remaining,
        attrs_fn=lambda s: {
            "remaining_g": s.hopper_remaining_g,
            "daily_ration_g": s.daily_ration_g,
        },
    ),
    PetCareSensorDescription(
        key="fed_today",
        icon="mdi:bowl-mix",
        device_class=SensorDeviceClass.WEIGHT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfMass.GRAMS,
        suggested_display_precision=0,
        value_fn=lambda s: s.fed_today_g,
        attrs_fn=lambda s: {
            "feedings_today": s.feedings_today,
            "daily_ration_g": s.daily_ration_g,
            "grams_per_meal": s.grams_per_meal,
            "meal_statuses": s.meal_statuses,
            "feeding_log": s.feeding_log_today,
        },
    ),
    PetCareSensorDescription(
        key="feedings_today",
        icon="mdi:counter",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda s: s.feedings_today,
        attrs_fn=lambda s: {
            "fed_today_g": s.fed_today_g,
            "active_meals": s.active_meals_count,
            "meal_statuses": s.meal_statuses,
            "feeding_log": s.feeding_log_today,
        },
    ),
    PetCareSensorDescription(
        key="next_feeding",
        icon="mdi:clock-outline",
        value_fn=lambda s: s.next_feeding_time_str,
        attrs_fn=lambda s: {
            "next_feeding_iso": s.next_feeding_iso,
            "meal": s.next_feeding_meal,
            "tomorrow": s.next_feeding_tomorrow,
            "grams": s.grams_per_meal,
            "portions": s.portions_per_meal,
            "schedule_enabled": s.schedule_enabled,
            "meal_times": s.meal_times,
        },
    ),
    PetCareSensorDescription(
        key="morning_meal_status",
        icon="mdi:weather-sunset-up",
        device_class=SensorDeviceClass.ENUM,
        options=MEAL_STATUS_OPTIONS,
        value_fn=lambda s: _meal_status_value(s, MEAL_MORNING),
        attrs_fn=lambda s: _meal_status_attrs(s, MEAL_MORNING),
    ),
    PetCareSensorDescription(
        key="midday_meal_status",
        icon="mdi:white-balance-sunny",
        device_class=SensorDeviceClass.ENUM,
        options=MEAL_STATUS_OPTIONS,
        value_fn=lambda s: _meal_status_value(s, MEAL_MIDDAY),
        attrs_fn=lambda s: _meal_status_attrs(s, MEAL_MIDDAY),
    ),
    PetCareSensorDescription(
        key="evening_meal_status",
        icon="mdi:weather-sunset-down",
        device_class=SensorDeviceClass.ENUM,
        options=MEAL_STATUS_OPTIONS,
        value_fn=lambda s: _meal_status_value(s, MEAL_EVENING),
        attrs_fn=lambda s: _meal_status_attrs(s, MEAL_EVENING),
    ),
    PetCareSensorDescription(
        key="age_months",
        icon="mdi:cake-variant",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.MONTHS,
        suggested_display_precision=0,
        value_fn=lambda s: s.age_months,
    ),
    PetCareSensorDescription(
        key="recommended_daily_ration",
        icon="mdi:scale",
        device_class=SensorDeviceClass.WEIGHT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfMass.GRAMS,
        suggested_display_precision=0,
        value_fn=lambda s: s.recommended_grams_per_day,
        attrs_fn=lambda s: {
            "recommended_kcal": s.recommended_kcal_per_day,
            "planned_kcal": s.planned_kcal_per_day,
            "kcal_per_100g": s.kcal_per_100g,
            "deviation_percent": s.ration_deviation_percent,
            "recommended_portions_per_meal": s.recommended_portions_per_meal,
            "feeding_goal": s.feeding_goal,
            "pet_weight_kg": s.pet_weight_kg,
            "target_weight_kg": s.target_weight_kg,
            "age_months": s.age_months,
        },
    ),
    PetCareSensorDescription(
        key="heat_cycle_status",
        icon="mdi:paw",
        device_class=SensorDeviceClass.ENUM,
        options=HEAT_PHASE_OPTIONS,
        requires_heat_cycle=True,
        value_fn=lambda s: s.heat_phase,
        attrs_fn=lambda s: {
            "last_start_date": s.heat_last_start_date,
            "day_in_cycle": s.heat_day_in_cycle,
            "expected_end_date": s.heat_expected_end_date,
            "next_estimated_date": s.heat_next_estimated_date,
            "days_until_next": s.heat_days_until_next,
            "interval_months": s.heat_interval_months,
            "duration_days": s.heat_duration_days,
        },
    ),
    PetCareSensorDescription(
        key="days_until_next_heat",
        icon="mdi:calendar-heart",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.DAYS,
        requires_heat_cycle=True,
        value_fn=lambda s: s.heat_days_until_next,
        attrs_fn=lambda s: {
            "next_estimated_date": s.heat_next_estimated_date,
            "last_start_date": s.heat_last_start_date,
            "phase": s.heat_phase,
        },
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Kæledyr & Foder sensors from a config entry."""
    coordinator: PetCareCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        PetCareSensor(coordinator, description)
        for description in SENSOR_DESCRIPTIONS
        if not description.requires_heat_cycle or coordinator.heat_cycle_enabled
    ]
    async_add_entities(entities)


class PetCareSensor(PetCareEntity, SensorEntity):
    """Representation of a Kæledyr & Foder sensor."""

    entity_description: PetCareSensorDescription

    def __init__(
        self,
        coordinator: PetCareCoordinator,
        description: PetCareSensorDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Return the sensor value."""
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return additional attributes if defined."""
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data)
