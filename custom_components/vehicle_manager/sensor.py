"""Sensors for Vehicle Manager."""

from datetime import date, timedelta
import logging
from uuid import uuid4

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .storage import get_store

from .const import (
    CONF_FUEL_LEVEL_ENTITY,
    CONF_FUEL_RISE_THRESHOLD,
    CONF_FUEL_STABILISATION_MINUTES,
    CONF_ODOMETER_ENTITY,
    CONF_TANK_CAPACITY,
    CONF_VEHICLE_NAME,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_TANK_CAPACITY,
    DEFAULT_FUEL_RISE_THRESHOLD,
    DEFAULT_FUEL_STABILISATION_MINUTES,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up vehicle sensors."""
    source_entity = entry.options.get(
        CONF_ODOMETER_ENTITY, entry.data[CONF_ODOMETER_ENTITY]
    )
    fuel_entity = entry.options.get(
        CONF_FUEL_LEVEL_ENTITY,
        entry.data.get(CONF_FUEL_LEVEL_ENTITY, ""),
    )
    tank_capacity = float(
        entry.options.get(
            CONF_TANK_CAPACITY,
            entry.data.get(CONF_TANK_CAPACITY, DEFAULT_TANK_CAPACITY),
        )
    )

    async def async_update_data():
        """Read configured vehicle sensors and calculate statistics."""
        state = hass.states.get(source_entity)
        odometer = None
        if state is not None and state.state not in ("unknown", "unavailable"):
            try:
                odometer = float(state.state)
                unit = state.attributes.get("unit_of_measurement")
                if unit in ("mi", "miles"):
                    odometer *= 1.609344
                elif unit in ("m", "metres", "meters"):
                    odometer /= 1000
            except (TypeError, ValueError):
                _LOGGER.warning("Odometer entity %s has a non-numeric state", source_entity)

        fuel_level = None
        fuel_remaining = None
        fuel_to_fill = None
        if fuel_entity:
            fuel_state = hass.states.get(fuel_entity)
            if fuel_state is not None and fuel_state.state not in ("unknown", "unavailable"):
                try:
                    fuel_level = float(fuel_state.state)
                    if 0 <= fuel_level <= 100:
                        fuel_remaining = round(tank_capacity * fuel_level / 100, 1)
                        fuel_to_fill = round(tank_capacity - fuel_remaining, 1)
                    else:
                        fuel_level = None
                except (TypeError, ValueError):
                    _LOGGER.warning("Fuel-level entity %s has a non-numeric state", fuel_entity)

        records = hass.data[DOMAIN].get(entry.entry_id, {})
        fuel_entries = records.get("fuel_entries", [])

        # Detect a refuel only after the rise remains above the configured
        # threshold for the full stabilisation period.
        if fuel_level is not None:
            detection_key = f"{entry.entry_id}_fuel_detection"
            detection = hass.data[DOMAIN].setdefault(
                detection_key,
                {"baseline": fuel_level, "pending_since": None},
            )
            threshold = float(entry.options.get(
                CONF_FUEL_RISE_THRESHOLD,
                entry.data.get(CONF_FUEL_RISE_THRESHOLD, DEFAULT_FUEL_RISE_THRESHOLD),
            ))
            stabilisation = int(entry.options.get(
                CONF_FUEL_STABILISATION_MINUTES,
                entry.data.get(CONF_FUEL_STABILISATION_MINUTES, DEFAULT_FUEL_STABILISATION_MINUTES),
            ))
            baseline = float(detection.get("baseline", fuel_level))
            pending_since = detection.get("pending_since")
            now = dt_util.now()

            if pending_since is None:
                if fuel_level - baseline >= threshold:
                    detection.update({
                        "pending_since": now,
                        "before": baseline,
                        "peak": fuel_level,
                    })
                elif fuel_level < baseline:
                    detection["baseline"] = fuel_level
            elif fuel_level < float(detection["before"]) + threshold:
                detection.update({
                    "baseline": min(fuel_level, float(detection["before"])),
                    "pending_since": None,
                })
                detection.pop("before", None)
                detection.pop("peak", None)
            else:
                detection["peak"] = max(float(detection.get("peak", fuel_level)), fuel_level)
                if (now - pending_since).total_seconds() >= stabilisation * 60 and odometer is not None:
                    before = float(detection["before"])
                    after = float(detection["peak"])
                    litres_added = round(tank_capacity * (after - before) / 100, 1)
                    if litres_added > 0:
                        fuel_entries.append({
                            "id": str(uuid4()),
                            "date": now.date().isoformat(),
                            "detected_at": now.isoformat(),
                            "odometer": odometer,
                            "litres": litres_added,
                            "station": "",
                            "full_tank": after >= 95,
                            "source": "automatic",
                            "fuel_level_before": round(before, 1),
                            "fuel_level_after": round(after, 1),
                        })
                        fuel_entries.sort(key=lambda row: (row.get("date", ""), row.get("odometer", 0)))
                        await get_store(hass, entry.entry_id).async_save(records)
                        _LOGGER.info(
                            "Automatically detected %.1f L fuel fill for %s at %.1f km",
                            litres_added, entry.title, odometer,
                        )
                    detection.update({"baseline": after, "pending_since": None})
                    detection.pop("before", None)
                    detection.pop("peak", None)
        economy = _calculate_fuel_economy(fuel_entries)
        maintenance = _calculate_maintenance(
            records.get("maintenance_schedules", []),
            records.get("maintenance_entries", []),
            odometer,
        )
        return {
            "odometer": odometer,
            "fuel_level_percent": fuel_level,
            "fuel_remaining_litres": fuel_remaining,
            "fuel_to_fill_litres": fuel_to_fill,
            "tank_capacity_litres": tank_capacity,
            "fuel_economy": economy,
            "fuel_entries": len(fuel_entries),
            "maintenance": maintenance,
        }

    coordinator = DataUpdateCoordinator(
        hass,
        logger=_LOGGER,
        name=f"{DOMAIN}_{entry.entry_id}",
        update_method=async_update_data,
        update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
    )
    hass.data[DOMAIN][f"{entry.entry_id}_coordinator"] = coordinator
    await coordinator.async_config_entry_first_refresh()

    async_add_entities([
        VehicleOdometerSensor(coordinator, entry),
        FuelEconomySensor(coordinator, entry),
        NextMaintenanceSensor(coordinator, entry),
        MaintenanceDueDistanceSensor(coordinator, entry),
    ])


def _calculate_fuel_economy(entries: list[dict]) -> float | None:
    """Calculate aggregate full-to-full fuel economy."""
    ordered = sorted(entries, key=lambda row: (row.get("date", ""), row.get("odometer", 0)))
    full_indexes = [index for index, row in enumerate(ordered) if row.get("full_tank", True)]
    total_litres = 0.0
    total_distance = 0.0
    for previous, current in zip(full_indexes, full_indexes[1:]):
        start = float(ordered[previous]["odometer"])
        end = float(ordered[current]["odometer"])
        distance = end - start
        litres = sum(float(row.get("litres", 0)) for row in ordered[previous + 1 : current + 1])
        if distance > 0:
            total_distance += distance
            total_litres += litres
    if total_distance <= 0:
        return None
    return round(total_litres / total_distance * 100, 2)


def _calculate_maintenance(schedules: list[dict], entries: list[dict], odometer: float | None) -> list[dict]:
    """Calculate due values for configured maintenance schedules."""
    result = []
    today = date.today()
    for schedule in schedules:
        item = schedule["item"]
        completed = [
            row for row in entries
            if (
                row.get("schedule_id") == schedule.get("id")
                if row.get("schedule_id")
                else row.get("item", "").casefold() == item.casefold()
            )
        ]
        last = max(completed, key=lambda row: (row.get("date", ""), row.get("odometer", 0)), default=None)
        interval_km = schedule.get("interval_km")
        interval_days = schedule.get("interval_days")
        due_km = None
        remaining_km = None
        due_date = None
        remaining_days = None
        if last and interval_km and odometer is not None:
            due_km = float(last["odometer"]) + int(interval_km)
            remaining_km = round(due_km - odometer, 1)
        if last and interval_days:
            try:
                due_date = (date.fromisoformat(last["date"]) + timedelta(days=int(interval_days))).isoformat()
                remaining_days = (date.fromisoformat(due_date) - today).days
            except (KeyError, ValueError):
                due_date = None
        result.append({
            "item": item,
            "last_service_date": last.get("date") if last else None,
            "last_service_odometer": last.get("odometer") if last else None,
            "due_odometer": due_km,
            "remaining_km": remaining_km,
            "due_date": due_date,
            "remaining_days": remaining_days,
            "never_serviced": last is None,
        })
    result.sort(key=lambda row: (
        0 if row["never_serviced"] else 1,
        min(
            value for value in (row["remaining_km"], row["remaining_days"])
            if value is not None
        ) if any(value is not None for value in (row["remaining_km"], row["remaining_days"])) else float("inf"),
    ))
    return result


class VehicleBaseSensor(CoordinatorEntity, SensorEntity):
    """Base class for vehicle sensors."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, entry: ConfigEntry, key: str, name: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_name = name
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.data[CONF_VEHICLE_NAME],
            "manufacturer": "Vehicle Manager",
            "model": "Tracked vehicle",
        }


