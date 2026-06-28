# Media Remote

> Home Assistant custom integration + ESPHome LVGL firmware for Spotify browsing and playback control on Linkplay devices.

[![HACS Compatible](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![HA Version](https://img.shields.io/badge/HA-2024.8%2B-blue.svg)](https://www.home-assistant.io)

## Overview

**Media Remote** turns an ESP32-S3 touchscreen display into a Spotify remote control that plays music on Linkplay-based devices (Arylic, WiiM, etc.) via Spotify Connect.

### Features

- **Browse Spotify Library**: Navigate playlists, albums, artists, and more directly on the touchscreen
- **Now Playing Display**: Track title, artist, album, and artwork rendered on 480×480 LVGL screen
- **Playback Controls**: Play/pause, skip, previous, volume — all via touch
- **Artwork Display**: Album art downloaded in real-time via ESPHome `online_image`
- **Linkplay Target**: Plays on your Linkplay device via Spotify Connect

### Architecture

```
┌──────────────┐     HA API      ┌──────────────┐    Spotify API    ┌─────────┐
│  ESP32-S3    │ ◄──────────────►│ Home         │ ◄────────────────►│ Spotify │
│  LVGL Touch  │  sensors/svc    │ Assistant    │   browse/play     │   API   │
│  Display     │                 │              │                   └─────────┘
└──────────────┘                 │  media_remote│    Spotify Connect
                                 │  integration │ ──────────────────►┌──────────┐
                                 └──────────────┘                    │ Linkplay │
                                                                     │ Device   │
                                                                     └──────────┘
```

## Requirements

### Hardware

- **ESP32-S3 Display**: Guition ESP32-S3-4848S040 (480×480, capacitive touch, PSRAM)
- **Linkplay Device**: Arylic Up2Stream, WiiM Mini/Pro, or any Linkplay-based speaker
- **Spotify Premium**: Required for the Spotify integration in Home Assistant

### Software

- **Home Assistant** 2024.8 or later
- **ESPHome** 2025.2 or later (for LVGL + online_image JPEG support)
- **HACS** (for easy installation of the custom integration)
- **Spotify Integration** configured in Home Assistant
- **LinkPlay Integration** configured in Home Assistant (built-in since 2024.8)

## Installation

### 1. HA Custom Integration (via HACS)

1. Open HACS → Integrations → Custom Repositories
2. Add `https://github.com/dvbit/media-remote` as an Integration
3. Install **Media Remote**
4. Restart Home Assistant
5. Go to Settings → Devices & Services → Add Integration → **Media Remote**
6. Select your **Spotify** media player entity
7. Select your **Linkplay** media player entity

### 2. ESPHome Firmware

1. Copy `esphome/media-remote-display.yaml` to your ESPHome config directory
2. Create or update your `secrets.yaml` with:
   ```yaml
   wifi_ssid: "your-ssid"
   wifi_password: "your-password"
   api_key: "your-api-encryption-key"
   ota_password: "your-ota-password"
   ap_password: "your-ap-password"
   ```
3. Flash the firmware to your Guition ESP32-S3-4848S040
4. The device will appear in Home Assistant for adoption

## Usage

### Now Playing Screen

The main screen shows the currently playing track with:
- Album artwork (200×200, downloaded in real-time)
- Track title, artist, and album name
- Progress bar with elapsed/total time
- Play/Pause, Previous, Next buttons
- Navigation to Browse and Volume screens

### Browse Screen

Tap the playlist icon (bottom-left of Now Playing) to open the Spotify library browser:
- Navigate categories: Playlists, Albums, Artists, etc.
- Tap an expandable item (chevron icon) to drill in
- Tap a playable item (play icon) to start playback on the Linkplay device
- Back button to go up one level
- Home button to return to Now Playing

### Volume Screen

Tap the speaker icon (bottom-right of Now Playing):
- Arc slider for precise volume control (0–100%)
- Changes are sent in real-time to the Linkplay device via Spotify

## Services

The integration exposes three services for automation:

| Service | Description |
|---------|-------------|
| `media_remote.browse` | Navigate Spotify library (actions: `root`, `item`, `back`) |
| `media_remote.play_item` | Play a browse item by index on the Linkplay device |
| `media_remote.media_control` | Playback control (commands: `play`, `pause`, `play_pause`, `next`, `previous`, `volume_up`, `volume_down`, `volume_set`) |

### Example Automations

```yaml
# Browse Spotify root from an automation
- action: media_remote.browse
  data:
    action: root

# Play the first item in the browse list
- action: media_remote.play_item
  data:
    index: 0

# Skip to next track
- action: media_remote.media_control
  data:
    command: next

# Set volume to 30%
- action: media_remote.media_control
  data:
    command: volume_set
    volume: 30
```

## Sensors

The integration creates these sensor entities:

| Sensor | Description |
|--------|-------------|
| `sensor.media_remote_state` | Playback state (playing/paused/idle/off) |
| `sensor.media_remote_title` | Current track title |
| `sensor.media_remote_artist` | Current artist |
| `sensor.media_remote_album` | Current album |
| `sensor.media_remote_artwork_url` | Direct Spotify image URL |
| `sensor.media_remote_progress` | Playback position (seconds) |
| `sensor.media_remote_duration` | Track duration (seconds) |
| `sensor.media_remote_volume` | Volume level (0–100%) |
| `sensor.media_remote_browse_json` | JSON browse results for ESPHome |

## Specification

This project was built from the following specification:

- **Hardware**: ESP32-S3 Guition 4848S040 (480×480, LVGL, PSRAM) + Arylic Up2Stream Amp
- **Architecture**: ESPHome ↔ HA ↔ Spotify/Linkplay
- **Features**: Browse Spotify library on LVGL touchscreen, play on Linkplay, display artwork
- **Data flow**: HA manages OAuth/browsing/state; ESPHome displays and sends commands
- **Artwork**: JPEG via `online_image` (avoids PNG decode issues on Guition 4848S040)
- **Playback**: Spotify Connect — Linkplay device selected as Spotify source

## Troubleshooting

- **Artwork not showing**: Ensure your HA instance is accessible from the ESP32 network. Spotify image URLs are direct CDN links and should work without authentication.
- **Browse empty**: Check that the Spotify integration is fully configured and the media player entity supports `browse_media`.
- **Linkplay not playing**: The Linkplay device must appear as a Spotify Connect target. Ensure it's on the same network and Spotify Connect is enabled.
- **PNG issues on Guition 4848S040**: The firmware uses JPEG format intentionally due to known PNG decode issues on this board (see esphome/issues#6836).

## License

MIT License — see [LICENSE](LICENSE) for details.
