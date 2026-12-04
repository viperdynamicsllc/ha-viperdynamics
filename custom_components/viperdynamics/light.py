"""Light entity: the Stargate P4Z chevron LEDs (on/off, color, brightness)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import ATTR_BRIGHTNESS, ATTR_RGB_COLOR, ColorMode, LightEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import ViperConfigEntry, ViperCoordinator
from .entity import ViperEntity

PARALLEL_UPDATES = 1

CHEVRONS_OFF = 0
CHEVRONS_FOLLOW_GATE = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ViperConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    if "chevrons" in coordinator.capabilities:
        async_add_entities([ViperChevronLight(coordinator)])


class ViperChevronLight(ViperEntity, LightEntity):
    """On/off is the chevron mode (off vs. on); brightness is the manual level.

    The "Chevron mode" select picks between following the gate and always on;
    turning this light on restores whichever of those was last in use.
    """

    _attr_color_mode = ColorMode.RGB
    _attr_supported_color_modes = {ColorMode.RGB}

    def __init__(self, coordinator: ViperCoordinator) -> None:
        super().__init__(coordinator, "chevrons")
        self._last_on_mode = CHEVRONS_FOLLOW_GATE
        self._remember_mode()

    def _remember_mode(self) -> None:
        mode = self.coordinator.data.get("chevron_mode") if self.coordinator.data else None
        if isinstance(mode, int) and mode != CHEVRONS_OFF:
            self._last_on_mode = mode

    @callback
    def _handle_coordinator_update(self) -> None:
        self._remember_mode()
        super()._handle_coordinator_update()

    @property
    def is_on(self) -> bool | None:
        mode = self.coordinator.data.get("chevron_mode")
        return None if mode is None else mode != CHEVRONS_OFF

    @property
    def brightness(self) -> int | None:
        pct = self.coordinator.data.get("chevron_brightness")
        return None if pct is None else round(pct * 255 / 100)

    @property
    def rgb_color(self) -> tuple[int, int, int] | None:
        rgb = self.coordinator.data.get("chevron_color")
        if isinstance(rgb, list) and len(rgb) == 3:
            return (rgb[0], rgb[1], rgb[2])
        return None

    async def async_turn_on(self, **kwargs: Any) -> None:
        values: dict[str, Any] = {}
        if not self.is_on:
            values["chevron_mode"] = self._last_on_mode
        if ATTR_RGB_COLOR in kwargs:
            values["chevron_color"] = list(kwargs[ATTR_RGB_COLOR])
        if ATTR_BRIGHTNESS in kwargs:
            values["chevron_brightness"] = max(1, round(kwargs[ATTR_BRIGHTNESS] * 100 / 255))
        if values:
            await self.coordinator.async_control(**values)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_control(chevron_mode=CHEVRONS_OFF)
