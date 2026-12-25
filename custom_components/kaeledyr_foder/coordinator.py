"""Data coordinator and domain logic for Kæledyr & Foder."""

from __future__ import annotations

import calendar
import json
import logging
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.event import (
    EventStateChangedData,
    async_track_state_change_event,
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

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
    DEFAULT_FOOD_TYPES,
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
    GOAL_LOSE_WEIGHT,
    GOAL_RER_FACTORS,
    HEAT_PHASE_ESTRUS,
    HEAT_PHASE_INACTIVE,
    HEAT_PHASE_LATE,
    HEAT_PHASE_PROESTRUS,
    HEAT_PHASE_UNKNOWN,
    HOPPER_STATUS_CRITICAL,
    HOPPER_STATUS_GOOD,
    HOPPER_STATUS_LOW,
    HOPPER_STATUS_MEDIUM,
    MEAL_EVENING,
    MEAL_MIDDAY,
    MEAL_MISSED_GRACE_MINUTES,
    MEAL_MORNING,
    MEAL_ORDER,
    MEAL_STATUS_DISABLED,
    MEAL_STATUS_DONE,
    MEAL_STATUS_MISSED,
    MEAL_STATUS_OPTIONS,
    MEAL_STATUS_PENDING,
    MEAL_STATUS_SKIPPED,
)
from .storage import PetCareStorage

_LOGGER = logging.getLogger(__name__)


def parse_time_str(value: str, fallback: str) -> time:
    """Parse an HH:MM or HH:MM:SS time string safely."""
    raw = (value or fallback).strip()
    parts = raw.split(":")
    try:
        hour = int(parts[0])
        minute = int(parts[1]) if len(parts) > 1 else 0
        second = int(parts[2]) if len(parts) > 2 else 0
        if 0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59:
            return time(hour=hour, minute=minute, second=second)
    except (ValueError, IndexError):
        pass
    fb_parts = fallback.split(":")
    return time(hour=int(fb_parts[0]), minute=int(fb_parts[1]))


def parse_date_str(value: str | None) -> date | None:
    """Parse an ISO YYYY-MM-DD date string safely."""
    if not value:
        return None
    raw = str(value).strip()
    if not raw or raw.lower() in (STATE_UNKNOWN, STATE_UNAVAILABLE, "none"):
        return None
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        return None


def add_months_fractional(start: date, months: float) -> date:
    """Add fractional months to a date safely (clamping day to month end)."""
    whole_months = int(months)
    frac_months = months - whole_months
    month_index = (start.month - 1) + whole_months
    target_year = start.year + month_index // 12
    target_month = (month_index % 12) + 1
    last_day = calendar.monthrange(target_year, target_month)[1]
    base_date = date(target_year, target_month, min(start.day, last_day))
    extra_days = round(frac_months * 30.4)
    return base_date + timedelta(days=extra_days)


def calculate_age_months(birth_date: date | None, today: date) -> int | None:
    """Calculate age in full months."""
    if birth_date is None or birth_date > today:
        return None
    months = (today.year - birth_date.year) * 12 + (today.month - birth_date.month)
    if today.day < birth_date.day:
        months -= 1
    return max(0, months)


def parse_food_types(value: str | list[str] | None) -> list[str]:
    """Parse comma-separated or list food types, falling back to defaults."""
    raw_items: list[Any]
    if isinstance(value, list):
        raw_items = value
    elif isinstance(value, str):
        raw_items = value.split(",")
    else:
        raw_items = []

    items: list[str] = []
    for item in raw_items:
        cleaned = str(item).strip()
        if cleaned and cleaned not in items:
            items.append(cleaned)
    return items if items else list(DEFAULT_FOOD_TYPES)


@dataclass
class PetCareSnapshot:
    """Computed state snapshot exposed to entities."""

    # Hopper
    hopper_capacity_g: float
    hopper_remaining_g: float
    hopper_percent: float
    hopper_status: str
    low_food_warning_g: float
    low_food: bool
    days_remaining: float | None

    # Feeding & schedule
    schedule_enabled: bool
    meals_enabled: dict[str, bool]
    meals_skipped_today: dict[str, bool]
    meal_times: dict[str, str]
    meal_statuses: dict[str, str]
    active_meals_count: int
    portions_per_meal: int
    portion_weight_g: float
    grams_per_meal: float
    daily_ration_g: float
    fed_today_g: float
    feedings_today: int
    feeding_log_today: list[dict[str, Any]]
    next_feeding_iso: str | None
    next_feeding_meal: str | None
    next_feeding_time_str: str | None
    next_feeding_tomorrow: bool

    # Nutrition
    pet_weight_kg: float
    target_weight_kg: float
    feeding_goal: str
    food_type: str
    food_type_options: list[str]
    kcal_per_100g: float
    planned_kcal_per_day: float
    recommended_kcal_per_day: float | None
    recommended_grams_per_day: float | None
    recommended_portions_per_meal: int | None
    ration_deviation_percent: float | None
    age_months: int | None

    # Heat cycle
    heat_cycle_enabled: bool
    heat_last_start_date: str | None
    heat_day_in_cycle: int | None
    heat_phase: str
    heat_active: bool
    heat_expected_end_date: str | None
    heat_next_estimated_date: str | None
    heat_days_until_next: int | None
    heat_interval_months: float
    heat_duration_days: int


