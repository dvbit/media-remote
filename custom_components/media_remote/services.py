"""Service handlers for the Media Remote integration.

Ref: Media Remote Specification v1.0
Services exposed:
- media_remote.browse: Navigate Spotify media library
- media_remote.play_item: Play a selected browse item on the Linkplay target
- media_remote.media_control: Playback controls (play/pause/next/prev/volume)

Ref: HA Service Registration
https://developers.home-assistant.io/docs/dev_101_services/
"""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv

from .browse import async_browse_back, async_browse_item, async_browse_root
from .const import DOMAIN, SERVICE_BROWSE, SERVICE_MEDIA_CONTROL, SERVICE_PLAY_ITEM
from .coordinator import MediaRemoteCoordinator

_LOGGER = logging.getLogger(__name__)

# Service schemas
# Ref: HA voluptuous schema validation for services
BROWSE_SCHEMA = vol.Schema(
    {
        # "root" = go to root, "item" = drill into item, "back" = go up
        vol.Required("action"): vol.In(["root", "item", "back"]),
        # Index of item to drill into (required when action=item)
        vol.Optional("index", default=0): cv.positive_int,
    }
)

PLAY_ITEM_SCHEMA = vol.Schema(
    {
        # Index of the item in the current browse list to play
        vol.Required("index"): cv.positive_int,
    }
)

MEDIA_CONTROL_SCHEMA = vol.Schema(
    {
        # Control command: play, pause, next, previous, volume_up, volume_down, volume_set
        vol.Required("command"): vol.In(
            ["play", "pause", "play_pause", "next", "previous",
             "volume_up", "volume_down", "volume_set"]
        ),
        # Volume level 0–100 (required for volume_set)
        vol.Optional("volume", default=50): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=100)
        ),
    }
)


def _get_coordinator(hass: HomeAssistant) -> MediaRemoteCoordinator | None:
    """Get the first available Media Remote coordinator.

    Ref: DOMAIN data stores coordinators keyed by config_entry.entry_id.
    """
    domain_data = hass.data.get(DOMAIN, {})
    for coordinator in domain_data.values():
        if isinstance(coordinator, MediaRemoteCoordinator):
            return coordinator
    return None


async def async_handle_browse(hass: HomeAssistant, call: ServiceCall) -> None:
    """Handle the media_remote.browse service call.

    Ref: Media Remote Spec — browse actions:
    - root: Navigate to Spotify library root
    - item: Drill into item at given index
    - back: Go up one level in navigation
    """
    coordinator = _get_coordinator(hass)
    if coordinator is None:
        _LOGGER.error("No Media Remote coordinator available")
        return

    action = call.data["action"]
    _LOGGER.debug("Browse action: %s", action)

    if action == "root":
        await async_browse_root(hass, coordinator)
    elif action == "item":
        index = call.data.get("index", 0)
        await async_browse_item(hass, coordinator, index)
    elif action == "back":
        await async_browse_back(hass, coordinator)

    # Trigger coordinator refresh to push updated browse_json to sensors
    await coordinator.async_request_refresh()


async def async_handle_play_item(hass: HomeAssistant, call: ServiceCall) -> None:
    """Handle the media_remote.play_item service call.

    Ref: Media Remote Spec — play workflow:
    1. Get the selected item from browse state by index.
    2. Select the Linkplay device as Spotify source.
    3. Call media_player.play_media on the Spotify entity.
    """
    coordinator = _get_coordinator(hass)
    if coordinator is None:
        _LOGGER.error("No Media Remote coordinator available")
        return

    index = call.data["index"]
    browse = coordinator.browse_state

    if index < 0 or index >= len(browse.items):
        _LOGGER.warning("Play index %d out of range", index)
        return

    item = browse.items[index]

    if not item.can_play:
        _LOGGER.info("Item '%s' cannot be played", item.title)
        return

    _LOGGER.info(
        "Playing '%s' (type=%s, id=%s) on %s",
        item.title, item.media_content_type,
        item.media_content_id, coordinator.linkplay_entity,
    )

    # Step 1: Select the Linkplay device as Spotify Connect source
    # Ref: media_player.select_source service
    # The Linkplay device should appear in Spotify's source list
    # when Spotify Connect is active on the same network.
    linkplay_state = hass.states.get(coordinator.linkplay_entity)
    linkplay_name = ""
    if linkplay_state:
        linkplay_name = linkplay_state.attributes.get(
            "friendly_name", coordinator.linkplay_entity
        )

    if linkplay_name:
        try:
            await hass.services.async_call(
                "media_player",
                "select_source",
                {
                    "entity_id": coordinator.spotify_entity,
                    "source": linkplay_name,
                },
                blocking=True,
            )
        except Exception:
            _LOGGER.warning(
                "Could not select source '%s' on Spotify — "
                "trying direct play_media on Linkplay",
                linkplay_name,
            )

    # Step 2: Play the media on the Spotify entity
    # Ref: media_player.play_media service
    try:
        await hass.services.async_call(
            "media_player",
            "play_media",
            {
                "entity_id": coordinator.spotify_entity,
                "media_content_type": item.media_content_type,
                "media_content_id": item.media_content_id,
            },
            blocking=True,
        )
    except Exception:
        _LOGGER.exception("Error playing media '%s'", item.title)


async def async_handle_media_control(hass: HomeAssistant, call: ServiceCall) -> None:
    """Handle the media_remote.media_control service call.

    Ref: Media Remote Spec — maps ESPHome button presses to
    media_player service calls on the Spotify entity.
    """
    coordinator = _get_coordinator(hass)
    if coordinator is None:
        _LOGGER.error("No Media Remote coordinator available")
        return

    command = call.data["command"]
    entity_id = coordinator.spotify_entity

    # Map commands to media_player services
    # Ref: HA media_player services
    # https://www.home-assistant.io/integrations/media_player/#services
    service_map: dict[str, tuple[str, dict[str, Any]]] = {
        "play": ("media_play", {}),
        "pause": ("media_pause", {}),
        "play_pause": ("media_play_pause", {}),
        "next": ("media_next_track", {}),
        "previous": ("media_previous_track", {}),
        "volume_up": ("volume_up", {}),
        "volume_down": ("volume_down", {}),
        "volume_set": (
            "volume_set",
            {"volume_level": call.data.get("volume", 50) / 100.0},
        ),
    }

    if command not in service_map:
        _LOGGER.warning("Unknown media control command: %s", command)
        return

    service, data = service_map[command]
    data["entity_id"] = entity_id

    _LOGGER.debug("Media control: %s → media_player.%s", command, service)

    try:
        await hass.services.async_call(
            "media_player", service, data, blocking=True
        )
    except Exception:
        _LOGGER.exception("Error executing media control '%s'", command)


async def async_register_services(hass: HomeAssistant) -> None:
    """Register all Media Remote services.

    Ref: HA service registration pattern.
    Called from async_setup_entry in __init__.py.
    """
    if hass.services.has_service(DOMAIN, SERVICE_BROWSE):
        # Services already registered (multiple config entries)
        return

    hass.services.async_register(
        DOMAIN, SERVICE_BROWSE, async_handle_browse, schema=BROWSE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_PLAY_ITEM, async_handle_play_item, schema=PLAY_ITEM_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_MEDIA_CONTROL, async_handle_media_control,
        schema=MEDIA_CONTROL_SCHEMA
    )

    _LOGGER.info("Media Remote services registered")
