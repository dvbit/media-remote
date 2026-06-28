"""DataUpdateCoordinator for the Media Remote integration.

Ref: Media Remote Specification v1.0
- Polls the Spotify media_player entity at a fixed interval.
- Extracts now-playing attributes: title, artist, album, artwork URL,
  media position, media duration, volume level, and playback state.
- Stores the latest browse results for ESPHome consumption.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerState,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import (
    CONF_LINKPLAY_ENTITY,
    CONF_SPOTIFY_ENTITY,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class NowPlayingData:
    """Container for the current playback state.

    Ref: HA media_player entity attributes
    https://www.home-assistant.io/integrations/media_player/#attributes
    """

    state: str = "idle"
    title: str = ""
    artist: str = ""
    album: str = ""
    artwork_url: str = ""
    progress: int = 0       # seconds
    duration: int = 0       # seconds
    volume: int = 0         # 0–100
    browse_json: str = "[]" # JSON-serialized browse items for ESPHome


@dataclass
class BrowseItem:
    """Single browse result item.

    Ref: HA BrowseMedia model
    https://developers.home-assistant.io/docs/core/entity/media-player/#browse-media
    """

    title: str
    media_content_id: str
    media_content_type: str
    thumbnail: str = ""
    can_play: bool = False
    can_expand: bool = False


@dataclass
class BrowseState:
    """Tracks the current browse navigation state.

    Ref: Media Remote Spec — browse navigation stack.
    """

    items: list[BrowseItem] = field(default_factory=list)
    path_stack: list[tuple[str, str]] = field(default_factory=list)
    page: int = 0


class MediaRemoteCoordinator(DataUpdateCoordinator[NowPlayingData]):
    """Coordinator that polls the Spotify entity for now-playing state.

    Ref: HA DataUpdateCoordinator pattern
    https://developers.home-assistant.io/docs/integration_fetching_data/#coordinated-single-api-poll
    """

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator.

        Args:
            hass: Home Assistant instance.
            entry: The config entry with Spotify/Linkplay entity IDs.
        """
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
            config_entry=entry,
        )
        # Entity IDs from config
        self.spotify_entity: str = entry.data[CONF_SPOTIFY_ENTITY]
        self.linkplay_entity: str = entry.data[CONF_LINKPLAY_ENTITY]

        # Browse navigation state (not polled — updated on service calls)
        self.browse_state = BrowseState()

    async def _async_update_data(self) -> NowPlayingData:
        """Fetch now-playing data from the Spotify media_player entity.

        Ref: HA media_player attributes
        - media_title, media_artist, media_album_name
        - entity_picture (artwork proxy URL)
        - media_position, media_duration
        - volume_level (0.0–1.0)
        """
        state = self.hass.states.get(self.spotify_entity)

        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return NowPlayingData()

        attrs = state.attributes

        # Build artwork URL — entity_picture is a relative proxy path
        artwork = attrs.get("entity_picture", "")
        if artwork and not artwork.startswith("http"):
            # Prefix with HA base URL for ESPHome online_image access
            # Ref: HA uses /api/media_player_proxy for images
            artwork = ""  # Will be set via browse or direct URL below

        # Try to get the direct Spotify image URL from media_image_url
        # Ref: Spotify integration provides media_image_url attribute
        media_image_url = attrs.get("media_image_url", "")
        if media_image_url:
            artwork = media_image_url
        elif artwork:
            # Fallback: construct full URL from entity_picture
            # ESPHome needs an absolute URL for online_image
            pass

        # Volume: HA stores as 0.0–1.0, we expose as 0–100
        volume_raw = attrs.get("volume_level", 0) or 0
        volume_pct = int(round(volume_raw * 100))

        # Map HA state to simplified state for ESPHome
        state_map = {
            MediaPlayerState.PLAYING: "playing",
            MediaPlayerState.PAUSED: "paused",
            MediaPlayerState.IDLE: "idle",
            MediaPlayerState.OFF: "off",
            "playing": "playing",
            "paused": "paused",
            "idle": "idle",
            "off": "off",
        }
        playback_state = state_map.get(state.state, "idle")

        return NowPlayingData(
            state=playback_state,
            title=attrs.get("media_title", "") or "",
            artist=attrs.get("media_artist", "") or "",
            album=attrs.get("media_album_name", "") or "",
            artwork_url=artwork,
            progress=int(attrs.get("media_position", 0) or 0),
            duration=int(attrs.get("media_duration", 0) or 0),
            volume=volume_pct,
            browse_json=self._serialize_browse(),
        )

    def _serialize_browse(self) -> str:
        """Serialize current browse items to JSON for ESPHome text_sensor.

        Ref: Media Remote Spec — browse_json format.
        Each item: {"t": title, "i": index, "p": can_play, "e": can_expand}
        Compact format to fit in ESPHome text_sensor (max ~16KB with PSRAM).
        """
        items = self.browse_state.items
        result = []
        for idx, item in enumerate(items):
            result.append(
                {
                    "t": item.title[:40],  # Truncate for display
                    "i": idx,
                    "p": item.can_play,
                    "e": item.can_expand,
                    "th": item.thumbnail[:200] if item.thumbnail else "",
                }
            )
        return json.dumps(result, separators=(",", ":"))
