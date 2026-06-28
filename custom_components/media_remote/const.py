"""Constants for the Media Remote integration.

Ref: Media Remote Specification v1.0
- Bridges Spotify browse_media to ESPHome-consumable sensors.
- Controls playback on a Linkplay target device via Spotify Connect.
"""

# Integration domain identifier
DOMAIN = "media_remote"

# Version — bumped on each iteration
VERSION = "1.0.0"

# Config flow keys (selected during setup)
CONF_SPOTIFY_ENTITY = "spotify_entity"      # media_player entity for Spotify
CONF_LINKPLAY_ENTITY = "linkplay_entity"    # media_player entity for Linkplay target

# Coordinator polling interval (seconds)
DEFAULT_SCAN_INTERVAL = 2

# Maximum browse items per page (fits LVGL list on 480x480)
BROWSE_PAGE_SIZE = 8

# Sensor entity suffixes — appended to the config entry title
SENSOR_STATE = "state"
SENSOR_TITLE = "title"
SENSOR_ARTIST = "artist"
SENSOR_ALBUM = "album"
SENSOR_ARTWORK_URL = "artwork_url"
SENSOR_PROGRESS = "progress"
SENSOR_DURATION = "duration"
SENSOR_VOLUME = "volume"
SENSOR_BROWSE_JSON = "browse_json"

# Service names
SERVICE_BROWSE = "browse"
SERVICE_PLAY_ITEM = "play_item"
SERVICE_MEDIA_CONTROL = "media_control"

# Browse root content types for Spotify
# Ref: HA Spotify integration browse_media categories
BROWSE_ROOT_TYPES = [
    "current_user_playlists",
    "current_user_recently_played",
    "current_user_saved_albums",
    "current_user_saved_tracks",
    "current_user_top_artists",
    "current_user_top_tracks",
    "featured_playlists",
    "categories",
    "new_releases",
]
