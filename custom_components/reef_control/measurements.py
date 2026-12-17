"""Per-aquarium journal for manually measured water parameters."""
from __future__ import annotations

import asyncio
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from math import isfinite
from uuid import uuid4

from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ
from homeassistant.components.http import HomeAssistantView, KEY_HASS
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, MANUAL_MEASUREMENTS


def journal_store(hass, entry_id):
    return Store(hass, 1, f"{DOMAIN}.measurements.{entry_id}")


def stamp(raw):
    when = dt_util.parse_datetime(str(raw))
    if not when or when.tzinfo is None or when > dt_util.utcnow() + timedelta(seconds=30):
        raise ValueError("Bitte Datum und Uhrzeit prüfen.")
    return when.astimezone(timezone.utc).isoformat(timespec="microseconds")


def number(key, raw):
    spec = MANUAL_MEASUREMENTS[key]
    try:
        value = float(str(raw).replace(",", "."))
    except (ValueError, TypeError):
        raise ValueError("Bitte einen Zahlenwert eingeben.") from None
    if not isfinite(value) or not spec["min"] <= value <= spec["max"]:
        raise ValueError(f'Erlaubter Bereich {spec["min"]} bis {spec["max"]}')
    return value


def old_row(key, state):
    if state is None or not state.attributes.get("manual_measurement"):
        return None
    try:
        return dict(id=uuid4().hex, at=stamp(state.attributes["last_measurement"]),
                    value=number(key, state.state), method="", note="")
    except (KeyError, ValueError, TypeError, OverflowError):
        return None


