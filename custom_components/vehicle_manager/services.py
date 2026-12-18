"""Services for recording and editing vehicle data."""

from __future__ import annotations

import logging
from uuid import uuid4

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .storage import default_data, get_store

_LOGGER = logging.getLogger(__name__)
ATTR_VEHICLE_ID = "vehicle_id"
DATE_SCHEMA = vol.All(str, vol.Length(min=10, max=10))


async def async_setup_services(hass: HomeAssistant) -> None:
    """Register Vehicle Manager data services."""
    if hass.services.has_service(DOMAIN, "add_fuel"):
        return

    async def get_vehicle(call: ServiceCall):
        entry_id = call.data[ATTR_VEHICLE_ID]
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN:
            raise HomeAssistantError(f"Unknown Vehicle Manager vehicle: {entry_id}")
        data = hass.data[DOMAIN].setdefault(entry_id, default_data())
        data.setdefault("fuel_entries", [])
        data.setdefault("maintenance_entries", [])
        data.setdefault("maintenance_schedules", [])
        data.setdefault("trips", [])
        data.setdefault("active_trip", None)
        return entry, data

    async def save(entry_id: str, data: dict) -> None:
        await get_store(hass, entry_id).async_save(data)
        coordinator = hass.data[DOMAIN].get(f"{entry_id}_coordinator")
        if coordinator:
            await coordinator.async_request_refresh()

    def find_record(rows: list, record_id: str, label: str) -> dict:
        row = next((item for item in rows if item.get("id") == record_id), None)
        if row is None:
            raise HomeAssistantError(f"{label} not found.")
        return row

    async def add_fuel(call: ServiceCall) -> None:
        entry, data = await get_vehicle(call)
        litres = float(call.data["litres"])
        item = {
            "id": str(uuid4()),
            "date": call.data.get("date", dt_util.now().date().isoformat()),
            "odometer": float(call.data["odometer"]),
            "litres": litres,
            "station": call.data.get("station", ""),
            "full_tank": bool(call.data.get("full_tank", True)),
        }
        data["fuel_entries"].append(item)
        data["fuel_entries"].sort(key=lambda row: (row["date"], row["odometer"]))
        await save(entry.entry_id, data)

    async def update_fuel(call: ServiceCall) -> None:
        entry, data = await get_vehicle(call)
        row = find_record(data["fuel_entries"], call.data["record_id"], "Fuel entry")
        litres = float(call.data["litres"])
        row.update({
            "date": call.data["date"],
            "odometer": float(call.data["odometer"]),
            "litres": litres,
            "station": call.data.get("station", ""),
            "full_tank": bool(call.data.get("full_tank", True)),
        })
        data["fuel_entries"].sort(key=lambda item: (item["date"], item["odometer"]))
        await save(entry.entry_id, data)

    async def delete_fuel(call: ServiceCall) -> None:
        entry, data = await get_vehicle(call)
        record_id = call.data["record_id"]
        before = len(data["fuel_entries"])
        data["fuel_entries"] = [row for row in data["fuel_entries"] if row.get("id") != record_id]
        if len(data["fuel_entries"]) == before:
            raise HomeAssistantError("Fuel entry not found.")
        await save(entry.entry_id, data)

    async def add_maintenance(call: ServiceCall) -> None:
        entry, data = await get_vehicle(call)
        schedule_id = call.data.get("schedule_id")
        if schedule_id:
            find_record(data["maintenance_schedules"], schedule_id, "Maintenance schedule")
        item = {
            "id": str(uuid4()),
            "schedule_id": schedule_id,
            "date": call.data.get("date", dt_util.now().date().isoformat()),
            "odometer": float(call.data["odometer"]),
            "item": call.data["item"].strip(),
            "cost": float(call.data.get("cost", 0)),
            "notes": call.data.get("notes", ""),
            "rotation_pattern": find_record(data["maintenance_schedules"], schedule_id, "Maintenance schedule").get("rotation_pattern", "") if schedule_id else "",
        }
        data["maintenance_entries"].append(item)
        data["maintenance_entries"].sort(key=lambda row: (row["date"], row["odometer"]))
        await save(entry.entry_id, data)
        _LOGGER.info("Recorded maintenance for %s: %s", entry.title, item["item"])

    async def set_schedule(call: ServiceCall) -> None:
        entry, data = await get_vehicle(call)
        name = call.data["item"].strip()
        schedule_id = call.data.get("schedule_id")
        if schedule_id:
            schedule = find_record(data["maintenance_schedules"], schedule_id, "Maintenance schedule")
        else:
            schedule = next((row for row in data["maintenance_schedules"] if row["item"].casefold() == name.casefold()), None)
        if schedule is None:
            schedule = {"id": str(uuid4())}
            data["maintenance_schedules"].append(schedule)
        schedule["id"] = schedule.get("id") or str(uuid4())
        schedule["item"] = name
        schedule["interval_km"] = call.data.get("interval_km")
        schedule["interval_days"] = call.data.get("interval_days")
        schedule["rotation_pattern"] = call.data.get("rotation_pattern", "")
        await save(entry.entry_id, data)
        _LOGGER.info("Saved maintenance schedule for %s: %s", entry.title, name)

    async def update_maintenance(call: ServiceCall) -> None:
        entry, data = await get_vehicle(call)
        row = find_record(data["maintenance_entries"], call.data["record_id"], "Maintenance record")
        schedule_id = call.data.get("schedule_id")
        if schedule_id:
            find_record(data["maintenance_schedules"], schedule_id, "Maintenance schedule")
        row.update({
            "item": call.data["item"].strip(),
            "date": call.data["date"],
            "odometer": float(call.data["odometer"]),
            "cost": float(call.data.get("cost", 0)),
            "notes": call.data.get("notes", ""),
            "schedule_id": schedule_id,
            "rotation_pattern": call.data.get("rotation_pattern", row.get("rotation_pattern", "")),
        })
        data["maintenance_entries"].sort(key=lambda item: (item["date"], item["odometer"]))
        await save(entry.entry_id, data)

    async def update_schedule(call: ServiceCall) -> None:
        entry, data = await get_vehicle(call)
        row = find_record(data["maintenance_schedules"], call.data["schedule_id"], "Maintenance schedule")
        row.update({
            "item": call.data["item"].strip(),
            "interval_km": call.data.get("interval_km"),
            "interval_days": call.data.get("interval_days"),
            "rotation_pattern": call.data.get("rotation_pattern", ""),
        })
        await save(entry.entry_id, data)

    async def delete_maintenance(call: ServiceCall) -> None:
        entry, data = await get_vehicle(call)
        record_id = call.data["record_id"]
        before = len(data["maintenance_entries"])
        data["maintenance_entries"] = [
            row for row in data["maintenance_entries"]
            if row.get("id") != record_id
        ]
        if len(data["maintenance_entries"]) == before:
            raise HomeAssistantError("Maintenance record not found.")
        await save(entry.entry_id, data)

    async def delete_maintenance_schedule(call: ServiceCall) -> None:
        entry, data = await get_vehicle(call)
        schedule_id = call.data["schedule_id"]
        before = len(data["maintenance_schedules"])
        data["maintenance_schedules"] = [
            row for row in data["maintenance_schedules"]
            if row.get("id") != schedule_id
        ]
        if len(data["maintenance_schedules"]) == before:
            raise HomeAssistantError("Maintenance schedule not found.")
        # Keep completed service history. Its old schedule_id remains as an
        # orphaned reference so it is not silently linked to a future schedule
        # with the same name.
        await save(entry.entry_id, data)



    async def update_trip(call: ServiceCall) -> None:
        entry, data = await get_vehicle(call)
        kind = call.data.get("record_type", "trip")
        rows = data.setdefault("idle_sessions" if kind == "idle" else "trips", [])
        original = find_record(rows, call.data["trip_id"], "Trip")
        trip = original.copy()
        for key in ("towing", "notes", "start_odometer", "end_odometer", "fuel_used_litres", "started_at", "ended_at"):
            if key in call.data:
                trip[key] = call.data[key]
        start = dt_util.parse_datetime(trip["started_at"])
        finish = dt_util.parse_datetime(trip["ended_at"])
        if start is None or finish is None or finish < start:
            raise HomeAssistantError("Invalid trip dates.")
        if trip.get("start_odometer") is not None and trip.get("end_odometer") is not None:
            distance = float(trip["end_odometer"]) - float(trip["start_odometer"])
            if distance < 0:
                raise HomeAssistantError("End odometer cannot be less than start odometer.")
            trip["distance_km"] = round(distance, 3)
        seconds = (finish - start).total_seconds()
        trip["duration_minutes"] = round(seconds / 60, 1)
        distance = float(trip.get("distance_km") or 0)
        litres = float(trip.get("fuel_used_litres") or 0)
        trip["economy_l_per_100km"] = round(litres / distance * 100, 2) if distance > 0 else None
        trip["average_speed_kmh"] = round(distance * 3600 / seconds, 1) if distance > 0 and seconds > 0 else None
        original.update(trip)
        await save(entry.entry_id, data)

    async def delete_trip(call: ServiceCall) -> None:
        entry, data = await get_vehicle(call)
        key = "idle_sessions" if call.data.get("record_type") == "idle" else "trips"
        rows = data.setdefault(key, [])
        find_record(rows, call.data["trip_id"], "Trip")
        data[key] = [row for row in rows if row.get("id") != call.data["trip_id"]]
        await save(entry.entry_id, data)

    common = {vol.Required(ATTR_VEHICLE_ID): str}
    hass.services.async_register(DOMAIN, "add_fuel", add_fuel, schema=vol.Schema({
        **common, vol.Required("odometer"): vol.Coerce(float),
        vol.Required("litres"): vol.All(vol.Coerce(float), vol.Range(min=0.01)),
        vol.Optional("date"): DATE_SCHEMA, vol.Optional("station", default=""): str,
        vol.Optional("full_tank", default=True): bool,
    }))
    hass.services.async_register(DOMAIN, "update_fuel", update_fuel, schema=vol.Schema({
        **common, vol.Required("record_id"): str,
        vol.Required("date"): DATE_SCHEMA,
        vol.Required("odometer"): vol.All(vol.Coerce(float), vol.Range(min=0)),
        vol.Required("litres"): vol.All(vol.Coerce(float), vol.Range(min=0.01)),
        vol.Optional("station", default=""): str,
        vol.Optional("full_tank", default=True): bool,
    }))
    hass.services.async_register(DOMAIN, "delete_fuel", delete_fuel, schema=vol.Schema({
        **common, vol.Required("record_id"): str,
    }))
    hass.services.async_register(DOMAIN, "add_maintenance", add_maintenance, schema=vol.Schema({
        **common, vol.Required("item"): vol.All(str, vol.Length(min=1)),
        vol.Required("odometer"): vol.All(vol.Coerce(float), vol.Range(min=0)),
        vol.Optional("date"): DATE_SCHEMA, vol.Optional("cost", default=0): vol.All(vol.Coerce(float), vol.Range(min=0)),
        vol.Optional("notes", default=""): str, vol.Optional("schedule_id"): vol.Any(None, str),
    }))
    hass.services.async_register(DOMAIN, "set_maintenance_schedule", set_schedule, schema=vol.Schema({
        **common, vol.Required("item"): vol.All(str, vol.Length(min=1)),
        vol.Optional("interval_km"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=1))),
        vol.Optional("interval_days"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=1))),
        vol.Optional("schedule_id"): vol.Any(None, str),
        vol.Optional("rotation_pattern", default=""): str,
    }))
    hass.services.async_register(DOMAIN, "update_maintenance", update_maintenance, schema=vol.Schema({
        **common, vol.Required("record_id"): str, vol.Required("item"): vol.All(str, vol.Length(min=1)),
        vol.Required("date"): DATE_SCHEMA, vol.Required("odometer"): vol.All(vol.Coerce(float), vol.Range(min=0)),
        vol.Optional("cost", default=0): vol.All(vol.Coerce(float), vol.Range(min=0)),
        vol.Optional("notes", default=""): str, vol.Optional("schedule_id"): vol.Any(None, str),
        vol.Optional("rotation_pattern"): str,
    }))
    hass.services.async_register(DOMAIN, "update_maintenance_schedule", update_schedule, schema=vol.Schema({
        **common, vol.Required("schedule_id"): str, vol.Required("item"): vol.All(str, vol.Length(min=1)),
        vol.Optional("interval_km"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=1))),
        vol.Optional("interval_days"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=1))),
        vol.Optional("rotation_pattern", default=""): str,
    }))
    hass.services.async_register(DOMAIN, "delete_maintenance", delete_maintenance, schema=vol.Schema({
        **common, vol.Required("record_id"): str,
    }))
    hass.services.async_register(DOMAIN, "delete_maintenance_schedule", delete_maintenance_schedule, schema=vol.Schema({
        **common, vol.Required("schedule_id"): str,
    }))

    hass.services.async_register(DOMAIN, "update_trip", update_trip, schema=vol.Schema({
        **common, vol.Required("trip_id"): str,
        vol.Optional("record_type", default="trip"): vol.In(["trip", "idle"]),
        vol.Optional("towing"): bool, vol.Optional("notes"): str,
        vol.Optional("started_at"): str, vol.Optional("ended_at"): str,
        vol.Optional("start_odometer"): vol.All(vol.Coerce(float), vol.Range(min=0)),
        vol.Optional("end_odometer"): vol.All(vol.Coerce(float), vol.Range(min=0)),
        vol.Optional("fuel_used_litres"): vol.All(vol.Coerce(float), vol.Range(min=0)),
    }))
    hass.services.async_register(DOMAIN, "delete_trip", delete_trip, schema=vol.Schema({
        **common, vol.Required("trip_id"): str,
        vol.Optional("record_type", default="trip"): vol.In(["trip", "idle"]),
    }))