class VehicleOdometerSensor(VehicleBaseSensor):
    """Expose the configured odometer reading."""

    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = UnitOfLength.KILOMETERS
    _attr_icon = "mdi:counter"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "odometer", "Odometer")

    @property
    def native_value(self):
        return self.coordinator.data["odometer"]


class FuelEconomySensor(VehicleBaseSensor):
    """Expose full-to-full fuel economy."""

    _attr_native_unit_of_measurement = "L/100km"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:gas-station"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "fuel_economy", "Average fuel economy")

    @property
    def native_value(self):
        return self.coordinator.data["fuel_economy"]

    @property
    def extra_state_attributes(self):
        return {"fuel_entries": self.coordinator.data["fuel_entries"]}


class NextMaintenanceSensor(VehicleBaseSensor):
    """Expose the next maintenance item due."""

    _attr_icon = "mdi:wrench-clock"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "next_maintenance", "Next maintenance")

    @property
    def native_value(self):
        items = self.coordinator.data["maintenance"]
        return items[0]["item"] if items else "No schedules"

    @property
    def extra_state_attributes(self):
        items = self.coordinator.data["maintenance"]
        return {"schedules": items}


class MaintenanceDueDistanceSensor(VehicleBaseSensor):
    """Expose distance remaining until the next kilometre-based service."""

    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_native_unit_of_measurement = UnitOfLength.KILOMETERS
    _attr_icon = "mdi:map-marker-distance"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "maintenance_due_distance", "Distance to next service")

    @property
    def native_value(self):
        for item in self.coordinator.data["maintenance"]:
            if item["remaining_km"] is not None:
                return item["remaining_km"]
        return None
