"""Adds config flow for the Toybox integration."""

import logging
from typing import override

import probatio
from toybox_api import (
    AuthenticationError,
    ConnectionError as ToyboxConnectionError,
    ToyBoxClient as ToyboxClient,
)

from homeassistant import config_entries
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def validate_input(hass: HomeAssistant, data: dict) -> dict:
    """Validate the user input by attempting to authenticate."""
    client = ToyboxClient()
    try:
        await client.connect()
        await client.authenticate(data[CONF_EMAIL], data[CONF_PASSWORD])
        return {"title": f"Toybox ({data[CONF_EMAIL]})"}
    except AuthenticationError as error:
        raise InvalidAuth from error
    except ToyboxConnectionError as error:
        raise CannotConnect from error
    except Exception as error:
        _LOGGER.exception("Unexpected error during validation")
        raise CannotConnect from error
    finally:
        await client.close()


class ToyboxConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Toybox."""

    VERSION = 1

    @override
    async def async_step_user(
        self, user_input: dict | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                info = await validate_input(self.hass, user_input)
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except Exception:
                _LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(user_input[CONF_EMAIL])
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=info["title"],
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user",
            data_schema=probatio.Schema(
                {
                    probatio.Required(CONF_EMAIL): TextSelector(
                        TextSelectorConfig(
                            type=TextSelectorType.EMAIL,
                        )
                    ),
                    probatio.Required(CONF_PASSWORD): TextSelector(
                        TextSelectorConfig(
                            type=TextSelectorType.PASSWORD,
                        )
                    ),
                }
            ),
            errors=errors,
        )


class CannotConnect(HomeAssistantError):
    """Error to indicate we cannot connect."""


class InvalidAuth(HomeAssistantError):
    """Error to indicate invalid auth."""