class PetCareCoordinator(DataUpdateCoordinator[PetCareSnapshot]):
    """Coordinator managing state, storage, feeder sync, and calculations for one pet."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
        )
        self.entry = entry
        self.storage = PetCareStorage(hass, entry.entry_id)
        self._unsubs: list[CALLBACK_TYPE] = []
        self._state: dict[str, Any] = {}

    @property
    def cfg(self) -> dict[str, Any]:
        """Return merged entry data and options."""
        return {**self.entry.data, **self.entry.options}

    @property
    def pet_name(self) -> str:
        """Return configured pet name."""
        return str(self.cfg.get(CONF_PET_NAME, "Pet"))

    @property
    def pet_species(self) -> str:
        """Return configured species."""
        return str(self.cfg.get(CONF_PET_SPECIES, DEFAULT_PET_SPECIES))

    @property
    def heat_cycle_enabled(self) -> bool:
        """Return whether heat cycle tracking is enabled."""
        return bool(self.cfg.get(CONF_ENABLE_HEAT_CYCLE, DEFAULT_ENABLE_HEAT_CYCLE))

    async def async_initialize(self) -> None:
        """Load persisted state, reconcile defaults, and attach listeners."""
        stored = await self.storage.async_load()
        cfg = self.cfg
        today_str = dt_util.now().date().isoformat()

        capacity = float(stored.get("hopper_capacity_g", cfg.get(CONF_HOPPER_CAPACITY_G, DEFAULT_HOPPER_CAPACITY_G)))
        remaining = float(stored.get("hopper_remaining_g", capacity))
        remaining = max(0.0, min(remaining, capacity))

        portions = int(stored.get("portions_per_meal", cfg.get(CONF_PORTIONS_PER_MEAL, DEFAULT_PORTIONS_PER_MEAL)))
        portion_weight = float(cfg.get(CONF_PORTION_WEIGHT_G, DEFAULT_PORTION_WEIGHT_G))
        default_daily = float(cfg.get(CONF_DAILY_RATION_G, DEFAULT_DAILY_RATION_G))

        meals_enabled = dict(
            stored.get(
                "meals_enabled",
                {MEAL_MORNING: True, MEAL_MIDDAY: True, MEAL_EVENING: True},
            )
        )
        meals_skipped = dict(
            stored.get(
                "meals_skipped_today",
                {MEAL_MORNING: False, MEAL_MIDDAY: False, MEAL_EVENING: False},
            )
        )

        last_reset = str(stored.get("last_reset_date", today_str))
        fed_today_g = float(stored.get("fed_today_g", 0.0))
        feedings_today = int(stored.get("feedings_today", 0))
        feeding_log = list(stored.get("feeding_log_today", []))

        raw_statuses = stored.get("meal_statuses", {})
        raw_manual = stored.get("meal_status_manual", {})
        meal_statuses = {
            meal: (
                str(raw_statuses.get(meal))
                if isinstance(raw_statuses, dict) and raw_statuses.get(meal) in MEAL_STATUS_OPTIONS
                else MEAL_STATUS_PENDING
            )
            for meal in MEAL_ORDER
        }
        meal_status_manual = {
            meal: bool(raw_manual.get(meal, False)) if isinstance(raw_manual, dict) else False
            for meal in MEAL_ORDER
        }

        if last_reset != today_str:
            fed_today_g = 0.0
            feedings_today = 0
            feeding_log = []
            meals_skipped = {meal: False for meal in MEAL_ORDER}
            meal_statuses = {meal: MEAL_STATUS_PENDING for meal in MEAL_ORDER}
            meal_status_manual = {meal: False for meal in MEAL_ORDER}
            last_reset = today_str

        food_type_options = parse_food_types(cfg.get(CONF_FOOD_TYPES))
        saved_food_type = str(stored.get("food_type", "")).strip()
        food_type = saved_food_type if saved_food_type in food_type_options else food_type_options[0]

        stored_heat_start = stored.get("last_heat_start_date")
        cfg_heat_start = cfg.get(CONF_HEAT_LAST_START)
        heat_start = stored_heat_start if stored_heat_start else (cfg_heat_start or None)

        self._state = {
            "hopper_capacity_g": capacity,
            "hopper_remaining_g": remaining,
            "low_food_warning_g": float(
                stored.get("low_food_warning_g", cfg.get(CONF_LOW_FOOD_WARNING_G, DEFAULT_LOW_FOOD_WARNING_G))
            ),
            "daily_ration_g": float(stored.get("daily_ration_g", default_daily)),
            "daily_ration_manual": bool(stored.get("daily_ration_manual", False)),
            "portions_per_meal": portions,
            "portion_weight_g": float(stored.get("portion_weight_g", portion_weight)),
            "pet_weight_kg": float(stored.get("pet_weight_kg", cfg.get(CONF_PET_WEIGHT_KG, DEFAULT_PET_WEIGHT_KG))),
            "target_weight_kg": float(
                stored.get("target_weight_kg", cfg.get(CONF_TARGET_WEIGHT_KG, DEFAULT_TARGET_WEIGHT_KG))
            ),
            "feeding_goal": str(stored.get("feeding_goal", cfg.get(CONF_FEEDING_GOAL, DEFAULT_FEEDING_GOAL))),
            "food_type": food_type,
            "schedule_enabled": bool(stored.get("schedule_enabled", True)),
            "meals_enabled": {meal: bool(meals_enabled.get(meal, True)) for meal in MEAL_ORDER},
            "meals_skipped_today": {meal: bool(meals_skipped.get(meal, False)) for meal in MEAL_ORDER},
            "meal_statuses": meal_statuses,
            "meal_status_manual": meal_status_manual,
            "fed_today_g": fed_today_g,
            "feedings_today": feedings_today,
            "feeding_log_today": feeding_log,
            "last_reset_date": last_reset,
            "last_heat_start_date": heat_start,
        }

        self._sync_portion_weight_from_entity()
        await self.storage.async_save(self._state)
        self.async_set_updated_data(self.build_snapshot())
        self._attach_listeners()

    def _attach_listeners(self) -> None:
        """Attach midnight reset, periodic refresh, and optional feeder entity listeners."""
        self._unsubs.append(
            async_track_time_change(
                self.hass,
                self._handle_midnight_reset,
                hour=0,
                minute=0,
                second=10,
            )
        )
        self._unsubs.append(
            async_track_time_interval(
                self.hass,
                self._handle_periodic_refresh,
                timedelta(minutes=5),
            )
        )

        feeder_weight_entity = str(self.cfg.get(CONF_FEEDER_WEIGHT_ENTITY) or "").strip()
        if feeder_weight_entity:
            self._unsubs.append(
                async_track_state_change_event(
                    self.hass,
                    [feeder_weight_entity],
                    self._handle_feeder_weight_change,
                )
            )

        portion_weight_entity = str(self.cfg.get(CONF_FEEDER_PORTION_WEIGHT_ENTITY) or "").strip()
        if portion_weight_entity:
            self._unsubs.append(
                async_track_state_change_event(
                    self.hass,
                    [portion_weight_entity],
                    self._handle_portion_weight_change,
                )
            )

    def async_shutdown_listeners(self) -> None:
        """Detach all registered listeners."""
        while self._unsubs:
            unsub = self._unsubs.pop()
            unsub()

    def _sync_portion_weight_from_entity(self) -> None:
        """Read portion weight from optional external feeder entity if available."""
        entity_id = str(self.cfg.get(CONF_FEEDER_PORTION_WEIGHT_ENTITY) or "").strip()
        if not entity_id:
            return
        state = self.hass.states.get(entity_id)
        if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE, ""):
            return
        try:
            val = float(state.state)
            if val > 0:
                self._state["portion_weight_g"] = val
        except ValueError:
            pass

    @callback
    def _handle_periodic_refresh(self, _now: datetime) -> None:
        """Periodic refresh for meal statuses, next feeding, and date-based values."""
        today_str = dt_util.now().date().isoformat()
        if self._state.get("last_reset_date") != today_str:
            self.hass.async_create_task(self.async_reset_daily_counters())
            return
        self.async_set_updated_data(self.build_snapshot())

    async def _handle_midnight_reset(self, _now: datetime) -> None:
        """Reset daily feeding counters and skip flags at midnight."""
        await self.async_reset_daily_counters()

    async def async_reset_daily_counters(self) -> None:
        """Reset daily feeding log, counters, meal statuses, and one-day skip flags."""
        had_skipped = any(self._state["meals_skipped_today"].values())
        self._state["fed_today_g"] = 0.0
        self._state["feedings_today"] = 0
        self._state["feeding_log_today"] = []
        self._state["meals_skipped_today"] = {meal: False for meal in MEAL_ORDER}
        self._state["meal_statuses"] = {meal: MEAL_STATUS_PENDING for meal in MEAL_ORDER}
        self._state["meal_status_manual"] = {meal: False for meal in MEAL_ORDER}
        self._state["last_reset_date"] = dt_util.now().date().isoformat()
        await self._async_commit(publish_schedule=had_skipped)

    async def _handle_portion_weight_change(self, event: Event[EventStateChangedData]) -> None:
        """Handle updates from an external portion-weight entity."""
        new_state = event.data.get("new_state")
        if new_state is None or new_state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE, ""):
            return
        try:
            val = float(new_state.state)
        except ValueError:
            return
        if val <= 0:
            return
        self._state["portion_weight_g"] = val
        await self._async_commit(publish_schedule=False)

    async def _handle_feeder_weight_change(self, event: Event[EventStateChangedData]) -> None:
        """Track dispensed food automatically from an external smart feeder weight-per-day sensor."""
        old_state = event.data.get("old_state")
        new_state = event.data.get("new_state")
        if old_state is None or new_state is None:
            return
        if old_state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE, "none", "None", ""):
            return
        if new_state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE, "none", "None", ""):
            return
        try:
            before = float(old_state.state)
            after = float(new_state.state)
        except ValueError:
            return

        delta = after - before
        if delta <= 0:
            return

        grams_per_meal = self._effective_grams_per_meal()
        tolerance = float(self.cfg.get(CONF_FEEDING_TOLERANCE_G, DEFAULT_FEEDING_TOLERANCE_G))
        max_valid_delta = max(grams_per_meal + tolerance, 50.0) * 2.0
        if delta > max_valid_delta:
            _LOGGER.debug(
                "Ignoring implausible feeder weight delta %.1f g (max %.1f g) for %s",
                delta,
                max_valid_delta,
                self.pet_name,
            )
            return

        await self.async_log_feeding(grams=round(delta, 1), meal=None, source="smart_feeder")

    def _meal_times(self) -> dict[str, str]:
        """Return configured meal time strings."""
        cfg = self.cfg
        return {
            MEAL_MORNING: str(cfg.get(CONF_MORNING_TIME, DEFAULT_MORNING_TIME)),
            MEAL_MIDDAY: str(cfg.get(CONF_MIDDAY_TIME, DEFAULT_MIDDAY_TIME)),
            MEAL_EVENING: str(cfg.get(CONF_EVENING_TIME, DEFAULT_EVENING_TIME)),
        }

    def _effective_grams_per_meal(self) -> float:
        """Calculate grams per meal from portions or daily ration."""
        active_meals = self._active_meals_count(include_skipped=True)
        if self._state.get("daily_ration_manual"):
            daily = float(self._state["daily_ration_g"])
            divisor = active_meals if active_meals > 0 else 1
            return round(daily / divisor, 1)
        portions = int(self._state["portions_per_meal"])
        weight = float(self._state["portion_weight_g"])
        return round(portions * weight, 1)

    def _active_meals_count(self, *, include_skipped: bool = False) -> int:
        """Count enabled meals (optionally excluding meals skipped today)."""
        if not self._state["schedule_enabled"]:
            return 0
        count = 0
        for meal in MEAL_ORDER:
            if not self._state["meals_enabled"].get(meal, False):
                continue
            if not include_skipped and self._state["meals_skipped_today"].get(meal, False):
                continue
            count += 1
        return count

    def _effective_daily_ration_g(self) -> float:
        """Return effective daily ration in grams."""
        if self._state.get("daily_ration_manual"):
            return round(float(self._state["daily_ration_g"]), 1)
        active = self._active_meals_count(include_skipped=True)
        if active <= 0:
            return round(float(self._state["daily_ration_g"]), 1)
        return round(active * int(self._state["portions_per_meal"]) * float(self._state["portion_weight_g"]), 1)

    def build_snapshot(self, now: datetime | None = None) -> PetCareSnapshot:
        """Compute full immutable snapshot of all pet care metrics."""
        current_dt = now or dt_util.now()
        today = current_dt.date()
        cfg = self.cfg

        capacity = max(0.0, float(self._state["hopper_capacity_g"]))
        remaining = max(0.0, min(float(self._state["hopper_remaining_g"]), capacity if capacity > 0 else float(self._state["hopper_remaining_g"])))
        pct = round((remaining / capacity) * 100.0, 1) if capacity > 0 else 0.0
        warning_g = float(self._state["low_food_warning_g"])
        low_food = remaining <= warning_g

        if pct <= 10.0:
            hopper_status = HOPPER_STATUS_CRITICAL
        elif pct <= 20.0 or low_food:
            hopper_status = HOPPER_STATUS_LOW
        elif pct <= 40.0:
            hopper_status = HOPPER_STATUS_MEDIUM
        else:
            hopper_status = HOPPER_STATUS_GOOD

        daily_ration_g = self._effective_daily_ration_g()
        days_remaining = round(remaining / daily_ration_g, 1) if daily_ration_g > 0 else None

        schedule_enabled = bool(self._state["schedule_enabled"])
        meals_enabled = dict(self._state["meals_enabled"])
        meals_skipped = dict(self._state["meals_skipped_today"])
        meal_times = self._meal_times()
        grams_per_meal = self._effective_grams_per_meal()
        fed_today_g = round(float(self._state["fed_today_g"]), 1)
        feedings_today = int(self._state["feedings_today"])
        tolerance = float(cfg.get(CONF_FEEDING_TOLERANCE_G, DEFAULT_FEEDING_TOLERANCE_G))

        # Determine how many meals are covered by today's recorded feedings or weight
        done_by_grams = 0
        if grams_per_meal > 0:
            for idx in (3, 2, 1):
                if fed_today_g >= (idx * grams_per_meal - tolerance):
                    done_by_grams = idx
                    break

        stored_statuses = self._state.get("meal_statuses", {})
        manual_flags = self._state.get("meal_status_manual", {})
        unattributed_feedings = sum(
            1 for entry in self._state["feeding_log_today"] if entry.get("meal") not in MEAL_ORDER
        )
        explicit_done = sum(1 for m in MEAL_ORDER if stored_statuses.get(m) == MEAL_STATUS_DONE)
        unattributed_done = max(unattributed_feedings, max(0, done_by_grams - explicit_done))

        meal_statuses: dict[str, str] = {}
        for meal in MEAL_ORDER:
            if meals_skipped.get(meal, False):
                meal_statuses[meal] = MEAL_STATUS_SKIPPED
                continue
            if not schedule_enabled or not meals_enabled.get(meal, False):
                meal_statuses[meal] = MEAL_STATUS_DISABLED
                continue
            stored_status = stored_statuses.get(meal, MEAL_STATUS_PENDING)
            if stored_status in (MEAL_STATUS_DONE, MEAL_STATUS_MISSED, MEAL_STATUS_SKIPPED):
                meal_statuses[meal] = stored_status
                continue
            if manual_flags.get(meal, False):
                meal_statuses[meal] = MEAL_STATUS_PENDING
                continue
            if unattributed_done > 0:
                meal_statuses[meal] = MEAL_STATUS_DONE
                unattributed_done -= 1
                continue
            meal_t = parse_time_str(meal_times[meal], DEFAULT_MORNING_TIME)
            meal_dt = datetime.combine(today, meal_t, tzinfo=current_dt.tzinfo)
            if current_dt >= meal_dt + timedelta(minutes=MEAL_MISSED_GRACE_MINUTES):
                meal_statuses[meal] = MEAL_STATUS_MISSED
            else:
                meal_statuses[meal] = MEAL_STATUS_PENDING

        # Compute next feeding
        next_feeding_dt: datetime | None = None
        next_feeding_meal: str | None = None
        next_feeding_time_str: str | None = None
        next_feeding_tomorrow = False

        if schedule_enabled:
            # First look for remaining non-skipped enabled meals today
            for meal in MEAL_ORDER:
                if not meals_enabled.get(meal, False) or meals_skipped.get(meal, False):
                    continue
                meal_t = parse_time_str(meal_times[meal], DEFAULT_MORNING_TIME)
                candidate = datetime.combine(today, meal_t, tzinfo=current_dt.tzinfo)
                if candidate > current_dt and meal_statuses.get(meal) != MEAL_STATUS_DONE:
                    next_feeding_dt = candidate
                    next_feeding_meal = meal
                    next_feeding_time_str = meal_t.strftime("%H:%M")
                    next_feeding_tomorrow = False
                    break

            # Otherwise pick the first enabled meal tomorrow (skip flags reset at midnight)
            if next_feeding_dt is None:
                tomorrow = today + timedelta(days=1)
                for meal in MEAL_ORDER:
                    if not meals_enabled.get(meal, False):
                        continue
                    meal_t = parse_time_str(meal_times[meal], DEFAULT_MORNING_TIME)
                    next_feeding_dt = datetime.combine(tomorrow, meal_t, tzinfo=current_dt.tzinfo)
                    next_feeding_meal = meal
                    next_feeding_time_str = meal_t.strftime("%H:%M")
                    next_feeding_tomorrow = True
                    break

        # Nutrition / RER calculations
        pet_weight = float(self._state["pet_weight_kg"])
        target_weight = float(self._state["target_weight_kg"])
        goal = str(self._state["feeding_goal"])
        kcal_per_100g = max(1.0, float(cfg.get(CONF_KCAL_PER_100G, DEFAULT_KCAL_PER_100G)))
        planned_kcal = round(daily_ration_g * kcal_per_100g / 100.0, 0)

        recommended_kcal: float | None = None
        recommended_grams: float | None = None
        recommended_portions: int | None = None
        deviation_pct: float | None = None

        if pet_weight > 0:
            factor = GOAL_RER_FACTORS.get(goal, 1.4)
            base_weight = target_weight if goal == GOAL_LOSE_WEIGHT and 0 < target_weight < pet_weight else pet_weight
            recommended_kcal = float(round(70.0 * (base_weight**0.75) * factor, -1))
            recommended_grams = float(round((recommended_kcal / kcal_per_100g) * 100.0, 0))
            active_for_portions = self._active_meals_count(include_skipped=True)
            portion_w = float(self._state["portion_weight_g"])
            if active_for_portions > 0 and portion_w > 0:
                recommended_portions = round(recommended_grams / portion_w / active_for_portions)
            if recommended_kcal > 0:
                deviation_pct = round(((planned_kcal / recommended_kcal) - 1.0) * 100.0, 0)

        birth_date = parse_date_str(cfg.get(CONF_BIRTH_DATE))
        age_months = calculate_age_months(birth_date, today)

        # Heat cycle calculations
        heat_enabled = self.heat_cycle_enabled
        heat_interval = float(cfg.get(CONF_HEAT_INTERVAL_MONTHS, DEFAULT_HEAT_INTERVAL_MONTHS))
        heat_duration = int(cfg.get(CONF_HEAT_DURATION_DAYS, DEFAULT_HEAT_DURATION_DAYS))
        heat_start_date = parse_date_str(self._state.get("last_heat_start_date"))

        heat_day: int | None = None
        heat_phase = HEAT_PHASE_UNKNOWN
        heat_active = False
        heat_end_str: str | None = None
        heat_next_str: str | None = None
        heat_days_until_next: int | None = None

        if heat_start_date is not None:
            heat_day = (today - heat_start_date).days + 1
            end_date = heat_start_date + timedelta(days=heat_duration - 1)
            next_date = add_months_fractional(heat_start_date, heat_interval)
            heat_end_str = end_date.isoformat()
            heat_next_str = next_date.isoformat()
            heat_days_until_next = (next_date - today).days

            if 1 <= heat_day <= heat_duration:
                heat_active = True
                if heat_day <= 8:
                    heat_phase = HEAT_PHASE_PROESTRUS
                elif heat_day <= 14:
                    heat_phase = HEAT_PHASE_ESTRUS
                else:
                    heat_phase = HEAT_PHASE_LATE
            else:
                heat_phase = HEAT_PHASE_INACTIVE

        return PetCareSnapshot(
            hopper_capacity_g=round(capacity, 1),
            hopper_remaining_g=round(remaining, 1),
            hopper_percent=pct,
            hopper_status=hopper_status,
            low_food_warning_g=round(warning_g, 1),
            low_food=low_food,
            days_remaining=days_remaining,
            schedule_enabled=schedule_enabled,
            meals_enabled=meals_enabled,
            meals_skipped_today=meals_skipped,
            meal_times=meal_times,
            meal_statuses=meal_statuses,
            active_meals_count=self._active_meals_count(include_skipped=True),
            portions_per_meal=int(self._state["portions_per_meal"]),
            portion_weight_g=round(float(self._state["portion_weight_g"]), 2),
            grams_per_meal=grams_per_meal,
            daily_ration_g=daily_ration_g,
            fed_today_g=fed_today_g,
            feedings_today=feedings_today,
            feeding_log_today=list(self._state["feeding_log_today"]),
            next_feeding_iso=next_feeding_dt.isoformat() if next_feeding_dt else None,
            next_feeding_meal=next_feeding_meal,
            next_feeding_time_str=next_feeding_time_str,
            next_feeding_tomorrow=next_feeding_tomorrow,
            pet_weight_kg=round(pet_weight, 1),
            target_weight_kg=round(target_weight, 1),
            feeding_goal=goal,
            food_type=str(self._state["food_type"]),
            food_type_options=parse_food_types(cfg.get(CONF_FOOD_TYPES)),
            kcal_per_100g=round(kcal_per_100g, 0),
            planned_kcal_per_day=planned_kcal,
            recommended_kcal_per_day=recommended_kcal,
            recommended_grams_per_day=recommended_grams,
            recommended_portions_per_meal=recommended_portions,
            ration_deviation_percent=deviation_pct,
            age_months=age_months,
            heat_cycle_enabled=heat_enabled,
            heat_last_start_date=heat_start_date.isoformat() if heat_start_date else None,
            heat_day_in_cycle=heat_day,
            heat_phase=heat_phase,
            heat_active=heat_active,
            heat_expected_end_date=heat_end_str,
            heat_next_estimated_date=heat_next_str,
            heat_days_until_next=heat_days_until_next,
            heat_interval_months=heat_interval,
            heat_duration_days=heat_duration,
        )

    async def _async_commit(self, *, publish_schedule: bool = False) -> None:
        """Persist state, optionally sync MQTT feeder schedule, and notify entities."""
        await self.storage.async_save(self._state)
        self.async_set_updated_data(self.build_snapshot())
        if publish_schedule:
            await self.async_publish_feeder_schedule()

    async def async_publish_feeder_schedule(self) -> None:
        """Publish active schedule to an optional Zigbee2MQTT smart feeder."""
        topic = str(self.cfg.get(CONF_FEEDER_MQTT_TOPIC) or "").strip()
        if not topic:
            return
        if not self.hass.services.has_service("mqtt", "publish"):
            _LOGGER.debug("MQTT service unavailable; skipping feeder schedule publish for %s", self.pet_name)
            return

        items: list[dict[str, Any]] = []
        if self._state["schedule_enabled"]:
            meal_times = self._meal_times()
            size = int(self._state["portions_per_meal"])
            for meal in MEAL_ORDER:
                if self._state["meals_enabled"].get(meal, False) and not self._state["meals_skipped_today"].get(
                    meal, False
                ):
                    t = parse_time_str(meal_times[meal], DEFAULT_MORNING_TIME)
                    items.append(
                        {
                            "days": "everyday",
                            "hour": t.hour,
                            "minute": t.minute,
                            "size": size,
                        }
                    )

        payload = json.dumps({"schedule": items})
        await self.hass.services.async_call(
            "mqtt",
            "publish",
            {"topic": topic, "payload": payload},
            blocking=False,
        )

    # --- Actions / Mutations ---

    async def async_log_feeding(
        self,
        grams: float | None = None,
        meal: str | None = None,
        source: str = "manual",
    ) -> None:
        """Log a feeding event, deduct from hopper, and update today's totals."""
        amount = round(float(grams), 1) if grams is not None and grams > 0 else self._effective_grams_per_meal()
        if amount <= 0:
            amount = round(float(self._state["daily_ration_g"]) / 3.0, 1)

        self._state["hopper_remaining_g"] = max(0.0, round(float(self._state["hopper_remaining_g"]) - amount, 1))
        self._state["fed_today_g"] = round(float(self._state["fed_today_g"]) + amount, 1)
        self._state["feedings_today"] = int(self._state["feedings_today"]) + 1
        target_meal = meal if meal in MEAL_ORDER else None
        if target_meal is None:
            for m in MEAL_ORDER:
                if (
                    self._state["meals_enabled"].get(m, False)
                    and not self._state["meals_skipped_today"].get(m, False)
                    and self._state["meal_statuses"].get(m) in (MEAL_STATUS_PENDING, MEAL_STATUS_MISSED)
                ):
                    target_meal = m
                    break
        if target_meal in MEAL_ORDER:
            self._state["meal_statuses"][target_meal] = MEAL_STATUS_DONE
            self._state["meal_status_manual"][target_meal] = True

        # Log the meal this feeding was assigned to, so build_snapshot does not count it twice
        self._state["feeding_log_today"].append(
            {
                "time": dt_util.now().strftime("%H:%M"),
                "meal": target_meal or meal or "manual",
                "grams": amount,
                "source": source,
            }
        )
        # Keep log bounded
        if len(self._state["feeding_log_today"]) > 20:
            self._state["feeding_log_today"] = self._state["feeding_log_today"][-20:]

        await self._async_commit(publish_schedule=False)

    async def async_refill_hopper(self, grams: float | None = None) -> None:
        """Refill hopper to full capacity (or add/set specified grams)."""
        capacity = float(self._state["hopper_capacity_g"])
        if grams is not None and grams > 0:
            new_remaining = min(capacity, round(float(self._state["hopper_remaining_g"]) + float(grams), 1))
        else:
            new_remaining = capacity
        self._state["hopper_remaining_g"] = new_remaining
        await self._async_commit(publish_schedule=False)

    async def async_start_heat_cycle(self, start_date: str | None = None) -> None:
        """Record a new heat cycle start date and optionally create calendar events."""
        parsed = parse_date_str(start_date) or dt_util.now().date()
        self._state["last_heat_start_date"] = parsed.isoformat()
        await self._async_commit(publish_schedule=False)
        await self._async_create_heat_calendar_events(parsed)

    async def _async_create_heat_calendar_events(self, start: date) -> None:
        """Create optional calendar events for the heat cycle phases and next estimate."""
        cal_entity = str(self.cfg.get(CONF_HEAT_CALENDAR_ENTITY) or "").strip()
        if not cal_entity or not self.hass.services.has_service("calendar", "create_event"):
            return

        duration = int(self.cfg.get(CONF_HEAT_DURATION_DAYS, DEFAULT_HEAT_DURATION_DAYS))
        interval = float(self.cfg.get(CONF_HEAT_INTERVAL_MONTHS, DEFAULT_HEAT_INTERVAL_MONTHS))
        next_start = add_months_fractional(start, interval)
        pet = self.pet_name

        events = [
            {
                "summary": f"{pet}: Løbetid (ca. {duration} dage)",
                "description": f"Startede {start.isoformat()}. Forventet slut ca. {(start + timedelta(days=duration - 1)).isoformat()}.",
                "start_date": start.isoformat(),
                "end_date": (start + timedelta(days=duration)).isoformat(),
            },
            {
                "summary": f"{pet}: Blødning / proøstrus (dag 1–8)",
                "description": "Proøstrus – estimeret fase.",
                "start_date": start.isoformat(),
                "end_date": (start + timedelta(days=8)).isoformat(),
            },
            {
                "summary": f"{pet}: Mest frugtbar / østrus (dag 9–14)",
                "description": "Østrus – estimeret frugtbar fase.",
                "start_date": (start + timedelta(days=8)).isoformat(),
                "end_date": (start + timedelta(days=14)).isoformat(),
            },
            {
                "summary": f"{pet}: Forventet næste løbetid (skøn)",
                "description": f"Estimeret ca. {interval:g} måneder efter {start.isoformat()}.",
                "start_date": next_start.isoformat(),
                "end_date": (next_start + timedelta(days=duration)).isoformat(),
            },
        ]

        for ev in events:
            await self.hass.services.async_call(
                "calendar",
                "create_event",
                {"entity_id": cal_entity, **ev},
                blocking=False,
            )

    async def async_set_number(self, key: str, value: float) -> None:
        """Update a numeric state property."""
        if key == "hopper_capacity_g":
            self._state["hopper_capacity_g"] = float(value)
            if self._state["hopper_remaining_g"] > float(value):
                self._state["hopper_remaining_g"] = float(value)
            await self._async_commit(publish_schedule=False)
        elif key == "daily_ration_g":
            self._state["daily_ration_g"] = float(value)
            self._state["daily_ration_manual"] = True
            await self._async_commit(publish_schedule=False)
        elif key == "portions_per_meal":
            self._state["portions_per_meal"] = int(round(value))
            self._state["daily_ration_manual"] = False
            await self._async_commit(publish_schedule=True)
        elif key == "low_food_warning_g":
            self._state["low_food_warning_g"] = float(value)
            await self._async_commit(publish_schedule=False)
        elif key == "pet_weight_kg":
            self._state["pet_weight_kg"] = round(float(value), 1)
            await self._async_commit(publish_schedule=False)
        elif key == "target_weight_kg":
            self._state["target_weight_kg"] = round(float(value), 1)
            await self._async_commit(publish_schedule=False)

    async def async_set_schedule_enabled(self, enabled: bool) -> None:
        """Enable or disable the feeding schedule."""
        self._state["schedule_enabled"] = bool(enabled)
        await self._async_commit(publish_schedule=True)

    async def async_set_meal_enabled(self, meal: str, enabled: bool) -> None:
        """Enable or disable a specific meal slot."""
        self._state["meals_enabled"][meal] = bool(enabled)
        await self._async_commit(publish_schedule=True)

    async def async_set_meal_skipped(self, meal: str, skipped: bool) -> None:
        """Skip or restore a specific meal for today."""
        self._state["meals_skipped_today"][meal] = bool(skipped)
        await self._async_commit(publish_schedule=True)

    async def async_set_meal_status(self, meal: str, status: str) -> None:
        """Explicitly set a meal's status for today."""
        if meal in MEAL_ORDER and status in MEAL_STATUS_OPTIONS:
            self._state["meal_statuses"][meal] = status
            self._state["meal_status_manual"][meal] = True
            await self._async_commit(publish_schedule=False)

    async def async_set_feeding_goal(self, goal: str) -> None:
        """Set the nutrition goal."""
        if goal in GOAL_RER_FACTORS:
            self._state["feeding_goal"] = goal
            await self._async_commit(publish_schedule=False)

    async def async_set_food_type(self, food_type: str) -> None:
        """Set the active food type."""
        if food_type in parse_food_types(self.cfg.get(CONF_FOOD_TYPES)):
            self._state["food_type"] = food_type
            await self._async_commit(publish_schedule=False)
