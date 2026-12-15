"""Vehicle Manager integration."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN, PLATFORMS
from .services import async_setup_services, async_unload_services
from .storage import default_data, get_store


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up Vehicle Manager services."""
    hass.data.setdefault(DOMAIN, {})
    await async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Load stored vehicle records and set up platforms."""
    hass.data.setdefault(DOMAIN, {})
    stored = await get_store(hass, entry.entry_id).async_load()
    hass.data[DOMAIN][entry.entry_id] = stored or default_data()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a vehicle."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        hass.data[DOMAIN].pop(f"{entry.entry_id}_coordinator", None)
        await async_unload_services(hass, entry.entry_id)
    return unloaded
