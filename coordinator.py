"""DataUpdateCoordinator for Toybox 3D Printer."""

import logging
from typing import override

from toybox_api import (
    APIError,
    AuthenticationError,
    ConnectionError as ToyboxConnectionError,
    SessionExpiredError,
    ToyBoxClient as ToyboxClient,
    ToyBoxData as ToyboxData,
)

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import ACTIVE_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class ToyboxDataUpdateCoordinator(DataUpdateCoordinator[ToyboxData]):
    """Manage fetching data from the Toybox API."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: ToyboxClient,
        entry: ConfigEntry,
    ) -> None:
        """Initialize coordinator."""
        self.client = client
        self.entry = entry

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=DEFAULT_SCAN_INTERVAL,
        )

    @override
    async def _async_update_data(self) -> ToyboxData:
        """Fetch data from the Toybox API.

        Since we maintain a persistent DDP WebSocket connection, "fetching"
        really means reading from the locally-synced Meteor collections.
        The actual data arrives in real-time via DDP subscription messages.

        We still dynamically adjust the polling interval so HA entities
        update more frequently during active prints.
        """
        try:
            data = await self.client.get_all_data()

        except (AuthenticationError, SessionExpiredError) as error:
            raise ConfigEntryAuthFailed(
                "Authentication failed, please re-enter credentials"
            ) from error

        except ToyboxConnectionError as error:
            raise UpdateFailed(f"Cannot connect to make.toys: {error}") from error

        except APIError as error:
            raise UpdateFailed(f"API error: {error}") from error

        else:
            # Dynamic polling: poll faster during active prints
            interval = (
                ACTIVE_SCAN_INTERVAL
                if data.is_printing or data.is_busy
                else DEFAULT_SCAN_INTERVAL
            )
            if self.update_interval != interval:
                _LOGGER.debug("Switching polling interval to %s", interval)
                self.update_interval = interval

            return data
