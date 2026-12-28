"""Sensors, the number, the buttons and the services."""
from datetime import timedelta

import pytest

from custom_components.egg_track.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .test_api import setup_flock


def state(hass: HomeAssistant, entity_id: str) -> str:
    found = hass.states.get(entity_id)
    assert found is not None, f"{entity_id} is missing; have {sorted(hass.states.async_entity_ids())}"
    return found.state


async def test_sensors_follow_the_log(hass):
    entry = await setup_flock(hass, "Chickens", 8)
    assert state(hass, "sensor.chickens_eggs_today") == "0"
    assert state(hass, "sensor.chickens_daily_average") == "unknown"
    assert state(hass, "sensor.chickens_last_logged") == "unknown"

    today = dt_util.now().date()
    store = hass.data[DOMAIN][entry.entry_id]["store"]
    await store.async_set(today - timedelta(days=1), eggs=6)
    await hass.services.async_call(DOMAIN, "add_eggs", {"count": 4}, blocking=True)
    await hass.async_block_till_done()

    assert state(hass, "sensor.chickens_eggs_today") == "4"
    assert state(hass, "sensor.chickens_eggs_yesterday") == "6"
    assert state(hass, "sensor.chickens_eggs_last_7_days") == "10"
    assert state(hass, "sensor.chickens_eggs_total") == "10"
    assert state(hass, "sensor.chickens_daily_average") == "5.0"
    assert float(state(hass, "sensor.chickens_lay_rate")) == 62.5
    assert state(hass, "sensor.chickens_last_logged") == today.isoformat()
    assert hass.states.get("sensor.chickens_eggs_total").attributes["state_class"] == "total"
    assert hass.states.get("sensor.chickens_eggs_today").attributes["unit_of_measurement"] == "eggs"


async def test_number_and_buttons(hass):
    entry = await setup_flock(hass)
    await hass.services.async_call("button", "press", {"entity_id": "button.chickens_add_egg"}, blocking=True)
    await hass.services.async_call("button", "press", {"entity_id": "button.chickens_add_egg"}, blocking=True)
    await hass.async_block_till_done()
    assert state(hass, "number.chickens_eggs_today") == "2"
    assert state(hass, "sensor.chickens_eggs_today") == "2"

    await hass.services.async_call("number", "set_value", {"entity_id": "number.chickens_eggs_today", "value": 7}, blocking=True)
    await hass.async_block_till_done()
    assert state(hass, "sensor.chickens_eggs_today") == "7"

    for _ in range(9):   # more presses than eggs: stops at zero
        await hass.services.async_call("button", "press", {"entity_id": "button.chickens_remove_egg"}, blocking=True)
    await hass.async_block_till_done()
    assert state(hass, "number.chickens_eggs_today") == "0"
    assert hass.data[DOMAIN][entry.entry_id]["store"].days[dt_util.now().date().isoformat()]["eggs"] == 0


async def test_services(hass):
    entry = await setup_flock(hass)
    today = dt_util.now().date()
    yesterday = today - timedelta(days=1)
    store = hass.data[DOMAIN][entry.entry_id]["store"]

    await hass.services.async_call(DOMAIN, "set_eggs", {"eggs": 5, "date": yesterday.isoformat(), "note": "Late lay"}, blocking=True)
    await hass.services.async_call(DOMAIN, "add_eggs", {"date": yesterday.isoformat(), "count": -2}, blocking=True)
    await hass.services.async_call(DOMAIN, "add_eggs", {"entry_id": entry.entry_id}, blocking=True)
    assert store.record(yesterday) == {"date": yesterday.isoformat(), "eggs": 3, "note": "Late lay", "logged": True}
    assert store.record(today)["eggs"] == 1

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "add_eggs", {"date": (today + timedelta(days=5)).isoformat()}, blocking=True)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "add_eggs", {"entry_id": "not-a-flock"}, blocking=True)


async def test_services_need_a_flock_named_when_there_are_two(hass):
    hens = await setup_flock(hass, "Hens")
    await setup_flock(hass, "Ducks")
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "add_eggs", {}, blocking=True)
    await hass.services.async_call(DOMAIN, "add_eggs", {"entry_id": hens.entry_id, "count": 2}, blocking=True)
    await hass.async_block_till_done()
    assert state(hass, "sensor.hens_eggs_today") == "2"
    assert state(hass, "sensor.ducks_eggs_today") == "0"