class Journal:
    def __init__(self, hass, entry_id):
        self.hass = hass
        self.store = journal_store(hass, entry_id)
        self.lock = asyncio.Lock()
        self.entities = {}
        self.data = {}

    async def load(self):
        self.data = await self.store.async_load() or {}

    async def attach(self, entity, previous):
        key = entity._key
        async with self.lock:
            if key not in self.data:
                item = old_row(key, previous)
                data = dict(self.data)
                data[key] = dict(rows=[item] if item else [], limits=None,
                                 before=dt_util.utcnow().isoformat(), revision=0)
                await self.store.async_save(data)
                self.data = data
            self.entities[key] = entity
            entity.sync_journal(self.data[key])

    def doses(self):
        return self.data.get("_doses", {"products": [], "rows": [], "revision": 0})

    def dose_summary(self):
        book = self.doses()
        today = dt_util.now().date().isoformat()
        done = {r["product"] for r in book["rows"] if r["day"] == today}
        return {"dose_revision": book["revision"], "dose_day": today,
                "dose_missing": [p["name"] for p in book["products"]
                                 if p["daily"] and p["id"] not in done]}

    async def doselog(self, payload):
        async with self.lock:
            book = deepcopy(self.doses())
            op = payload.get("op")
            if op == "read":
                return book
            if payload.get("revision") != book["revision"]:
                raise ValueError("Protokoll geändert. Bitte neu öffnen und Einträge prüfen.")
            products, rows = book["products"], book["rows"]
            item_id = payload.get("id")
            def find(items, target):
                item = next((p for p in items if p["id"] == target), None)
                if item is None:
                    raise ValueError("Eintrag nicht mehr vorhanden.")
                return item

            def amount():
                try:
                    value = float(str(payload.get("amount")).replace(",", "."))
                except ValueError:
                    raise ValueError("Menge in ml eingeben.") from None
                if not isfinite(value) or value <= 0 or round(value, 4) != value or value > 1000000:
                    raise ValueError("Positive Menge in ml mit maximal 4 Nachkommastellen eingeben.")
                return value

            if op == "product":
                name = payload.get("name")
                key = payload.get("key", "")
                if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60:
                    raise ValueError("Bitte einen Namen eingeben.")
                if key and key not in MANUAL_MEASUREMENTS:
                    raise ValueError("Unbekannter Messwert.")
                if any(p["id"] != item_id and p["name"].casefold() == name.strip().casefold() for p in products):
                    raise ValueError("Präparat bereits vorhanden.")
                if item_id:
                    product = find(products, item_id)
                else:
                    product = {"id": uuid4().hex}
                    products.append(product)
                product.update(name=name.strip(), amount=amount(), key=key,
                               daily=payload.get("daily") is True)
            elif op == "remove":
                products.remove(find(products, item_id))
            elif op == "delete":
                rows.remove(find(rows, item_id))
            elif op in ("add", "edit"):
                if op == "edit":
                    row = find(rows, item_id)
                else:
                    p = find(products, payload.get("product"))
                    row = dict(product=p["id"], name=p["name"], key=p["key"], id=uuid4().hex)
                at = stamp(payload.get("at"))
                if datetime.fromisoformat(at) > dt_util.utcnow():
                    raise ValueError("Zeitpunkt liegt in der Zukunft.")
                day = dt_util.as_local(datetime.fromisoformat(at)).date().isoformat()
                previous = [r for r in rows if r["product"] == row["product"]
                            and r["day"] == day and r["id"] != row["id"]]
                if previous and payload.get("confirm_day") != day:
                    return {"duplicate": previous, "day": day}
                row.update(at=at, day=day, amount=amount())
                if op == "add":
                    rows.append(row)
                rows.sort(key=lambda r: r["at"])
            else:
                raise ValueError("Unbekannte Aktion.")
            book["revision"] += 1
            data = {**self.data, "_doses": book}
            await self.store.async_save(data)
            self.data = data
            for entity in self.entities.values():
                entity.async_write_ha_state()
            return book

    def legacy(self, key, entity_id, before):
        from homeassistant.components.recorder.history import get_significant_states
        states = get_significant_states(
            self.hass, datetime(1970, 1, 1, tzinfo=timezone.utc),
            datetime.fromisoformat(before), [entity_id], significant_changes_only=False,
            include_start_time_state=False,
        )
        return [r for s in states.get(entity_id, []) if (r := old_row(key, s))]

    async def change(self, key, payload, internal=False):
        async with self.lock:
            book = deepcopy(self.data[key])
            if not internal and payload.get("revision") != book["revision"]:
                raise ValueError("Daten geändert. Bitte neu öffnen.")
            rows = book["rows"]
            op = payload.get("op")
            if op in ("edit", "delete"):
                row = next((r for r in rows if r["id"] == payload.get("id")), None)
                if row is None:
                    raise ValueError("Messung nicht mehr vorhanden.")
                if op == "delete":
                    rows.remove(row)
            if op in ("add", "edit"):
                if op == "add":
                    row = {"id": uuid4().hex}
                    rows.append(row)
                row.update(value=number(key, payload.get("value")), at=stamp(payload.get("at")))
                for field, size in (("method", 80), ("note", 500)):
                    text = payload.get(field, "")
                    if not isinstance(text, str) or len(text) > size:
                        raise ValueError("Text zu lang.")
                    row[field] = text.strip()
            elif op == "limits":
                limits = payload.get("limits")
                if limits is not None:
                    if not isinstance(limits, list) or len(limits) != 4:
                        raise ValueError("Vier Grenzwerte erforderlich.")
                    limits = [number(key, v) for v in limits]
                    if limits != sorted(limits) or limits[1] >= limits[2]:
                        raise ValueError("Grenzen bitte aufsteigend eingeben.")
                book["limits"] = limits
            elif op == "import":
                if book.get("imported"):
                    raise ValueError("Verlauf bereits übernommen.")
                if "recorder" not in self.hass.config.components:
                    raise ValueError("Recorder ist deaktiviert.")
                from homeassistant.components.recorder import get_instance
                prior = await get_instance(self.hass).async_add_executor_job(
                    self.legacy, key, self.entities[key].entity_id, book["before"])
                known = {r["at"] for r in rows}
                for item in prior:
                    if item["at"] not in known:
                        rows.append(item)
                        known.add(item["at"])
                if len(rows) == len(self.data[key]["rows"]):
                    raise ValueError("Keine weiteren gespeicherten Messungen gefunden.")
                book["imported"] = True
            elif op != "delete":
                raise ValueError("Unbekannte Aktion.")
            rows.sort(key=lambda r: r["at"])
            book["revision"] += 1
            data = {**self.data, key: book}
            await self.store.async_save(data)
            self.data = data
            entity = self.entities.get(key)
            if entity:
                entity.sync_journal(book)
                entity.async_write_ha_state()
            return book


class MeasurementsView(HomeAssistantView):
    url = "/api/reef_control/measurements/{entity_id}"
    name = "api:reef_control:measurements"
    requires_auth = True

    async def post(self, request, entity_id):
        hass = request.app[KEY_HASS]
        user = request["hass_user"]
        payload = await request.json()
        if not isinstance(payload, dict):
            return self.json_message("Ungültige Eingabe", 400)
        read = payload.get("op") == "read"
        if not user.permissions.check_entity(entity_id, POLICY_READ) or (
            not read and not user.permissions.check_entity(entity_id, POLICY_CONTROL)
        ):
            return self.json_message("Keine Berechtigung", 403)
        for runtime in hass.data.get(DOMAIN, {}).values():
            journal = runtime.get("journal") if isinstance(runtime, dict) else None
            if journal:
                for key, entity in journal.entities.items():
                    if entity.entity_id == entity_id:
                        try:
                            if payload.get("scope") == "doses":
                                return self.json(await journal.doselog(payload))
                            book = journal.data[key] if read else await journal.change(key, payload)
                            return self.json(book)
                        except (TypeError, ValueError, OverflowError) as exc:
                            return self.json_message(str(exc), 400)
        return self.json_message("Messwert nicht verfügbar", 404)
