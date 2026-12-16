"""Persistent storage helpers for Vehicle Manager."""

from homeassistant.helpers.storage import Store

from .const import DOMAIN

STORAGE_VERSION = 1


def get_store(hass, entry_id: str) -> Store:
    """Return the storage object for a vehicle."""
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}_{entry_id}")


def default_data() -> dict:
    """Return an empty vehicle record."""
    return {
        "fuel_entries": [],
        "maintenance_entries": [],
        "maintenance_schedules": [],
        "trips": [],
        "active_trip": None,
    }
