"""WebSocket API for the Vehicle Manager panel."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import CONF_ODOMETER_ENTITY, CONF_VEHICLE_NAME, DOMAIN


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/get_data"})
@callback
def websocket_get_data(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return all configured vehicles and their stored records."""
    vehicles = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        stored = hass.data.get(DOMAIN, {}).get(entry.entry_id, {})
        source_entity = entry.options.get(
            CONF_ODOMETER_ENTITY, entry.data.get(CONF_ODOMETER_ENTITY)
        )
        source_state = hass.states.get(source_entity) if source_entity else None
        odometer = None
        if source_state and source_state.state not in ("unknown", "unavailable"):
            try:
                odometer = float(source_state.state)
                unit = source_state.attributes.get("unit_of_measurement")
                if unit in ("mi", "miles"):
                    odometer *= 1.609344
                elif unit in ("m", "metres", "meters"):
                    odometer /= 1000
            except (TypeError, ValueError):
                odometer = None

        vehicles.append({
            "vehicle_id": entry.entry_id,
            "name": entry.data.get(CONF_VEHICLE_NAME, entry.title),
            "odometer": odometer,
            "odometer_entity": source_entity,
            "fuel_entries": stored.get("fuel_entries", []),
            "maintenance_entries": stored.get("maintenance_entries", []),
            "maintenance_schedules": stored.get("maintenance_schedules", []),
            "trips": stored.get("trips", []),
            "idle_sessions": stored.get("idle_sessions", []),
            "active_trip": stored.get("active_trip"),
            "trip_settings": {
                "fuel_rate_entity": entry.options.get("fuel_rate_entity", entry.data.get("fuel_rate_entity", "")),
                "engine_entity": entry.options.get("engine_entity", entry.data.get("engine_entity", "")),
                "engine_entity_type": entry.options.get("engine_entity_type", entry.data.get("engine_entity_type", "binary_sensor")),
                "trip_end_delay": entry.options.get("trip_end_delay", entry.data.get("trip_end_delay", 300)),
                "max_fuel_sample_gap": entry.options.get("max_fuel_sample_gap", entry.data.get("max_fuel_sample_gap", 120)),
                "min_trip_distance": entry.options.get("min_trip_distance", entry.data.get("min_trip_distance", 1.0)),
            },
        })

    connection.send_result(msg["id"], {"vehicles": vehicles})


@callback
def async_setup(hass: HomeAssistant) -> None:
    """Register Vehicle Manager WebSocket commands."""
    websocket_api.async_register_command(hass, websocket_get_data)
