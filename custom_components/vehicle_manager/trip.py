"""Automatic trip capture for Vehicle Manager."""

from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event, async_call_later
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ENGINE_ENTITY, CONF_ENGINE_ENTITY_TYPE, CONF_ENGINE_RPM_THRESHOLD,
    CONF_FUEL_RATE_ENTITY, CONF_MAX_FUEL_SAMPLE_GAP, CONF_TRIP_END_DELAY,
    CONF_MIN_TRIP_DISTANCE, DEFAULT_MIN_TRIP_DISTANCE,
    DOMAIN,
)
from .storage import get_store


def _number(hass: HomeAssistant, entity_id: str | None) -> float | None:
    if not entity_id:
        return None
    state = hass.states.get(entity_id)
    if state is None or state.state in ("unknown", "unavailable", "none"):
        return None
    try:
        return float(state.state)
    except (TypeError, ValueError):
        return None


def _is_running(hass: HomeAssistant, entry) -> bool | None:
    entity = entry.options.get(CONF_ENGINE_ENTITY, entry.data.get(CONF_ENGINE_ENTITY, ""))
    kind = entry.options.get(CONF_ENGINE_ENTITY_TYPE, entry.data.get(CONF_ENGINE_ENTITY_TYPE, "binary_sensor"))
    if not entity:
        return None
    state = hass.states.get(entity)
    if state is None or state.state in ("unknown", "unavailable"):
        return None
    if kind == "rpm":
        rpm = _number(hass, entity)
        threshold = float(entry.options.get(CONF_ENGINE_RPM_THRESHOLD, entry.data.get(CONF_ENGINE_RPM_THRESHOLD, 400)))
        return rpm is not None and rpm >= threshold
    return state.state.lower() in ("on", "true", "running")


