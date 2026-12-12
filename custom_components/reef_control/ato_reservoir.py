"""Passive per-aquarium ATO reservoir estimate from a daily volume meter."""
from __future__ import annotations

from datetime import date
from math import isfinite

from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect, async_dispatcher_send
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_RESERVOIR_CAPACITY,
    CONF_RESERVOIR_SOURCE,
    CONF_RESERVOIR_WARNING,
    DEFAULT_RESERVOIR_CAPACITY,
    DEFAULT_RESERVOIR_WARNING,
    DOMAIN,
    VERSION,
    get_aquarium_name,
)


def reservoir_store(hass, entry_id):
    return Store(hass, 1, f"{DOMAIN}_ato_reservoir_{entry_id}", atomic_writes=True)


def meter_unit(state):
    """Return a multiplier to millilitres, rejecting rates, counts and percentages."""
    unit = str(state.attributes.get("unit_of_measurement", "")).strip().lower()
    return {"l": 1000, "ml": 1}.get(unit)


def _sample(state):
    if state is None or state.attributes.get("restored"):
        return None
    scale = meter_unit(state)
    if not scale or state.attributes.get("ato_reservoir_id"):
        return None
    try:
        volume = float(state.state) * scale
    except (TypeError, ValueError):
        return None
    if not isfinite(volume) or volume < 0:
        return None
    return dt_util.as_local(state.last_updated).date(), round(volume)


class AtoReservoir:
    """Keep the meter baseline and estimated stock in one atomic snapshot."""

    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        self.source = entry.options[CONF_RESERVOIR_SOURCE]
        self.capacity = entry.options.get(CONF_RESERVOIR_CAPACITY, DEFAULT_RESERVOIR_CAPACITY)
        self.warning = entry.options.get(CONF_RESERVOIR_WARNING, DEFAULT_RESERVOIR_WARNING)
        self.signal = f"{DOMAIN}_ato_reservoir_{entry.entry_id}"
        self._store = reservoir_store(hass, entry.entry_id)
        self._unsub = None
        self._seen_at = None
        self.online = False
        self._stock = None
        self._day = None
        self._total = 0
        self._history = []
        self._complete = False
        self._check = False

    def _snapshot(self):
        return {
            "source": self.source,
            "remaining_ml": self._stock,
            "date": self._day.isoformat() if self._day else None,
            "total_ml": self._total,
            "history_ml": list(self._history),
            "complete": self._complete,
            "check_level": self._check,
        }

    async def async_start(self):
        saved = await self._store.async_load() or {}
        if saved.get("source") == self.source and saved.get("date"):
            self._day = date.fromisoformat(saved["date"])
            self._total = saved["total_ml"]
            self._history = saved.get("history_ml", [])[-7:]
            self._complete = saved.get("complete", False)
            self._check = saved.get("check_level", False)
            if (stock := saved.get("remaining_ml")) is not None:
                self._stock = min(round(self.capacity * 1000), max(0, stock))

        self._unsub = async_track_state_change_event(
            self.hass, [self.source], self._on_change
        )
        self._read(self.hass.states.get(self.source))
        if self._snapshot() != saved:
            self._store.async_delay_save(self._snapshot, 3)

    @callback
    def _on_change(self, event):
        if self._unsub is None:
            return
        old = self._snapshot()
        online = self.online
        self._read(event.data.get("new_state"))
        changed = old != self._snapshot()
        if changed:
            self._store.async_delay_save(self._snapshot, 3)
        if changed or online != self.online:
            async_dispatcher_send(self.hass, self.signal)

    def _read(self, state):
        """Apply each meter increment once, even across a reload or a refill."""
        if state is not None:
            if self._seen_at and state.last_updated < self._seen_at:
                return
            self._seen_at = state.last_updated
        sample = _sample(state)
        self.online = sample is not None
        if sample is None:
            return
        day, total = sample
        if self._day is None:
            # First reading is a baseline. No historical debit on installation.
            self._day, self._total = day, total
            return
        if day < self._day:
            return
        if day == self._day:
            delta = max(0, total - self._total)
            if total < self._total:
                # A mid-day counter reset or recalibration cannot refill the tank.
                self._complete = False
                self._check = True
                self._history.clear()
        else:
            # The first valid new-day total may already include a pump run.
            # ESPHome can briefly re-publish yesterday's value before its reset.
            local = dt_util.as_local(state.last_updated)
            if (local.hour == 0 and local.minute == 0 and local.second < 15
                    and total == self._total and total > 0):
                return
            if (day - self._day).days > 1:
                self._check = True
                self._history.clear()
            elif self._complete:
                self._history = (self._history + [self._total])[-7:]
            self._complete = True
            delta = total
        self._day, self._total = day, total
        if self._stock is not None:
            self._stock = max(0, self._stock - delta)

    async def async_set_level(self, litres):
        """Set the actual total and anchor it to the latest daily reading."""
        if not isfinite(litres) or not 0 <= litres <= self.capacity:
            raise HomeAssistantError(f"Bitte einen Wert von 0 bis {self.capacity:g} L eingeben.")
        state = self.hass.states.get(self.source)
        if _sample(state) is None:
            raise HomeAssistantError("Der ATO-Tageszähler ist nicht verfügbar.")
        self._read(state)
        self._stock = round(litres * 1000)
        self._check = False
        async_dispatcher_send(self.hass, self.signal)
        await self._store.async_save(self._snapshot())

    @callback
    def async_detach(self):
        """Remove the listener on unload, including a failed platform setup."""
        if self._unsub:
            self._unsub()
            self._unsub = None

    async def async_stop(self):
        self.async_detach()
        self._read(self.hass.states.get(self.source))
        await self._store.async_save(self._snapshot())

    @property
    def remaining(self):
        return self._stock / 1000 if self._stock is not None else None

    @property
    def percent(self):
        if self._stock is None:
            return None
        return round(self._stock / (10 * self.capacity), 1)

    @property
    def low(self):
        if self._stock is None:
            return None
        return self._stock < round(self.warning * 1000)

    @property
    def days(self):
        if self._stock is None or self._check or not self.online:
            return None
        total = sum(self._history)
        if not self._history or total <= 0:
            return None
        return round(self._stock * len(self._history) / total, 4)

    @property
    def details(self):
        return {
            "source_entity": self.source,
            "source_available": self.online,
            "check_level": self._check,
            "capacity_l": self.capacity,
            "warning_l": self.warning,
            "remaining_l": self.remaining,
            "remaining_percent": self.percent,
            "remaining_days": self.days,
            "history_days": len(self._history),
            "average_l_day": (
                sum(self._history) / len(self._history) / 1000
                if self._history else None
            ),
            "low": self.low,
        }


class ReservoirEntity(Entity):
    """Keep all displays and controls synchronized without polling."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, tank, key):
        self.tank = tank
        self.key = key
        self._attr_translation_key = f"ato_reservoir_{key}"
        self._attr_unique_id = f"{tank.entry.entry_id}_{self._attr_translation_key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, tank.entry.entry_id)},
            name=get_aquarium_name(tank.entry),
            manufacturer="Reef Control",
            model="Reef Aquarium",
            sw_version=VERSION,
        )

    @property
    def extra_state_attributes(self):
        return {"ato_reservoir_id": self.tank.entry.entry_id, "reservoir_role": self.key}

    @property
    def available(self):
        # Keep the last estimate and warning during outages. Never simulate zero.
        return self.key not in ("full", "level") or self.tank.online

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(self.hass, self.tank.signal, self.async_write_ha_state)
        )