async def test_hen_count_change_updates_the_lay_rate(hass):
    entry = await setup_flock(hass, "Chickens", 4)
    await hass.services.async_call(DOMAIN, "set_eggs", {"eggs": 2}, blocking=True)
    await hass.async_block_till_done()
    assert float(state(hass, "sensor.chickens_lay_rate")) == 50.0
    hass.config_entries.async_update_entry(entry, options={"hens": 8})
    await hass.async_block_till_done()
    assert float(state(hass, "sensor.chickens_lay_rate")) == 25.0
    hass.config_entries.async_update_entry(entry, options={"hens": 0})
    await hass.async_block_till_done()
    assert state(hass, "sensor.chickens_lay_rate") == "unknown"


async def test_unload_and_reload_keeps_the_log(hass):
    entry = await setup_flock(hass)
    await hass.services.async_call(DOMAIN, "set_eggs", {"eggs": 3}, blocking=True)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert state(hass, "sensor.chickens_eggs_today") == "3"


async def test_remove_button_on_an_unlogged_day_does_nothing(hass):
    entry = await setup_flock(hass)
    await hass.services.async_call("button", "press", {"entity_id": "button.chickens_remove_egg"}, blocking=True)
    await hass.async_block_till_done()
    assert hass.data[DOMAIN][entry.entry_id]["store"].days == {}
    assert state(hass, "sensor.chickens_last_logged") == "unknown"


async def test_today_follows_home_assistants_time_zone_and_starts_again_at_midnight(hass, freezer):
    from datetime import datetime, timezone

    from pytest_homeassistant.common import async_fire_time_changed

    await hass.config.async_set_time_zone("Australia/Brisbane")          # UTC+10, no daylight saving
    freezer.move_to(datetime(2026, 10, 13, 13, 59, 50, tzinfo=timezone.utc))   # 23:59:50 on the 13th there
    entry = await setup_flock(hass)
    await hass.services.async_call(DOMAIN, "set_eggs", {"eggs": 3}, blocking=True)
    await hass.async_block_till_done()
    assert list(hass.data[DOMAIN][entry.entry_id]["store"].days) == ["2026-10-13"]   # the local day, not UTC's
    assert state(hass, "sensor.chickens_eggs_today") == "3"

    freezer.move_to(datetime(2026, 10, 13, 14, 0, 10, tzinfo=timezone.utc))    # 00:00:10 on the 14th
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert state(hass, "sensor.chickens_eggs_today") == "0"
    assert state(hass, "sensor.chickens_eggs_yesterday") == "3"
    assert state(hass, "number.chickens_eggs_today") == "0"


async def test_renaming_a_flock_renames_its_device(hass):
    from homeassistant.helpers import device_registry as dr

    entry = await setup_flock(hass, "Chickens")
    hass.config_entries.async_update_entry(entry, title="Bantams")
    await hass.async_block_till_done()
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert [d.name for d in devices] == ["Bantams"]


async def test_pause_and_resume(hass):
    entry = await setup_flock(hass, "Chickens", 4)
    other = await setup_flock(hass, "Ducks", 2)
    today = dt_util.now().date()
    store = hass.data[DOMAIN][entry.entry_id]["store"]
    for back in range(8, 15):
        await store.async_set(today - timedelta(days=back), eggs=4)

    # away for a week: nothing logged, the days paused
    await hass.services.async_call(DOMAIN, "pause", {"date": (today - timedelta(days=7)).isoformat()}, blocking=True)
    await hass.async_block_till_done()
    assert store.pausing and hass.data[DOMAIN][other.entry_id]["store"].pausing   # every flock by default
    assert state(hass, "sensor.chickens_daily_average") == "4.0"
    await hass.services.async_call(DOMAIN, "pause", {}, blocking=True)            # already paused: no second pause
    assert len(store.paused) == 1

    await hass.services.async_call(DOMAIN, "resume", {"entry_id": entry.entry_id}, blocking=True)
    await hass.async_block_till_done()
    assert store.paused == [{"start": (today - timedelta(days=7)).isoformat(), "end": today.isoformat()}]
    assert not store.pausing and hass.data[DOMAIN][other.entry_id]["store"].pausing
    assert state(hass, "sensor.chickens_daily_average") == "4.0"                  # the week away still left out

    await hass.services.async_call(DOMAIN, "resume", {}, blocking=True)           # resuming twice changes nothing
    assert len(store.paused) == 1

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "pause", {"entry_id": "not-a-flock"}, blocking=True)