async def async_setup_trip_tracking(hass: HomeAssistant, entry) -> None:
    """Listen for engine, odometer and fuel-rate changes for this vehicle."""
    data = hass.data[DOMAIN][entry.entry_id]
    data.setdefault("trips", [])
    data.setdefault("idle_sessions", [])
    data.setdefault("active_trip", None)
    entity_ids = {
        entry.options.get(CONF_ENGINE_ENTITY, entry.data.get(CONF_ENGINE_ENTITY, "")),
        entry.options.get(CONF_FUEL_RATE_ENTITY, entry.data.get(CONF_FUEL_RATE_ENTITY, "")),
        entry.options.get("odometer_entity", entry.data.get("odometer_entity", "")),
    } - {""}
    if not entity_ids:
        return

    runtime_key = f"{entry.entry_id}_trip_runtime"
    runtime = {"cancel_end": None, "last_fuel_at": None, "last_fuel_rate": None}
    hass.data[DOMAIN][runtime_key] = runtime

    async def persist():
        await get_store(hass, entry.entry_id).async_save(data)

    async def finish_trip():
        trip = data.get("active_trip")
        if not trip:
            return
        now = runtime.get("engine_off_at") or dt_util.now()
        trip["ended_at"] = now.isoformat()
        end_odo = _number(hass, entry.options.get("odometer_entity", entry.data.get("odometer_entity")))
        if end_odo is not None:
            trip["end_odometer"] = end_odo
            trip["distance_km"] = max(0.0, end_odo - float(trip.get("start_odometer", end_odo)))
        elapsed = (now - dt_util.parse_datetime(trip["started_at"])).total_seconds()
        trip["duration_minutes"] = round(elapsed / 60, 1)
        distance = trip.get("distance_km")
        litres = float(trip.get("fuel_used_litres", 0))
        trip["economy_l_per_100km"] = round(litres / distance * 100, 2) if distance and distance > 0 else None
        trip["average_speed_kmh"] = round(distance / (elapsed / 3600), 1) if distance and elapsed > 0 else None
        minimum_distance = float(entry.options.get(CONF_MIN_TRIP_DISTANCE, entry.data.get(CONF_MIN_TRIP_DISTANCE, DEFAULT_MIN_TRIP_DISTANCE)))
        if distance is not None and distance >= minimum_distance:
            data["trips"].append(trip)
        else:
            data["idle_sessions"].append({
                "id": trip["id"], "started_at": trip["started_at"],
                "ended_at": trip["ended_at"], "duration_minutes": trip["duration_minutes"],
                "fuel_used_litres": trip["fuel_used_litres"], "distance_km": distance or 0,
            })
        data["active_trip"] = None
        runtime["last_fuel_at"] = None
        runtime["last_fuel_rate"] = None
        await persist()

    async def start_trip():
        if data.get("active_trip"):
            return
        odometer = _number(hass, entry.options.get("odometer_entity", entry.data.get("odometer_entity")))
        if odometer is None:
            return
        data["active_trip"] = {
            "id": str(uuid4()), "started_at": dt_util.now().isoformat(),
            "start_odometer": odometer, "fuel_used_litres": 0.0,
            "towing": False, "notes": "",
        }
        runtime["last_fuel_at"] = None
        runtime["last_fuel_rate"] = _number(hass, entry.options.get(CONF_FUEL_RATE_ENTITY, entry.data.get(CONF_FUEL_RATE_ENTITY)))
        await persist()

    async def handle_fuel_sample():
        trip = data.get("active_trip")
        if not trip:
            return
        rate_entity = entry.options.get(CONF_FUEL_RATE_ENTITY, entry.data.get(CONF_FUEL_RATE_ENTITY, ""))
        rate = _number(hass, rate_entity)
        now = dt_util.now()
        previous_at = runtime.get("last_fuel_at")
        previous_rate = runtime.get("last_fuel_rate")
        max_gap = int(entry.options.get(CONF_MAX_FUEL_SAMPLE_GAP, entry.data.get(CONF_MAX_FUEL_SAMPLE_GAP, 120)))
        if rate is not None and previous_at is not None and previous_rate is not None:
            seconds = (now - previous_at).total_seconds()
            if 0 < seconds <= max_gap:
                # Trapezoidal integration of L/hour using actual sample timestamps.
                trip["fuel_used_litres"] = round(float(trip.get("fuel_used_litres", 0)) + ((previous_rate + rate) / 2) * seconds / 3600, 4)
        runtime["last_fuel_at"] = now if rate is not None else None
        runtime["last_fuel_rate"] = rate
        await persist()

    @callback
    def state_changed(event):
        entity_id = event.data.get("entity_id")
        engine_entity = entry.options.get(CONF_ENGINE_ENTITY, entry.data.get(CONF_ENGINE_ENTITY, ""))
        fuel_entity = entry.options.get(CONF_FUEL_RATE_ENTITY, entry.data.get(CONF_FUEL_RATE_ENTITY, ""))
        if entity_id == fuel_entity:
            hass.async_create_task(handle_fuel_sample())
        if entity_id == engine_entity:
            running = _is_running(hass, entry)
            if running is True:
                cancel = runtime.get("cancel_end")
                if cancel:
                    cancel()
                    runtime["cancel_end"] = None
                runtime["engine_off_at"] = None
                hass.async_create_task(start_trip())
            elif running is False and data.get("active_trip"):
                cancel = runtime.get("cancel_end")
                if cancel:
                    cancel()
                runtime["engine_off_at"] = dt_util.now()
                delay = int(entry.options.get(CONF_TRIP_END_DELAY, entry.data.get(CONF_TRIP_END_DELAY, 300)))
                runtime["cancel_end"] = async_call_later(hass, delay, lambda _now: hass.async_create_task(finish_trip()))

    unsub = async_track_state_change_event(hass, list(entity_ids), state_changed)
    entry.async_on_unload(unsub)

    # Recover a trip left active across a Home Assistant restart.
    if data.get("active_trip"):
        runtime["last_fuel_at"] = None
        runtime["last_fuel_rate"] = _number(hass, entry.options.get(CONF_FUEL_RATE_ENTITY, entry.data.get(CONF_FUEL_RATE_ENTITY)))
        if _is_running(hass, entry) is False:
            runtime["engine_off_at"] = dt_util.now()
            delay = int(entry.options.get(CONF_TRIP_END_DELAY, entry.data.get(CONF_TRIP_END_DELAY, 300)))
            runtime["cancel_end"] = async_call_later(hass, delay, lambda _now: hass.async_create_task(finish_trip()))
    elif _is_running(hass, entry) is True:
        await start_trip()
