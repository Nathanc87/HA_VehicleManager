"""Config flow for Vehicle Manager."""

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_FUEL_LEVEL_ENTITY,
    CONF_FUEL_RISE_THRESHOLD,
    CONF_FUEL_STABILISATION_MINUTES,
    CONF_MAINTENANCE_CALENDAR,
    CONF_ODOMETER_ENTITY,
    CONF_TANK_CAPACITY,
    CONF_VEHICLE_NAME,
    DEFAULT_TANK_CAPACITY,
    DEFAULT_FUEL_RISE_THRESHOLD,
    DEFAULT_FUEL_STABILISATION_MINUTES,
    DOMAIN,
)


def _entity_selector():
    """Return a selector for Home Assistant sensor entities."""
    return selector.EntitySelector(
        selector.EntitySelectorConfig(domain="sensor")
    )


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
