"""Browse media handler for the Media Remote integration.

Ref: Media Remote Specification v1.0
- Calls async_browse_media on the Spotify media_player entity.
- Converts BrowseMedia results into BrowseItem list for the coordinator.
- Supports navigation stack (push/pop) for drill-down browsing.

Ref: HA BrowseMedia model
https://developers.home-assistant.io/docs/core/entity/media-player/#browse-media
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.media_player import BrowseMedia
from homeassistant.core import HomeAssistant

from .const import BROWSE_PAGE_SIZE, BROWSE_ROOT_TYPES
from .coordinator import BrowseItem, BrowseState, MediaRemoteCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_browse_root(
    hass: HomeAssistant,
    coordinator: MediaRemoteCoordinator,
) -> None:
    """Browse the root level of Spotify media library.

    Ref: Spotify integration browse root — returns categories like
    Playlists, Recently Played, Saved Albums, etc.
    Resets the navigation stack.
    """
    coordinator.browse_state = BrowseState()

    entity = hass.states.get(coordinator.spotify_entity)
    if entity is None:
        _LOGGER.warning("Spotify entity %s not found", coordinator.spotify_entity)
        return

    try:
        # Get the media_player component to call browse_media
        # Ref: HA media_player platform — async_browse_media method
        component = hass.data.get("media_player")
        if component is None:
            _LOGGER.error("media_player component not loaded")
            return

        player = component.get_entity(coordinator.spotify_entity)
        if player is None:
            _LOGGER.error("Cannot get Spotify player entity object")
            return

        # Call browse_media with no args to get root
        # Ref: async_browse_media(media_content_type=None, media_content_id=None)
        result: BrowseMedia = await player.async_browse_media(
            media_content_type=None,
            media_content_id=None,
        )

        _parse_browse_result(coordinator.browse_state, result)

    except Exception:
        _LOGGER.exception("Error browsing Spotify root")


async def async_browse_item(
    hass: HomeAssistant,
    coordinator: MediaRemoteCoordinator,
    index: int,
) -> None:
    """Drill into a browse item by its index in the current list.

    Ref: Media Remote Spec — navigate into expandable items.
    Pushes current position onto the navigation stack.

    Args:
        hass: Home Assistant instance.
        coordinator: The media remote coordinator.
        index: Index of the item in the current browse list.
    """
    browse = coordinator.browse_state

    if index < 0 or index >= len(browse.items):
        _LOGGER.warning("Browse index %d out of range (0–%d)", index, len(browse.items) - 1)
        return

    item = browse.items[index]

    if not item.can_expand:
        _LOGGER.info("Item '%s' cannot be expanded", item.title)
        return

    try:
        component = hass.data.get("media_player")
        if component is None:
            return

        player = component.get_entity(coordinator.spotify_entity)
        if player is None:
            return

        # Push current state onto the stack for back navigation
        browse.path_stack.append(
            (item.media_content_type, item.media_content_id)
        )

        # Drill into the selected item
        # Ref: async_browse_media(media_content_type, media_content_id)
        result: BrowseMedia = await player.async_browse_media(
            media_content_type=item.media_content_type,
            media_content_id=item.media_content_id,
        )

        _parse_browse_result(browse, result)

    except Exception:
        _LOGGER.exception("Error browsing item '%s'", item.title)
        # Pop the stack entry we just added since browse failed
        if browse.path_stack:
            browse.path_stack.pop()


async def async_browse_back(
    hass: HomeAssistant,
    coordinator: MediaRemoteCoordinator,
) -> None:
    """Navigate back one level in the browse hierarchy.

    Ref: Media Remote Spec — pop navigation stack.
    If stack is empty, returns to root.
    """
    browse = coordinator.browse_state

    if not browse.path_stack:
        # Already at root — refresh root
        await async_browse_root(hass, coordinator)
        return

    # Pop the last entry
    browse.path_stack.pop()

    if not browse.path_stack:
        # Stack empty now — go to root
        await async_browse_root(hass, coordinator)
        return

    # Re-browse the parent item
    content_type, content_id = browse.path_stack[-1]

    try:
        component = hass.data.get("media_player")
        if component is None:
            return

        player = component.get_entity(coordinator.spotify_entity)
        if player is None:
            return

        result: BrowseMedia = await player.async_browse_media(
            media_content_type=content_type,
            media_content_id=content_id,
        )

        _parse_browse_result(browse, result)

    except Exception:
        _LOGGER.exception("Error navigating back in browse")


def _parse_browse_result(browse: BrowseState, result: BrowseMedia) -> None:
    """Parse a BrowseMedia result into BrowseItem list.

    Ref: HA BrowseMedia attributes
    - title, media_content_id, media_content_type
    - thumbnail (URL or None)
    - can_play, can_expand
    - children (list of BrowseMedia)
    """
    browse.items.clear()
    browse.page = 0

    children = result.children or []

    for child in children[:BROWSE_PAGE_SIZE * 4]:  # Keep up to 4 pages max
        browse.items.append(
            BrowseItem(
                title=child.title or "",
                media_content_id=child.media_content_id or "",
                media_content_type=child.media_content_type or "",
                thumbnail=child.thumbnail or "",
                can_play=child.can_play,
                can_expand=child.can_expand,
            )
        )
