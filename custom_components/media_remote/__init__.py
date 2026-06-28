"""The Media Remote integration.

Ref: Media Remote Specification v1.0
Bridges Spotify browse_media and now-playing data to ESPHome LVGL displays.
Controls playback on Linkplay devices via Spotify Connect.

Architecture:
  ESPHome ↔ HA sensors (now-playing) + HA services (browse/play/control)
  HA ↔ Spotify (browse_media + playback state)
  HA ↔ Linkplay (Spotify Connect target)

Ref: HA Integration Architecture
https://developers.home-assistant.io/docs/creating_integration_manifest
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .coordinator import MediaRemoteCoordinator
from .services import async_register_services

_LOGGER = logging.getLogger(__name__)

# Platforms this integration provides
PLATFORMS: list[Platform] = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Media Remote from a config entry.

    Ref: HA config entry lifecycle
    https://developers.home-assistant.io/docs/config_entries_index/

    Steps:
    1. Create the DataUpdateCoordinator.
    2. Perform initial data fetch.
    3. Register services (browse, play_item, media_control).
    4. Forward setup to sensor platform.
    """
    # Initialize coordinator
    coordinator = MediaRemoteCoordinator(hass, entry)

    # First data fetch — populates initial now-playing state
    await coordinator.async_config_entry_first_refresh()

    # Store coordinator in hass.data for service handlers and platform setup
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    # Register services (idempotent — skips if already registered)
    await async_register_services(hass)

    # Forward platform setup
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    _LOGGER.info(
        "Media Remote configured: Spotify=%s, Linkplay=%s",
        coordinator.spotify_entity,
        coordinator.linkplay_entity,
    )

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Media Remote config entry.

    Ref: HA config entry teardown — unloads platforms and removes stored data.
    """
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)

        # If no more entries, remove services
        if not hass.data[DOMAIN]:
            hass.data.pop(DOMAIN)
            for service_name in ("browse", "play_item", "media_control"):
                if hass.services.has_service(DOMAIN, service_name):
                    hass.services.async_remove(DOMAIN, service_name)

    return unload_ok