async def test_a_pause_is_kept_over_a_restart(hass):
    entry = await setup_flock(hass, "Chickens", 4)
    await hass.services.async_call(DOMAIN, "pause", {}, blocking=True)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.data[DOMAIN][entry.entry_id]["store"].pausing


async def test_paused_switch_shows_and_ends_a_pause(hass, hass_ws_client):
    entry = await setup_flock(hass, "Chickens", 4)
    other = await setup_flock(hass, "Ducks", 2)
    today = dt_util.now().date()
    store = hass.data[DOMAIN][entry.entry_id]["store"]
    client = await hass_ws_client(hass)

    async def paused_since():
        await client.send_json_auto_id({"type": f"{DOMAIN}/overview", "entry_id": entry.entry_id})
        return (await client.receive_json())["result"]["paused_since"]

    assert state(hass, "switch.chickens_paused") == "off"
    assert hass.states.get("switch.chickens_paused").attributes["since"] is None
    assert await paused_since() is None

    # the pause action shows on the switch, with the day it started
    week_ago = (today - timedelta(days=7)).isoformat()
    await hass.services.async_call(DOMAIN, "pause", {"entry_id": entry.entry_id, "date": week_ago}, blocking=True)
    await hass.async_block_till_done()
    assert state(hass, "switch.chickens_paused") == "on"
    assert hass.states.get("switch.chickens_paused").attributes["since"] == week_ago
    assert await paused_since() == week_ago
    assert state(hass, "switch.ducks_paused") == "off"

    # off resumes: today is the last paused day, as with the resume action
    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.chickens_paused"}, blocking=True)
    await hass.async_block_till_done()
    assert state(hass, "switch.chickens_paused") == "off"
    assert store.paused == [{"start": week_ago, "end": today.isoformat()}]
    assert await paused_since() is None

    # on pauses this flock only, from today; on again changes nothing
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.chickens_paused"}, blocking=True)
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.chickens_paused"}, blocking=True)
    await hass.async_block_till_done()
    assert state(hass, "switch.chickens_paused") == "on"
    assert store.paused[1:] == [{"start": today.isoformat(), "end": None}]
    assert not hass.data[DOMAIN][other.entry_id]["store"].pausing
    assert hass.states.get("switch.chickens_paused").attributes["since"] == today.isoformat()


async def test_midnight_refresh_books_the_next_night_too(hass, freezer):
    from pytest_homeassistant.common import async_fire_time_changed

    await hass.config.async_set_time_zone("Australia/Brisbane")
    freezer.move_to("2026-10-14 23:50:00+10:00")
    await setup_flock(hass)
    for day in ("2026-10-15", "2026-10-16"):
        await hass.services.async_call(DOMAIN, "set_eggs", {"eggs": 3}, blocking=True)
        await hass.async_block_till_done()
        assert state(hass, "sensor.chickens_eggs_today") == "3"
        freezer.move_to(f"{day} 00:00:06+10:00")
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        assert state(hass, "sensor.chickens_eggs_today") == "0", day
        freezer.move_to(f"{day} 12:00:00+10:00")


async def test_midnight_refresh_where_the_clocks_change_at_midnight(hass, freezer):
    """Cairo's clocks go from 00:00 to 01:00 on 24 April 2026, so that day has no midnight."""
    from pytest_homeassistant.common import async_fire_time_changed

    await hass.config.async_set_time_zone("Africa/Cairo")
    freezer.move_to("2026-04-23 23:50:00+02:00")
    await setup_flock(hass)
    await hass.services.async_call(DOMAIN, "set_eggs", {"eggs": 3}, blocking=True)
    await hass.async_block_till_done()
    assert state(hass, "sensor.chickens_eggs_today") == "3"
    freezer.move_to("2026-04-24 01:00:06+03:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert state(hass, "sensor.chickens_eggs_today") == "0"
    assert state(hass, "sensor.chickens_eggs_yesterday") == "3"
