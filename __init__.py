"""The Toybox integration."""

import logging

from toybox_api import (
    AuthenticationError,
    ConnectionError as ToyboxConnectionError,
    ToyBoxClient as ToyboxClient,
)

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.device_registry import DeviceEntry, DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ToyboxDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Toybox from a config entry."""
    hass.data.setdefault(DOMAIN, {})

    client = ToyboxClient()

    try:
        await client.connect()
        await client.authenticate(
            entry.data[CONF_EMAIL],
            entry.data[CONF_PASSWORD],
        )
        await client.setup()

    except ToyboxConnectionError as error:
        await client.close()
        raise ConfigEntryNotReady(f"Cannot connect to make.toys: {error}") from error
    except AuthenticationError as error:
        await client.close()
        raise ConfigEntryNotReady(f"Authentication failed: {error}") from error

    coordinator = ToyboxDataUpdateCoordinator(hass, client, entry)
    await coordinator.async_config_entry_first_refresh()

    hass.data[DOMAIN][entry.entry_id] = {
        "coordinator": coordinator,
        "client": client,
    }

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        data = hass.data[DOMAIN].pop(entry.entry_id)
        await data["client"].close()

    return unload_ok


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: ConfigEntry, device_entry: DeviceEntry
) -> bool:
    """Allow removal of orphaned devices."""
    return True


class ToyboxEntity(CoordinatorEntity[ToyboxDataUpdateCoordinator]):
    """Representation of a Toybox entity."""

    entity_description: EntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ToyboxDataUpdateCoordinator,
        entity_description: EntityDescription,
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = entity_description

        printer = coordinator.data.printer
        self._attr_unique_id = f"{printer.printer_id}_{entity_description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, printer.printer_id)},
            name=printer.display_name.replace("ToyBox", "Toybox"),
            manufacturer="Toybox Labs",
            model=printer.model.replace("_", " ").title(),
            sw_version=printer.firmware_version,
            hw_version=printer.hardware_id,
        )
