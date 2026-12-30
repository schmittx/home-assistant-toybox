"""Support for Toybox binary sensor entities."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import override

from toybox_api import ToyBoxData as ToyboxData

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ToyboxEntity
from .const import DOMAIN
from .coordinator import ToyboxDataUpdateCoordinator


@dataclass(frozen=True, kw_only=True)
class ToyboxBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Class to describe a Toybox binary sensor entity."""

    entity_category: EntityCategory | None = None
    is_on: Callable[[ToyboxData], bool]


BINARY_SENSOR_DESCRIPTIONS: list[ToyboxBinarySensorEntityDescription] = [
    ToyboxBinarySensorEntityDescription(
        key="is_online",
        name="Online",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        is_on=lambda data: data.printer.is_online,
    ),
    ToyboxBinarySensorEntityDescription(
        key="is_printing",
        name="Printing",
        device_class=BinarySensorDeviceClass.RUNNING,
        icon="mdi:printer-3d-nozzle",
        is_on=lambda data: data.is_printing,
    ),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Toybox binary sensors."""
    coordinator: ToyboxDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id][
        "coordinator"
    ]

    async_add_entities(
        ToyboxBinarySensorEntity(coordinator, description)
        for description in BINARY_SENSOR_DESCRIPTIONS
    )


class ToyboxBinarySensorEntity(BinarySensorEntity, ToyboxEntity):
    """Representation of a Toybox binary sensor entity."""

    entity_description: ToyboxBinarySensorEntityDescription

    @property
    @override
    def is_on(self) -> bool:
        """Return the state of the binary sensor."""
        return self.entity_description.is_on(self.coordinator.data)
