"""Shared pytest fixtures for Kæledyr & Foder."""

from __future__ import annotations

from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.kaeledyr_foder.const import (
    CONF_DAILY_RATION_G,
    CONF_ENABLE_HEAT_CYCLE,
    CONF_EVENING_TIME,
    CONF_FEEDING_GOAL,
    CONF_FEEDING_TOLERANCE_G,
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
    SPECIES_DOG,
)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations for all tests."""
    yield


def make_entry_data(**overrides: Any) -> dict[str, Any]:
    """Return a clean generic config entry payload."""
    base: dict[str, Any] = {
        CONF_PET_NAME: "Max",
        CONF_PET_SPECIES: SPECIES_DOG,
        CONF_HOPPER_CAPACITY_G: 1200.0,
        CONF_LOW_FOOD_WARNING_G: 250.0,
        CONF_DAILY_RATION_G: 270.0,
        CONF_PORTIONS_PER_MEAL: 15,
        CONF_PORTION_WEIGHT_G: 6.0,
        CONF_FEEDING_TOLERANCE_G: 30.0,
        CONF_KCAL_PER_100G: 380.0,
        CONF_PET_WEIGHT_KG: 25.0,
        CONF_TARGET_WEIGHT_KG: 24.0,
        CONF_FEEDING_GOAL: GOAL_MAINTAIN,
        CONF_MORNING_TIME: "07:35",
        CONF_MIDDAY_TIME: "13:00",
        CONF_EVENING_TIME: "18:30",
        CONF_ENABLE_HEAT_CYCLE: False,
    }
    base.update(overrides)
    return base


def make_mock_entry(entry_id: str = "pet_entry_1", **overrides: Any) -> MockConfigEntry:
    """Create a MockConfigEntry for Kæledyr & Foder."""
    data = make_entry_data(**overrides)
    return MockConfigEntry(
        domain=DOMAIN,
        title=str(data[CONF_PET_NAME]),
        data=data,
        entry_id=entry_id,
    )
