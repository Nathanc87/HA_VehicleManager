"""Config flow for Vehicle Manager."""

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import CONF_ODOMETER_ENTITY, CONF_VEHICLE_NAME, DOMAIN


class VehicleManagerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Vehicle Manager."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Add a vehicle."""
        errors: dict[str, str] = {}

        if user_input is not None:
            name = user_input[CONF_VEHICLE_NAME].strip()
            odometer_entity = user_input[CONF_ODOMETER_ENTITY]

            await self.async_set_unique_id(f"{name.lower()}_{odometer_entity}")
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title=name,
                data={
                    CONF_VEHICLE_NAME: name,
                    CONF_ODOMETER_ENTITY: odometer_entity,
                },
            )

        schema = vol.Schema(
            {
                vol.Required(CONF_VEHICLE_NAME): str,
                vol.Required(CONF_ODOMETER_ENTITY): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="sensor")
                ),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
            description_placeholders={
                "note": "Select the Home Assistant sensor that provides the vehicle odometer in kilometres."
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
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({})
        )
