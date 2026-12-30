"""Support for Toybox sensor entities."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, override

from toybox_api import ToyBoxData as ToyboxData

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ToyboxEntity
from .const import DOMAIN
from .coordinator import ToyboxDataUpdateCoordinator


@dataclass(frozen=True)
class ToyboxSensorEntityDescription(SensorEntityDescription):
    """Describes a Toybox sensor entity."""

    native_value: Callable[[ToyboxData], Any] = lambda data: data
    extra_state_attributes: Callable[[ToyboxData], dict[str, Any]] | None = None
    translation_key: str | None = "all"


SENSOR_DESCRIPTIONS: list[ToyboxSensorEntityDescription] = [
    ToyboxSensorEntityDescription(
        key="print_status",
        name="Print Status",
        icon="mdi:printer-3d",
        device_class=SensorDeviceClass.ENUM,
        options=[
            "idle",
            "printing",
            "heating",
            "paused",
            "cancelling",
            "completed",
            "cancelled",
            "error",
            "unknown",
        ],
        native_value=lambda data: data.print_state.value,
        extra_state_attributes=lambda data: {
            "raw_state": data.current_request.state.value
            if data.current_request
            else None,
            "ui_state": data.printer.ui_state,
        },
    ),
    ToyboxSensorEntityDescription(
        key="current_print_name",
        name="Current Print",
        icon="mdi:cube-outline",
        native_value=lambda data: (
            data.current_request.print_name
            if data.current_request and data.current_request.is_active
            else None
        ),
    ),
    ToyboxSensorEntityDescription(
        key="print_progress",
        name="Print Progress",
        icon="mdi:progress-check",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_value=lambda data: (
            data.current_request.progress_percent
            if data.current_request and data.current_request.is_active
            else None
        ),
    ),
    ToyboxSensorEntityDescription(
        key="time_remaining",
        name="Time Remaining",
        icon="mdi:timer-sand",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        native_value=lambda data: (
            data.current_request.remaining_seconds
            if data.current_request and data.current_request.is_active
            else None
        ),
    ),
    ToyboxSensorEntityDescription(
        key="time_elapsed",
        name="Time Elapsed",
        icon="mdi:timer-outline",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        native_value=lambda data: (
            data.current_request.elapsed_seconds
            if data.current_request and data.current_request.is_active
            else None
        ),
    ),
    ToyboxSensorEntityDescription(
        key="last_print_name",
        name="Last Print",
        icon="mdi:cube-send",
        native_value=lambda data: (
            data.last_completed_request.print_name
            if data.last_completed_request
            else None
        ),
        extra_state_attributes=lambda data: (
            {
                "status": data.last_completed_request.simplified_state.value,
                "end_reason": data.last_completed_request.end_reason,
                "completed_at": (
                    data.last_completed_request.print_completion_time.isoformat()
                    if data.last_completed_request
                    and data.last_completed_request.print_completion_time
                    else None
                ),
            }
            if data.last_completed_request
            else {}
        ),
    ),
    ToyboxSensorEntityDescription(
        key="last_print_status",
        name="Last Print Status",
        icon="mdi:check-circle-outline",
        device_class=SensorDeviceClass.ENUM,
        options=["completed", "cancelled", "error", "unknown"],
        native_value=lambda data: (
            data.last_completed_request.simplified_state.value
            if data.last_completed_request
            else None
        ),
    ),
    ToyboxSensorEntityDescription(
        key="printer_model",
        name="Printer Model",
        icon="mdi:printer-3d-nozzle-heat-outline",
        native_value=lambda data: data.printer.model,
        extra_state_attributes=lambda data: {
            "hardware_id": data.printer.hardware_id,
            "firmware": data.printer.firmware_version,
            "extruder": data.printer.extruder,
            "z_beam": data.printer.z_beam,
        },
    ),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Toybox sensors."""
    coordinator: ToyboxDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id][
        "coordinator"
    ]

    async_add_entities(
        ToyboxSensorEntity(coordinator, description)
        for description in SENSOR_DESCRIPTIONS
    )


class ToyboxSensorEntity(SensorEntity, ToyboxEntity):
    """Representation of a Toybox sensor entity."""

    entity_description: ToyboxSensorEntityDescription

    @property
    @override
    def native_value(self) -> Any:
        """Return the sensor value."""
        return self.entity_description.native_value(self.coordinator.data)

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes."""
        if self.entity_description.extra_state_attributes:
            return self.entity_description.extra_state_attributes(self.coordinator.data)
        return {}
