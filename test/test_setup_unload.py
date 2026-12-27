"""Test config entry setup, calendar aggregation, unload and reload."""

import asyncio

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.garbage_collection import const

PRODUCTION_ENTRIES = (
    {
        "title": "szemét",
        "options": {
            "frequency": "weekly",
            "collection_days": ["fri"],
            "expire_after": "12:00:00",
        },
        "entity_id": "sensor.szemet",
    },
    {
        "title": "Szelektív",
        "options": {
            "frequency": "odd-weeks",
            "collection_days": ["fri"],
        },
        "entity_id": "sensor.szelektiv",
    },
    {
        "title": "Zöld",
        "options": {
            "frequency": "even-weeks",
            "collection_days": ["fri"],
            "expire_after": "12:00:00",
        },
        "entity_id": "sensor.zold",
    },
)


def _add_entry(hass: HomeAssistant, spec: dict) -> MockConfigEntry:
    """Create a config entry from a production-like spec."""
    entry = MockConfigEntry(
        domain=const.DOMAIN,
        title=spec["title"],
        options=spec["options"],
        version=6,
    )
    entry.add_to_hass(hass)
    return entry


@pytest.mark.asyncio
async def test_three_production_entries_setup_unload_reload(
    hass: HomeAssistant,
) -> None:
    """Set up the three weekly entries, keep one calendar, and support reload."""
    entries = [_add_entry(hass, spec) for spec in PRODUCTION_ENTRIES]

    async def _setup_all() -> None:
        # Setting up the first entry loads the integration and every added entry.
        assert await hass.config_entries.async_setup(entries[0].entry_id)
        await hass.async_block_till_done()

    await asyncio.wait_for(_setup_all(), timeout=15)

    for entry, spec in zip(entries, PRODUCTION_ENTRIES, strict=True):
        assert entry.state == config_entries.ConfigEntryState.LOADED
        sensor = hass.states.get(spec["entity_id"])
        assert sensor is not None
        assert sensor.state != "unavailable"

    calendars = [
        state.entity_id
        for state in hass.states.async_all()
        if state.entity_id.startswith("calendar.")
    ]
    assert calendars == ["calendar.garbage_collection"]
    calendar_data = hass.data[const.DOMAIN][const.CALENDAR_PLATFORM]
    assert sorted(calendar_data.entities) == [
        "sensor.szelektiv",
        "sensor.szemet",
        "sensor.zold",
    ]

    first = entries[0]
    assert await hass.config_entries.async_unload(first.entry_id)
    assert first.state == config_entries.ConfigEntryState.NOT_LOADED
    unloaded_sensor = hass.states.get("sensor.szemet")
    assert unloaded_sensor is None or unloaded_sensor.state == "unavailable"
    assert hass.states.get("sensor.szelektiv") is not None
    assert hass.states.get("calendar.garbage_collection") is not None
    calendar_data = hass.data[const.DOMAIN][const.CALENDAR_PLATFORM]
    assert "sensor.szemet" not in calendar_data.entities
    assert "sensor.szelektiv" in calendar_data.entities
    assert "sensor.zold" in calendar_data.entities

    assert await hass.config_entries.async_setup(first.entry_id)
    await hass.async_block_till_done()
    assert first.state == config_entries.ConfigEntryState.LOADED
    sensor = hass.states.get("sensor.szemet")
    assert sensor is not None
    assert sensor.state != "unavailable"
    calendars = [
        state.entity_id
        for state in hass.states.async_all()
        if state.entity_id.startswith("calendar.")
    ]
    assert calendars == ["calendar.garbage_collection"]

    assert await hass.config_entries.async_reload(first.entry_id)
    await hass.async_block_till_done()
    assert first.state == config_entries.ConfigEntryState.LOADED
    sensor = hass.states.get("sensor.szemet")
    assert sensor is not None
    assert sensor.state != "unavailable"
    calendars = [
        state.entity_id
        for state in hass.states.async_all()
        if state.entity_id.startswith("calendar.")
    ]
    assert calendars == ["calendar.garbage_collection"]
    calendar_data = hass.data[const.DOMAIN][const.CALENDAR_PLATFORM]
    assert sorted(calendar_data.entities) == [
        "sensor.szelektiv",
        "sensor.szemet",
        "sensor.zold",
    ]

    hass.config_entries.async_update_entry(
        first,
        options={**first.options, "expire_after": "13:00:00"},
    )
    await hass.async_block_till_done()
    assert first.state == config_entries.ConfigEntryState.LOADED
    sensor = hass.states.get("sensor.szemet")
    assert sensor is not None
    assert sensor.state != "unavailable"
    calendars = [
        state.entity_id
        for state in hass.states.async_all()
        if state.entity_id.startswith("calendar.")
    ]
    assert calendars == ["calendar.garbage_collection"]
