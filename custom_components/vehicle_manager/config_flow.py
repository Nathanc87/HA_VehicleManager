"""Config flow for Vehicle Manager."""

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_FUEL_LEVEL_ENTITY,
    CONF_FUEL_RATE_ENTITY,
    CONF_ENGINE_ENTITY,
    CONF_ENGINE_ENTITY_TYPE,
    CONF_ENGINE_RPM_THRESHOLD,
    CONF_TRIP_END_DELAY,
    CONF_MAX_FUEL_SAMPLE_GAP,
    CONF_MIN_TRIP_DISTANCE,
    CONF_FUEL_RISE_THRESHOLD,
    CONF_FUEL_STABILISATION_MINUTES,
    CONF_MAINTENANCE_CALENDAR,
    CONF_ODOMETER_ENTITY,
    CONF_TANK_CAPACITY,
    CONF_VEHICLE_NAME,
    DEFAULT_TANK_CAPACITY,
    DEFAULT_FUEL_RISE_THRESHOLD,
    DEFAULT_FUEL_STABILISATION_MINUTES,
    DEFAULT_ENGINE_RPM_THRESHOLD,
    DEFAULT_TRIP_END_DELAY,
    DEFAULT_MAX_FUEL_SAMPLE_GAP,
    DEFAULT_MIN_TRIP_DISTANCE,
    DOMAIN,
)


def _entity_selector():
    """Return a selector for Home Assistant sensor entities."""
    return selector.EntitySelector(
        selector.EntitySelectorConfig(domain="sensor")
    )


def _engine_selector():
    """Select a binary running signal or an RPM sensor."""
    return selector.EntitySelector(selector.EntitySelectorConfig(domain=["binary_sensor", "sensor"]))


def _seconds_selector(minimum, maximum):
    return selector.NumberSelector(selector.NumberSelectorConfig(
        min=minimum, max=maximum, step=1,
        mode=selector.NumberSelectorMode.BOX, unit_of_measurement="s"
    ))


def _calendar_selector():
    """Return a selector for a Home Assistant calendar entity."""
    return selector.EntitySelector(
        selector.EntitySelectorConfig(domain="calendar", integration="local_calendar")
    )


def _fuel_threshold_selector():
    """Return a selector for the fuel-level rise needed to detect a fill."""
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=1, max=30, step=0.5,
            mode=selector.NumberSelectorMode.BOX,
            unit_of_measurement="%",
        )
    )


def _stabilisation_selector():
    """Return a selector for the time a fuel rise must remain stable."""
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=1, max=30, step=1,
            mode=selector.NumberSelectorMode.BOX,
            unit_of_measurement="min",
        )
    )


def _tank_capacity_selector():
    """Return a selector for the fuel tank capacity in litres."""
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=1,
            max=500,
            step=0.1,
            mode=selector.NumberSelectorMode.BOX,
            unit_of_measurement="L",
        )
    )


class VehicleManagerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Vehicle Manager."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Add a vehicle."""
        errors: dict[str, str] = {}

        if user_input is not None:
            name = user_input[CONF_VEHICLE_NAME].strip()
            odometer_entity = user_input[CONF_ODOMETER_ENTITY]
            fuel_level_entity = user_input.get(CONF_FUEL_LEVEL_ENTITY)

            await self.async_set_unique_id(f"{name.lower()}_{odometer_entity}")
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title=name,
                data={
                    CONF_VEHICLE_NAME: name,
                    CONF_ODOMETER_ENTITY: odometer_entity,
                    CONF_FUEL_LEVEL_ENTITY: fuel_level_entity or "",
                    CONF_TANK_CAPACITY: float(
                        user_input.get(CONF_TANK_CAPACITY, DEFAULT_TANK_CAPACITY)
                    ),
                    CONF_FUEL_RISE_THRESHOLD: float(
                        user_input.get(CONF_FUEL_RISE_THRESHOLD, DEFAULT_FUEL_RISE_THRESHOLD)
                    ),
                    CONF_FUEL_STABILISATION_MINUTES: int(
                        user_input.get(CONF_FUEL_STABILISATION_MINUTES, DEFAULT_FUEL_STABILISATION_MINUTES)
                    ),
                    CONF_MAINTENANCE_CALENDAR: user_input.get(CONF_MAINTENANCE_CALENDAR) or "",
                    CONF_FUEL_RATE_ENTITY: user_input.get(CONF_FUEL_RATE_ENTITY) or "",
                    CONF_ENGINE_ENTITY: user_input.get(CONF_ENGINE_ENTITY) or "",
                    CONF_ENGINE_ENTITY_TYPE: user_input.get(CONF_ENGINE_ENTITY_TYPE, "binary_sensor"),
                    CONF_ENGINE_RPM_THRESHOLD: int(user_input.get(CONF_ENGINE_RPM_THRESHOLD, DEFAULT_ENGINE_RPM_THRESHOLD)),
                    CONF_TRIP_END_DELAY: int(user_input.get(CONF_TRIP_END_DELAY, DEFAULT_TRIP_END_DELAY)),
                    CONF_MAX_FUEL_SAMPLE_GAP: int(user_input.get(CONF_MAX_FUEL_SAMPLE_GAP, DEFAULT_MAX_FUEL_SAMPLE_GAP)),
                    CONF_MIN_TRIP_DISTANCE: float(user_input.get(CONF_MIN_TRIP_DISTANCE, DEFAULT_MIN_TRIP_DISTANCE)),
                },
            )

        schema = vol.Schema(
            {
                vol.Required(CONF_VEHICLE_NAME): str,
                vol.Required(CONF_ODOMETER_ENTITY): _entity_selector(),
                vol.Optional(CONF_FUEL_LEVEL_ENTITY): _entity_selector(),
                vol.Required(
                    CONF_TANK_CAPACITY, default=DEFAULT_TANK_CAPACITY
                ): _tank_capacity_selector(),
                vol.Required(
                    CONF_FUEL_RISE_THRESHOLD, default=DEFAULT_FUEL_RISE_THRESHOLD
                ): _fuel_threshold_selector(),
                vol.Required(
                    CONF_FUEL_STABILISATION_MINUTES, default=DEFAULT_FUEL_STABILISATION_MINUTES
                ): _stabilisation_selector(),
                vol.Optional(CONF_MAINTENANCE_CALENDAR): _calendar_selector(),
                vol.Optional(CONF_FUEL_RATE_ENTITY): _entity_selector(),
                vol.Optional(CONF_ENGINE_ENTITY): _engine_selector(),
                vol.Required(CONF_ENGINE_ENTITY_TYPE, default="binary_sensor"): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=[
                        selector.SelectOptionDict(value="binary_sensor", label="Binary sensor (on/off)"),
                        selector.SelectOptionDict(value="rpm", label="RPM sensor"),
                    ], mode=selector.SelectSelectorMode.DROPDOWN)
                ),
                vol.Required(CONF_ENGINE_RPM_THRESHOLD, default=DEFAULT_ENGINE_RPM_THRESHOLD): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=100, max=2000, step=50, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="RPM")
                ),
                vol.Required(CONF_TRIP_END_DELAY, default=DEFAULT_TRIP_END_DELAY): _seconds_selector(30, 1800),
                vol.Required(CONF_MAX_FUEL_SAMPLE_GAP, default=DEFAULT_MAX_FUEL_SAMPLE_GAP): _seconds_selector(10, 600),
                vol.Required(CONF_MIN_TRIP_DISTANCE, default=DEFAULT_MIN_TRIP_DISTANCE): selector.NumberSelector(selector.NumberSelectorConfig(min=1, max=20, step=1, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="km")),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
            description_placeholders={
                "note": (
                    "Select the odometer sensor in kilometres and, if available, "
                    "the fuel-level sensor reported as a percentage."
                )
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Return the options flow."""
        return VehicleManagerOptionsFlow()


class VehicleManagerOptionsFlow(config_entries.OptionsFlow):
    """Handle options for a vehicle."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        """Manage vehicle options."""
        if user_input is not None:
            user_input[CONF_FUEL_LEVEL_ENTITY] = (
                user_input.get(CONF_FUEL_LEVEL_ENTITY) or ""
            )
            user_input[CONF_TANK_CAPACITY] = float(
                user_input.get(CONF_TANK_CAPACITY, DEFAULT_TANK_CAPACITY)
            )
            user_input[CONF_FUEL_RISE_THRESHOLD] = float(
                user_input.get(CONF_FUEL_RISE_THRESHOLD, DEFAULT_FUEL_RISE_THRESHOLD)
            )
            user_input[CONF_FUEL_STABILISATION_MINUTES] = int(
                user_input.get(CONF_FUEL_STABILISATION_MINUTES, DEFAULT_FUEL_STABILISATION_MINUTES)
            )
            user_input[CONF_MAINTENANCE_CALENDAR] = user_input.get(CONF_MAINTENANCE_CALENDAR) or ""
            user_input[CONF_FUEL_RATE_ENTITY] = user_input.get(CONF_FUEL_RATE_ENTITY) or ""
            user_input[CONF_ENGINE_ENTITY] = user_input.get(CONF_ENGINE_ENTITY) or ""
            user_input[CONF_ENGINE_RPM_THRESHOLD] = int(user_input.get(CONF_ENGINE_RPM_THRESHOLD, DEFAULT_ENGINE_RPM_THRESHOLD))
            user_input[CONF_TRIP_END_DELAY] = int(user_input.get(CONF_TRIP_END_DELAY, DEFAULT_TRIP_END_DELAY))
            user_input[CONF_MAX_FUEL_SAMPLE_GAP] = int(user_input.get(CONF_MAX_FUEL_SAMPLE_GAP, DEFAULT_MAX_FUEL_SAMPLE_GAP))
            user_input[CONF_MIN_TRIP_DISTANCE] = float(user_input.get(CONF_MIN_TRIP_DISTANCE, DEFAULT_MIN_TRIP_DISTANCE))
            return self.async_create_entry(title="", data=user_input)

        current_odometer = self.config_entry.options.get(
            CONF_ODOMETER_ENTITY,
            self.config_entry.data.get(CONF_ODOMETER_ENTITY),
        )
        current_fuel_sensor = self.config_entry.options.get(
            CONF_FUEL_LEVEL_ENTITY,
            self.config_entry.data.get(CONF_FUEL_LEVEL_ENTITY, ""),
        )
        current_capacity = self.config_entry.options.get(
            CONF_TANK_CAPACITY,
            self.config_entry.data.get(CONF_TANK_CAPACITY, DEFAULT_TANK_CAPACITY),
        )
        current_threshold = self.config_entry.options.get(
            CONF_FUEL_RISE_THRESHOLD,
            self.config_entry.data.get(CONF_FUEL_RISE_THRESHOLD, DEFAULT_FUEL_RISE_THRESHOLD),
        )
        current_stabilisation = self.config_entry.options.get(
            CONF_FUEL_STABILISATION_MINUTES,
            self.config_entry.data.get(CONF_FUEL_STABILISATION_MINUTES, DEFAULT_FUEL_STABILISATION_MINUTES),
        )

        current_fuel_rate = self.config_entry.options.get(CONF_FUEL_RATE_ENTITY, self.config_entry.data.get(CONF_FUEL_RATE_ENTITY, ""))
        current_engine = self.config_entry.options.get(CONF_ENGINE_ENTITY, self.config_entry.data.get(CONF_ENGINE_ENTITY, ""))
        current_engine_type = self.config_entry.options.get(CONF_ENGINE_ENTITY_TYPE, self.config_entry.data.get(CONF_ENGINE_ENTITY_TYPE, "binary_sensor"))
        current_rpm_threshold = self.config_entry.options.get(CONF_ENGINE_RPM_THRESHOLD, self.config_entry.data.get(CONF_ENGINE_RPM_THRESHOLD, DEFAULT_ENGINE_RPM_THRESHOLD))
        current_trip_delay = self.config_entry.options.get(CONF_TRIP_END_DELAY, self.config_entry.data.get(CONF_TRIP_END_DELAY, DEFAULT_TRIP_END_DELAY))
        current_sample_gap = self.config_entry.options.get(CONF_MAX_FUEL_SAMPLE_GAP, self.config_entry.data.get(CONF_MAX_FUEL_SAMPLE_GAP, DEFAULT_MAX_FUEL_SAMPLE_GAP))
        current_min_trip_distance = self.config_entry.options.get(CONF_MIN_TRIP_DISTANCE, self.config_entry.data.get(CONF_MIN_TRIP_DISTANCE, DEFAULT_MIN_TRIP_DISTANCE))
        current_calendar = self.config_entry.options.get(
            CONF_MAINTENANCE_CALENDAR,
            self.config_entry.data.get(CONF_MAINTENANCE_CALENDAR, ""),
        )

        fuel_entity_selector = (
            vol.Optional(CONF_FUEL_LEVEL_ENTITY, default=current_fuel_sensor)
            if current_fuel_sensor
            else vol.Optional(CONF_FUEL_LEVEL_ENTITY)
        )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_ODOMETER_ENTITY, default=current_odometer
                ): _entity_selector(),
                fuel_entity_selector: _entity_selector(),
                vol.Optional(
                    CONF_MAINTENANCE_CALENDAR, default=current_calendar or None
                ): _calendar_selector(),
                vol.Required(
                    CONF_TANK_CAPACITY, default=float(current_capacity)
                ): _tank_capacity_selector(),
                vol.Required(
                    CONF_FUEL_RISE_THRESHOLD, default=float(current_threshold)
                ): _fuel_threshold_selector(),
                vol.Required(
                    CONF_FUEL_STABILISATION_MINUTES, default=int(current_stabilisation)
                ): _stabilisation_selector(),
                vol.Optional(CONF_FUEL_RATE_ENTITY, default=current_fuel_rate or None): _entity_selector(),
                vol.Optional(CONF_ENGINE_ENTITY, default=current_engine or None): _engine_selector(),
                vol.Required(CONF_ENGINE_ENTITY_TYPE, default=current_engine_type): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=[
                        selector.SelectOptionDict(value="binary_sensor", label="Binary sensor (on/off)"),
                        selector.SelectOptionDict(value="rpm", label="RPM sensor"),
                    ], mode=selector.SelectSelectorMode.DROPDOWN)
                ),
                vol.Required(CONF_ENGINE_RPM_THRESHOLD, default=int(current_rpm_threshold)): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=100, max=2000, step=50, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="RPM")
                ),
                vol.Required(CONF_TRIP_END_DELAY, default=int(current_trip_delay)): _seconds_selector(30, 1800),
                vol.Required(CONF_MAX_FUEL_SAMPLE_GAP, default=int(current_sample_gap)): _seconds_selector(10, 600),
                vol.Required(CONF_MIN_TRIP_DISTANCE, default=float(current_min_trip_distance)): selector.NumberSelector(selector.NumberSelectorConfig(min=1, max=20, step=1, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="km")),
            }
        )

        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            description_placeholders={
                "note": (
                    "Change the odometer or fuel-level sensor used by this vehicle. "
                    "Fuel level should be reported as a percentage."
                )
            },
        )
