"""Constants for the Kæledyr & Foder integration."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "kaeledyr_foder"
STORAGE_VERSION = 1

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.NUMBER,
    Platform.SWITCH,
    Platform.SELECT,
    Platform.BUTTON,
]

# Config & options keys
CONF_PET_NAME = "pet_name"
CONF_PET_SPECIES = "pet_species"
CONF_BIRTH_DATE = "birth_date"
CONF_HOPPER_CAPACITY_G = "hopper_capacity_g"
CONF_LOW_FOOD_WARNING_G = "low_food_warning_g"
CONF_DAILY_RATION_G = "daily_ration_g"
CONF_PORTIONS_PER_MEAL = "portions_per_meal"
CONF_PORTION_WEIGHT_G = "portion_weight_g"
CONF_FEEDING_TOLERANCE_G = "feeding_tolerance_g"
CONF_KCAL_PER_100G = "kcal_per_100g"
CONF_PET_WEIGHT_KG = "pet_weight_kg"
CONF_TARGET_WEIGHT_KG = "target_weight_kg"
CONF_FEEDING_GOAL = "feeding_goal"
CONF_FOOD_TYPES = "food_types"

CONF_MORNING_TIME = "morning_time"
CONF_MIDDAY_TIME = "midday_time"
CONF_EVENING_TIME = "evening_time"

CONF_FEEDER_WEIGHT_ENTITY = "feeder_weight_entity"
CONF_FEEDER_PORTION_WEIGHT_ENTITY = "feeder_portion_weight_entity"
CONF_FEEDER_MQTT_TOPIC = "feeder_mqtt_topic"

CONF_ENABLE_HEAT_CYCLE = "enable_heat_cycle"
CONF_HEAT_LAST_START = "heat_last_start"
CONF_HEAT_INTERVAL_MONTHS = "heat_interval_months"
CONF_HEAT_DURATION_DAYS = "heat_duration_days"
CONF_HEAT_CALENDAR_ENTITY = "heat_calendar_entity"

# Species options
SPECIES_DOG = "dog"
SPECIES_CAT = "cat"
SPECIES_OTHER = "other"
SPECIES_OPTIONS = [SPECIES_DOG, SPECIES_CAT, SPECIES_OTHER]

# Feeding goals and RER multipliers
GOAL_LOSE_WEIGHT = "lose_weight"
GOAL_MAINTAIN = "maintain"
GOAL_ACTIVE = "active"
FEEDING_GOALS = [GOAL_LOSE_WEIGHT, GOAL_MAINTAIN, GOAL_ACTIVE]
GOAL_RER_FACTORS: dict[str, float] = {
    GOAL_LOSE_WEIGHT: 1.2,
    GOAL_MAINTAIN: 1.4,
    GOAL_ACTIVE: 1.6,
}

# Meals
MEAL_MORNING = "morning"
MEAL_MIDDAY = "midday"
MEAL_EVENING = "evening"
MEAL_ORDER = [MEAL_MORNING, MEAL_MIDDAY, MEAL_EVENING]

MEAL_STATUS_PENDING = "pending"
MEAL_STATUS_DONE = "done"
MEAL_STATUS_MISSED = "missed"
MEAL_STATUS_SKIPPED = "skipped"
MEAL_STATUS_DISABLED = "disabled"
MEAL_STATUS_OPTIONS = [
    MEAL_STATUS_PENDING,
    MEAL_STATUS_DONE,
    MEAL_STATUS_MISSED,
    MEAL_STATUS_SKIPPED,
]

# Hopper status levels
HOPPER_STATUS_GOOD = "good"
HOPPER_STATUS_MEDIUM = "medium"
HOPPER_STATUS_LOW = "low"
HOPPER_STATUS_CRITICAL = "critical"
HOPPER_STATUS_OPTIONS = [
    HOPPER_STATUS_GOOD,
    HOPPER_STATUS_MEDIUM,
    HOPPER_STATUS_LOW,
    HOPPER_STATUS_CRITICAL,
]

# Heat cycle phases
HEAT_PHASE_UNKNOWN = "unknown"
HEAT_PHASE_INACTIVE = "inactive"
HEAT_PHASE_PROESTRUS = "proestrus"
HEAT_PHASE_ESTRUS = "estrus"
HEAT_PHASE_LATE = "late"
HEAT_PHASE_OPTIONS = [
    HEAT_PHASE_UNKNOWN,
    HEAT_PHASE_INACTIVE,
    HEAT_PHASE_PROESTRUS,
    HEAT_PHASE_ESTRUS,
    HEAT_PHASE_LATE,
]

# Defaults
DEFAULT_PET_SPECIES = SPECIES_DOG
DEFAULT_HOPPER_CAPACITY_G = 1200.0
DEFAULT_LOW_FOOD_WARNING_G = 250.0
DEFAULT_PORTIONS_PER_MEAL = 15
DEFAULT_PORTION_WEIGHT_G = 6.0
DEFAULT_DAILY_RATION_G = 270.0
DEFAULT_FEEDING_TOLERANCE_G = 30.0
DEFAULT_KCAL_PER_100G = 380.0
DEFAULT_PET_WEIGHT_KG = 20.0
DEFAULT_TARGET_WEIGHT_KG = 20.0
DEFAULT_FEEDING_GOAL = GOAL_MAINTAIN
DEFAULT_FOOD_TYPES = ["Standard", "Puppy", "Adult", "Light", "Senior"]
DEFAULT_FOOD_TYPES_STR = ", ".join(DEFAULT_FOOD_TYPES)
DEFAULT_MORNING_TIME = "07:35"
DEFAULT_MIDDAY_TIME = "13:00"
DEFAULT_EVENING_TIME = "18:30"
DEFAULT_ENABLE_HEAT_CYCLE = False
DEFAULT_HEAT_INTERVAL_MONTHS = 6.0
DEFAULT_HEAT_DURATION_DAYS = 21

# Grace period after meal time before marking as missed
MEAL_MISSED_GRACE_MINUTES = 15

# Services
SERVICE_LOG_FEEDING = "log_feeding"
SERVICE_REFILL_HOPPER = "refill_hopper"
SERVICE_START_HEAT_CYCLE = "start_heat_cycle"
SERVICE_SET_MEAL_STATUS = "set_meal_status"

ATTR_ENTRY_ID = "entry_id"
ATTR_GRAMS = "grams"
ATTR_MEAL = "meal"
ATTR_START_DATE = "start_date"
ATTR_STATUS = "status"
