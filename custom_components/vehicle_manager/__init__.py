"""Vehicle Manager integration."""

from pathlib import Path
from uuid import uuid4

from homeassistant.components import panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN, PLATFORMS
from .services import async_setup_services
from .storage import default_data, get_store
from .trip import async_setup_trip_tracking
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
        sidebar_icon="mdi:car-cog",
        module_url=f"{PANEL_URL}/vehicle-manager-panel.js",
        embed_iframe=False,
        require_admin=False,
    )
    hass.data[DOMAIN]["panel_registered"] = True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Load stored vehicle records and set up platforms."""
    hass.data.setdefault(DOMAIN, {})
    stored = await get_store(hass, entry.entry_id).async_load()
    data = stored or default_data()
    data.setdefault("fuel_entries", [])
    data.setdefault("maintenance_entries", [])
    data.setdefault("maintenance_schedules", [])
    data.setdefault("trips", [])
    data.setdefault("idle_sessions", [])
    data.setdefault("active_trip", None)
    changed = False
    for row in data["fuel_entries"]:
        if not row.get("id"):
            row["id"] = str(uuid4())
            changed = True
    for row in data["maintenance_schedules"]:
        if not row.get("id"):
            row["id"] = str(uuid4())
            changed = True
    for row in data["maintenance_entries"]:
        if not row.get("id"):
            row["id"] = str(uuid4())
            changed = True
        if "schedule_id" not in row:
            match = next((s for s in data["maintenance_schedules"] if s["item"].casefold() == row.get("item", "").casefold()), None)
            row["schedule_id"] = match["id"] if match else None
            changed = True
    hass.data[DOMAIN][entry.entry_id] = data
    if changed:
        await get_store(hass, entry.entry_id).async_save(data)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await async_setup_trip_tracking(hass, entry)
    await _async_register_panel(hass)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload the integration when its options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a vehicle."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        hass.data[DOMAIN].pop(f"{entry.entry_id}_coordinator", None)
        hass.data[DOMAIN].pop(f"{entry.entry_id}_fuel_detection", None)
        hass.data[DOMAIN].pop(f"{entry.entry_id}_trip_runtime", None)
    return unloaded
