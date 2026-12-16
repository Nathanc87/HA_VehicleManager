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
CONF_FUEL_RATE_ENTITY = "fuel_rate_entity"
CONF_ENGINE_ENTITY = "engine_entity"
CONF_ENGINE_ENTITY_TYPE = "engine_entity_type"
CONF_ENGINE_RPM_THRESHOLD = "engine_rpm_threshold"
CONF_TRIP_END_DELAY = "trip_end_delay"
CONF_MAX_FUEL_SAMPLE_GAP = "max_fuel_sample_gap"

DEFAULT_TANK_CAPACITY = 83.0
DEFAULT_SCAN_INTERVAL = 60
DEFAULT_FUEL_RISE_THRESHOLD = 5.0
DEFAULT_FUEL_STABILISATION_MINUTES = 5
DEFAULT_ENGINE_RPM_THRESHOLD = 400
DEFAULT_TRIP_END_DELAY = 300
DEFAULT_MAX_FUEL_SAMPLE_GAP = 120

CONF_MIN_TRIP_DISTANCE = "min_trip_distance"
DEFAULT_MIN_TRIP_DISTANCE = 1.0
