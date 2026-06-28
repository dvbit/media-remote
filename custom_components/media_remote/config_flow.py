"""Config flow for the Media Remote integration.

Ref: Media Remote Specification v1.0
Step 1: User selects the Spotify media_player entity.
Step 2: User selects the Linkplay media_player entity (playback target).
Validates that both entities exist and are media_player domain.
"""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_NAME
from homeassistant.helpers import entity_registry as er

from .const import (
    CONF_LINKPLAY_ENTITY,
    CONF_SPOTIFY_ENTITY,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


class MediaRemoteConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Media Remote.

    Ref: HA Developer Docs — Config Flow
    https://developers.home-assistant.io/docs/config_entries_config_flow_handler
    """

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Step 1: Select Spotify and Linkplay media_player entities.

        Ref: Config flow user step — presents entity selectors.
        """
        errors: dict[str, str] = {}

        if user_input is not None:
            spotify = user_input[CONF_SPOTIFY_ENTITY]
            linkplay = user_input[CONF_LINKPLAY_ENTITY]

            # Validate both entities are media_player domain
            if not spotify.startswith("media_player."):
                errors[CONF_SPOTIFY_ENTITY] = "invalid_entity"
            if not linkplay.startswith("media_player."):
                errors[CONF_LINKPLAY_ENTITY] = "invalid_entity"

            # Prevent selecting the same entity for both
            if spotify == linkplay:
                errors["base"] = "same_entity"

            if not errors:
                # Use a unique ID based on both entities to prevent duplicates
                await self.async_set_unique_id(f"{spotify}_{linkplay}")
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title="Media Remote",
                    data={
                        CONF_SPOTIFY_ENTITY: spotify,
                        CONF_LINKPLAY_ENTITY: linkplay,
                    },
                )

        # Build list of media_player entities for the selectors
        entity_reg = er.async_get(self.hass)
        media_players = [
            entry.entity_id
            for entry in entity_reg.entities.values()
            if entry.domain == "media_player" and not entry.disabled
        ]

        # Fallback: also include entities from states if not yet in registry
        for state in self.hass.states.async_all("media_player"):
            if state.entity_id not in media_players:
                media_players.append(state.entity_id)

        media_players.sort()

        if len(media_players) < 2:
            return self.async_abort(reason="not_enough_players")

        schema = vol.Schema(
            {
                vol.Required(CONF_SPOTIFY_ENTITY): vol.In(media_players),
                vol.Required(CONF_LINKPLAY_ENTITY): vol.In(media_players),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )
