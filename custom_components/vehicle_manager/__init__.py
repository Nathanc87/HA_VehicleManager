"""Vehicle Manager integration."""

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN, PLATFORMS
from .services import async_setup_services, async_unload_services
from .storage import default_data, get_store
from .websocket import async_setup as async_setup_websocket

PANEL_URL = f"/{DOMAIN}_panel"


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up Vehicle Manager services and WebSocket API."""
    hass.data.setdefault(DOMAIN, {})
    await async_setup_services(hass)
    async_setup_websocket(hass)
    return True


async def _async_register_panel(hass: HomeAssistant) -> None:
    """Register the Vehicle Manager sidebar panel."""
    if hass.data[DOMAIN].get("panel_registered"):
        return

    panel_path = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths([
        StaticPathConfig(PANEL_URL, str(panel_path), cache_headers=False)
    ])
    await panel_custom.async_register_panel(
        hass,
        webcomponent_name="vehicle-manager-panel",
        frontend_url_path=DOMAIN,
        sidebar_title="Vehicle Manager",
        sidebar_icon="mdi:car-wrench",
        module_url=f"{PANEL_URL}/vehicle-manager-panel.js",
        embed_iframe=False,
        require_admin=False,
    )
    hass.data[DOMAIN]["panel_registered"] = True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Load stored vehicle records and set up platforms."""
    hass.data.setdefault(DOMAIN, {})
    stored = await get_store(hass, entry.entry_id).async_load()
    hass.data[DOMAIN][entry.entry_id] = stored or default_data()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await _async_register_panel(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a vehicle."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        hass.data[DOMAIN].pop(f"{entry.entry_id}_coordinator", None)
        await async_unload_services(hass, entry.entry_id)
        remaining = [
            item for item in hass.config_entries.async_entries(DOMAIN)
            if item.entry_id != entry.entry_id
        ]
        if not remaining and hass.data[DOMAIN].get("panel_registered"):
            frontend.async_remove_panel(hass, DOMAIN)
            hass.data[DOMAIN].pop("panel_registered", None)
    return unloaded
