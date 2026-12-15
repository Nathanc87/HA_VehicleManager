"""Services for recording vehicle data."""

from __future__ import annotations

from datetime import date
import logging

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
    """Register Vehicle Manager data-entry services."""
    if hass.services.has_service(DOMAIN, "add_fuel"):
        return

    async def get_vehicle(call: ServiceCall):
        entry_id = call.data[ATTR_VEHICLE_ID]
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN:
            raise HomeAssistantError(f"Unknown Vehicle Manager vehicle: {entry_id}")
        data = hass.data[DOMAIN].setdefault(entry_id, default_data())
        return entry, data

    async def save(entry_id: str, data: dict) -> None:
        await get_store(hass, entry_id).async_save(data)
        coordinator = hass.data[DOMAIN].get(f"{entry_id}_coordinator")
        if coordinator:
            await coordinator.async_request_refresh()

    async def add_fuel(call: ServiceCall) -> None:
        entry, data = await get_vehicle(call)
        item = {
            "date": call.data.get("date", dt_util.now().date().isoformat()),
            "odometer": float(call.data["odometer"]),
            "litres": float(call.data["litres"]),
            "cost": float(call.data["cost"]),
            "station": call.data.get("station", ""),
            "full_tank": bool(call.data.get("full_tank", True)),
        }
        data["fuel_entries"].append(item)
        data["fuel_entries"].sort(key=lambda row: (row["date"], row["odometer"]))
        await save(entry.entry_id, data)
        _LOGGER.info("Recorded fuel entry for %s", entry.title)

    async def add_maintenance(call: ServiceCall) -> None:
        entry, data = await get_vehicle(call)
        item = {
            "date": call.data.get("date", dt_util.now().date().isoformat()),
            "odometer": float(call.data["odometer"]),
            "item": call.data["item"],
            "cost": float(call.data.get("cost", 0)),
            "notes": call.data.get("notes", ""),
        }
        data["maintenance_entries"].append(item)
        data["maintenance_entries"].sort(key=lambda row: (row["date"], row["odometer"]))
        await save(entry.entry_id, data)
        _LOGGER.info("Recorded maintenance for %s: %s", entry.title, item["item"])

    async def set_schedule(call: ServiceCall) -> None:
        entry, data = await get_vehicle(call)
        name = call.data["item"]
        schedule = next((row for row in data["maintenance_schedules"] if row["item"].casefold() == name.casefold()), None)
        if schedule is None:
            schedule = {"item": name}
            data["maintenance_schedules"].append(schedule)
        schedule["interval_km"] = call.data.get("interval_km")
        schedule["interval_days"] = call.data.get("interval_days")
        await save(entry.entry_id, data)
        _LOGGER.info("Updated maintenance schedule for %s: %s", entry.title, name)

    common = {vol.Required(ATTR_VEHICLE_ID): str}
    hass.services.async_register(
        DOMAIN, "add_fuel", add_fuel,
        schema=vol.Schema({
            **common,
            vol.Required("odometer"): vol.Coerce(float),
            vol.Required("litres"): vol.All(vol.Coerce(float), vol.Range(min=0.01)),
            vol.Required("cost"): vol.All(vol.Coerce(float), vol.Range(min=0)),
            vol.Optional("date"): DATE_SCHEMA,
            vol.Optional("station", default=""): str,
            vol.Optional("full_tank", default=True): bool,
        }),
    )
    hass.services.async_register(
        DOMAIN, "add_maintenance", add_maintenance,
        schema=vol.Schema({
            **common,
            vol.Required("item"): vol.All(str, vol.Length(min=1)),
            vol.Required("odometer"): vol.All(vol.Coerce(float), vol.Range(min=0)),
            vol.Optional("date"): DATE_SCHEMA,
            vol.Optional("cost", default=0): vol.All(vol.Coerce(float), vol.Range(min=0)),
            vol.Optional("notes", default=""): str,
        }),
    )
    hass.services.async_register(
        DOMAIN, "set_maintenance_schedule", set_schedule,
        schema=vol.Schema({
            **common,
            vol.Required("item"): vol.All(str, vol.Length(min=1)),
            vol.Optional("interval_km"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=1))),
            vol.Optional("interval_days"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=1))),
        }),
    )


async def async_unload_services(hass: HomeAssistant, unloading_entry_id: str) -> None:
    """Remove services when the final vehicle is removed."""
    remaining = [
        entry for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.entry_id != unloading_entry_id
    ]
    if not remaining:
        for service in ("add_fuel", "add_maintenance", "set_maintenance_schedule"):
            hass.services.async_remove(DOMAIN, service)
