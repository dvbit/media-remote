"""Sensor platform for the Media Remote integration.

Ref: Media Remote Specification v1.0
Exposes now-playing and browse data as sensor entities for ESPHome consumption.

Entities created:
- sensor.media_remote_state       → playing/paused/idle/off
- sensor.media_remote_title       → Current track title
- sensor.media_remote_artist      → Current track artist
- sensor.media_remote_album       → Current track album
- sensor.media_remote_artwork_url → Direct Spotify image URL for online_image
- sensor.media_remote_progress    → Playback position in seconds
- sensor.media_remote_duration    → Track duration in seconds
- sensor.media_remote_volume      → Volume level 0–100
- sensor.media_remote_browse_json → JSON browse results for LVGL list

Ref: HA Sensor Entity
https://developers.home-assistant.io/docs/core/entity/sensor/
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MediaRemoteCoordinator, NowPlayingData


@dataclass(frozen=True, kw_only=True)
class MediaRemoteSensorDescription(SensorEntityDescription):
    """Sensor description with a value extractor function.

    Ref: HA SensorEntityDescription pattern.
    """

    value_fn: Callable[[NowPlayingData], str | int]


# Sensor definitions — each maps to one NowPlayingData field
# Ref: Media Remote Spec — sensor entity list
SENSOR_DESCRIPTIONS: list[MediaRemoteSensorDescription] = [
    MediaRemoteSensorDescription(
        key="state",
        translation_key="state",
        icon="mdi:play-circle-outline",
        value_fn=lambda data: data.state,
    ),
    MediaRemoteSensorDescription(
        key="title",
        translation_key="title",
        icon="mdi:music-note",
        value_fn=lambda data: data.title,
    ),
    MediaRemoteSensorDescription(
        key="artist",
        translation_key="artist",
        icon="mdi:account-music",
        value_fn=lambda data: data.artist,
    ),
    MediaRemoteSensorDescription(
        key="album",
        translation_key="album",
        icon="mdi:album",
        value_fn=lambda data: data.album,
    ),
    MediaRemoteSensorDescription(
        key="artwork_url",
        translation_key="artwork_url",
        icon="mdi:image",
        value_fn=lambda data: data.artwork_url,
    ),
    MediaRemoteSensorDescription(
        key="progress",
        translation_key="progress",
        icon="mdi:progress-clock",
        native_unit_of_measurement="s",
        value_fn=lambda data: data.progress,
    ),
    MediaRemoteSensorDescription(
        key="duration",
        translation_key="duration",
        icon="mdi:timer-outline",
        native_unit_of_measurement="s",
        value_fn=lambda data: data.duration,
    ),
    MediaRemoteSensorDescription(
        key="volume",
        translation_key="volume",
        icon="mdi:volume-high",
        native_unit_of_measurement="%",
        value_fn=lambda data: data.volume,
    ),
    MediaRemoteSensorDescription(
        key="browse_json",
        translation_key="browse_json",
        icon="mdi:format-list-bulleted",
        value_fn=lambda data: data.browse_json,
    ),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Media Remote sensor entities from a config entry.

    Ref: HA platform setup pattern.
    """
    coordinator: MediaRemoteCoordinator = hass.data[DOMAIN][entry.entry_id]

    async_add_entities(
        MediaRemoteSensor(coordinator, description)
        for description in SENSOR_DESCRIPTIONS
    )


class MediaRemoteSensor(CoordinatorEntity[MediaRemoteCoordinator], SensorEntity):
    """Sensor entity exposing a single now-playing or browse field.

    Ref: CoordinatorEntity pattern — auto-updates when coordinator refreshes.
    https://developers.home-assistant.io/docs/integration_fetching_data/#coordinated-single-api-poll
    """

    entity_description: MediaRemoteSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: MediaRemoteCoordinator,
        description: MediaRemoteSensorDescription,
    ) -> None:
        """Initialize the sensor.

        Args:
            coordinator: The data coordinator.
            description: Sensor description with value extractor.
        """
        super().__init__(coordinator)
        self.entity_description = description

        # Unique ID: config_entry_id + sensor key
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{description.key}"

        # Stable English name to prevent entity_id localization issues
        # Ref: Known HA bug — _attr_translation_key without _attr_name
        # generates localized entity_id
        self._attr_name = f"Media Remote {description.key.replace('_', ' ').title()}"

    @property
    def native_value(self) -> str | int | None:
        """Return the current sensor value.

        Ref: Extracts value from coordinator data using the description's
        value_fn callable.
        """
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
