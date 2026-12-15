"""Sensor platform for Vehicle Manager."""

import logging
from datetime import timedelta

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .const import CONF_ODOMETER_ENTITY, CONF_VEHICLE_NAME, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up vehicle sensors."""
    source_entity = entry.data[CONF_ODOMETER_ENTITY]

    async def async_update_data():
        """Read the source odometer entity."""
        state = hass.states.get(source_entity)
        if state is None or state.state in ("unknown", "unavailable"):
            return None
        try:
            return float(state.state)
        except (TypeError, ValueError):
            _LOGGER.warning("Odometer entity %s has a non-numeric state", source_entity)
            return None

    coordinator = DataUpdateCoordinator(
        hass,
        logger=_LOGGER,
        name=f"{DOMAIN}_{entry.entry_id}",
        update_method=async_update_data,
        update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
    )
    await coordinator.async_config_entry_first_refresh()

    async_add_entities([VehicleOdometerSensor(coordinator, entry)])


class VehicleOdometerSensor(CoordinatorEntity, SensorEntity):
    """Expose the configured vehicle odometer as a Vehicle Manager sensor."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = "km"
    _attr_icon = "mdi:counter"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        """Initialize the odometer sensor."""
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_odometer"
        self._attr_name = "Odometer"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.data[CONF_VEHICLE_NAME],
            "manufacturer": "Vehicle Manager",
            "model": "Tracked vehicle",
        }

    @property
    def native_value(self):
        """Return the current odometer reading."""
        return self.coordinator.data
