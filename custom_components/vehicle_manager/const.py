"""Constants for Vehicle Manager."""

DOMAIN = "vehicle_manager"
PLATFORMS = ["sensor"]

CONF_VEHICLE_NAME = "vehicle_name"
CONF_ODOMETER_ENTITY = "odometer_entity"
CONF_FUEL_LEVEL_ENTITY = "fuel_level_entity"
CONF_TANK_CAPACITY = "tank_capacity"
CONF_FUEL_RISE_THRESHOLD = "fuel_rise_threshold"
CONF_FUEL_STABILISATION_MINUTES = "fuel_stabilisation_minutes"
CONF_MAINTENANCE_CALENDAR = "maintenance_calendar"

DEFAULT_TANK_CAPACITY = 83.0
DEFAULT_SCAN_INTERVAL = 60
DEFAULT_FUEL_RISE_THRESHOLD = 5.0
DEFAULT_FUEL_STABILISATION_MINUTES = 5
