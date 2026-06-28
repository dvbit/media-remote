# Media Remote

> Integrazione personalizzata Home Assistant + firmware ESPHome LVGL per la navigazione Spotify e il controllo della riproduzione su dispositivi Linkplay.

[![HACS Compatible](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![HA Version](https://img.shields.io/badge/HA-2024.8%2B-blue.svg)](https://www.home-assistant.io)

## Panoramica

**Media Remote** trasforma un display touchscreen ESP32-S3 in un telecomando Spotify che riproduce musica su dispositivi Linkplay (Arylic, WiiM, ecc.) tramite Spotify Connect.

### Funzionalità

- **Navigazione libreria Spotify**: Esplora playlist, album, artisti direttamente dal touchscreen
- **Schermata Now Playing**: Titolo, artista, album e copertina renderizzati su schermo LVGL 480×480
- **Controlli riproduzione**: Play/pausa, avanti, indietro, volume — tutto via touch
- **Copertine in tempo reale**: Album art scaricata tramite `online_image` di ESPHome
- **Target Linkplay**: Riproduce sul dispositivo Linkplay via Spotify Connect

### Architettura

```
┌──────────────┐     HA API      ┌──────────────┐    Spotify API    ┌─────────┐
│  ESP32-S3    │ ◄──────────────►│ Home         │ ◄────────────────►│ Spotify │
│  LVGL Touch  │  sensori/svc    │ Assistant    │   browse/play     │   API   │
│  Display     │                 │              │                   └─────────┘
└──────────────┘                 │  media_remote│    Spotify Connect
                                 │  integrazione│ ──────────────────►┌──────────┐
                                 └──────────────┘                    │ Linkplay │
                                                                     │ Device   │
                                                                     └──────────┘
```

## Requisiti

### Hardware

- **Display ESP32-S3**: Guition ESP32-S3-4848S040 (480×480, touch capacitivo, PSRAM)
- **Dispositivo Linkplay**: Arylic Up2Stream, WiiM Mini/Pro o qualsiasi speaker basato su Linkplay
- **Spotify Premium**: Necessario per l'integrazione Spotify in Home Assistant

### Software

- **Home Assistant** 2024.8 o successivo
- **ESPHome** 2025.2 o successivo (per LVGL + supporto JPEG online_image)
- **HACS** (per installazione semplificata)
- **Integrazione Spotify** configurata in Home Assistant
- **Integrazione LinkPlay** configurata in Home Assistant (integrata da 2024.8)

## Installazione

### 1. Integrazione HA (via HACS)

1. Apri HACS → Integrazioni → Repository personalizzati
2. Aggiungi `https://github.com/dvbit/media-remote` come Integrazione
3. Installa **Media Remote**
4. Riavvia Home Assistant
5. Vai su Impostazioni → Dispositivi e servizi → Aggiungi integrazione → **Media Remote**
6. Seleziona l'entità media player **Spotify**
7. Seleziona l'entità media player **Linkplay**

### 2. Firmware ESPHome

1. Copia `esphome/media-remote-display.yaml` nella directory di configurazione ESPHome
2. Crea o aggiorna il file `secrets.yaml`:
   ```yaml
   wifi_ssid: "tuo-ssid"
   wifi_password: "tua-password"
   api_key: "chiave-crittografia-api"
   ota_password: "password-ota"
   ap_password: "password-ap"
   ```
3. Flasha il firmware sul Guition ESP32-S3-4848S040
4. Il dispositivo apparirà in Home Assistant per l'adozione

## Utilizzo

### Schermata Now Playing

La schermata principale mostra il brano in riproduzione con:
- Copertina album (200×200, scaricata in tempo reale)
- Titolo brano, artista e nome album
- Barra di progresso con tempo trascorso/totale
- Pulsanti Play/Pausa, Precedente, Successivo
- Navigazione verso le schermate Browse e Volume

### Schermata Browse

Tocca l'icona playlist (in basso a sinistra della schermata Now Playing):
- Naviga le categorie: Playlist, Album, Artisti, ecc.
- Tocca un elemento espandibile (icona chevron) per entrare
- Tocca un elemento riproducibile (icona play) per avviare la riproduzione sul Linkplay
- Pulsante indietro per salire di un livello
- Pulsante home per tornare a Now Playing

### Schermata Volume

Tocca l'icona altoparlante (in basso a destra della schermata Now Playing):
- Arco scorrevole per controllo preciso del volume (0–100%)
- Le modifiche vengono inviate in tempo reale al dispositivo Linkplay

## Servizi

L'integrazione espone tre servizi per le automazioni:

| Servizio | Descrizione |
|----------|-------------|
| `media_remote.browse` | Naviga la libreria Spotify (azioni: `root`, `item`, `back`) |
| `media_remote.play_item` | Riproduce un elemento per indice sul dispositivo Linkplay |
| `media_remote.media_control` | Controllo riproduzione (comandi: `play`, `pause`, `play_pause`, `next`, `previous`, `volume_up`, `volume_down`, `volume_set`) |

### Esempi di automazione

```yaml
# Naviga alla root della libreria Spotify
- action: media_remote.browse
  data:
    action: root

# Riproduci il primo elemento nella lista
- action: media_remote.play_item
  data:
    index: 0

# Passa al brano successivo
- action: media_remote.media_control
  data:
    command: next

# Imposta il volume al 30%
- action: media_remote.media_control
  data:
    command: volume_set
    volume: 30
```

## Sensori

L'integrazione crea queste entità sensore:

| Sensore | Descrizione |
|---------|-------------|
| `sensor.media_remote_state` | Stato riproduzione (playing/paused/idle/off) |
| `sensor.media_remote_title` | Titolo brano corrente |
| `sensor.media_remote_artist` | Artista corrente |
| `sensor.media_remote_album` | Album corrente |
| `sensor.media_remote_artwork_url` | URL diretto immagine Spotify |
| `sensor.media_remote_progress` | Posizione riproduzione (secondi) |
| `sensor.media_remote_duration` | Durata brano (secondi) |
| `sensor.media_remote_volume` | Livello volume (0–100%) |
| `sensor.media_remote_browse_json` | Risultati navigazione JSON per ESPHome |

## Specifica

Questo progetto è stato costruito dalla seguente specifica:

- **Hardware**: ESP32-S3 Guition 4848S040 (480×480, LVGL, PSRAM) + Arylic Up2Stream Amp
- **Architettura**: ESPHome ↔ HA ↔ Spotify/Linkplay
- **Funzionalità**: Navigazione libreria Spotify su touchscreen LVGL, riproduzione su Linkplay, visualizzazione copertine
- **Flusso dati**: HA gestisce OAuth/navigazione/stato; ESPHome visualizza e invia comandi
- **Copertine**: JPEG via `online_image` (evita problemi decodifica PNG su Guition 4848S040)
- **Riproduzione**: Spotify Connect — dispositivo Linkplay selezionato come sorgente Spotify

## Risoluzione problemi

- **Copertina non visibile**: Assicurati che HA sia raggiungibile dalla rete ESP32. Gli URL delle immagini Spotify sono link CDN diretti e non richiedono autenticazione.
- **Browse vuoto**: Verifica che l'integrazione Spotify sia configurata e che l'entità media player supporti `browse_media`.
- **Linkplay non riproduce**: Il dispositivo Linkplay deve apparire come target Spotify Connect. Assicurati che sia sulla stessa rete e che Spotify Connect sia abilitato.
- **Problemi PNG su Guition 4848S040**: Il firmware usa intenzionalmente il formato JPEG per problemi noti di decodifica PNG su questa scheda (vedi esphome/issues#6836).

## Licenza

Licenza MIT — vedi [LICENSE](LICENSE) per i dettagli.
