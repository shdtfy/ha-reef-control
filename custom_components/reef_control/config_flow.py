"""Config flow for Reef Control."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

from .ato_reservoir import meter_unit
from .const import *


class ReefControlConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        if user_input is not None:
            aquarium_name = user_input[CONF_AQUARIUM_NAME].strip()
            await self.async_set_unique_id(aquarium_name.lower())
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=aquarium_name, data=user_input)

        schema = vol.Schema(
            {
                vol.Required(CONF_AQUARIUM_NAME, default=DEFAULT_AQUARIUM_NAME): str,
                vol.Required(CONF_VOLUME): vol.All(vol.Coerce(float), vol.Range(min=1)),
                vol.Optional(CONF_TANK_TYPE, default="mixed_reef"): vol.In(
                    {
                        "mixed_reef": "Mixed Reef",
                        "sps": "SPS Reef",
                        "lps": "LPS Reef",
                        "soft_coral": "Soft Coral Reef",
                        "fish_only": "Fish Only",
                        "other": "Other",
                    }
                ),
                vol.Optional(CONF_SUPPLY_SYSTEM, default="none"): vol.In(
                    {
                        "none": "None / Other",
                        "fauna_marin_balling_light": "Fauna Marin Balling Light",
                        "ati_essentials": "ATI Essentials",
                        "oceamo_duo": "Oceamo DUO",
                        "triton": "Triton Method",
                        "calcium_reactor": "Calcium Reactor",
                        "other": "Other",
                    }
                ),
                vol.Optional(CONF_REEF_METHOD, default="none"): vol.In(
                    {
                        "none": "None",
                        "berlin": "Berlin Method",
                        "triton": "Triton Method",
                        "dsr": "DSR",
                        "other": "Other",
                    }
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return ReefControlOptionsFlow(config_entry)


class ReefControlOptionsFlow(config_entries.OptionsFlow):
    """Options flow with in-flow navigation and one final save/reload."""

    def __init__(self, config_entry):
        self._config_entry = config_entry
        self._pending_options = dict(config_entry.options)
        self._uvc_maintenance_target = None
        sync_legacy_entity_options(self._pending_options)
        self._pending_profile = {
            CONF_AQUARIUM_NAME: get_profile_value(
                config_entry, CONF_AQUARIUM_NAME, DEFAULT_AQUARIUM_NAME
            ),
            CONF_VOLUME: get_profile_value(config_entry, CONF_VOLUME, 1.0),
            CONF_TANK_TYPE: get_profile_value(
                config_entry, CONF_TANK_TYPE, DEFAULT_TANK_TYPE
            ),
            CONF_SUPPLY_SYSTEM: get_profile_value(
                config_entry, CONF_SUPPLY_SYSTEM, DEFAULT_SUPPLY_SYSTEM
            ),
            CONF_REEF_METHOD: get_profile_value(
                config_entry, CONF_REEF_METHOD, DEFAULT_REEF_METHOD
            ),
        }

    @property
    def _options(self):
        return self._pending_options

    def _profile(self, key, default=None):
        return self._pending_profile.get(key, default)

    def _recommended_module_names(self):
        reactor_configured = bool(
            get_entity_list(self._options, CONF_CALCIUM_REACTOR_ENTITIES)
            or self._options.get(CONF_CALCIUM_REACTOR_PH_ENTITY)
            or self._options.get(CONF_CALCIUM_REACTOR_CO2_ENTITY)
            or self._options.get(
                CONF_CALCIUM_REACTOR_MODULE_ENABLED,
                DEFAULT_CALCIUM_REACTOR_MODULE_ENABLED,
            )
        )
        return recommended_modules(
            self._profile(CONF_REEF_METHOD, DEFAULT_REEF_METHOD),
            self._profile(CONF_SUPPLY_SYSTEM, DEFAULT_SUPPLY_SYSTEM),
            reactor_configured,
        )

    def _suggested(self, key, default=None):
        return {"suggested_value": self._options.get(key, default)}

    def _number(self, key, default, minimum, maximum, step, unit=None):
        config = {
            "min": minimum,
            "max": maximum,
            "step": step,
            "mode": selector.NumberSelectorMode.BOX,
        }
        if unit is not None:
            config["unit_of_measurement"] = unit
        return (
            vol.Optional(key, description=self._suggested(key, default)),
            selector.NumberSelector(selector.NumberSelectorConfig(**config)),
        )

    def _apply(self, changes, remove_keys=()):
        for key in remove_keys:
            self._pending_options.pop(key, None)
        self._pending_options.update(changes)

    async def _apply_and_return(self, changes, parent="init", remove_keys=()):
        self._apply(changes, remove_keys)
        return await getattr(self, f"async_step_{parent}")()

    async def async_step_init(self, user_input=None) -> FlowResult:
        return self.async_show_menu(
            step_id="init",
            menu_options=[
                "aquarium_profile",
                "system_modules",
                "entities",
                "water_values",
                "limits",
                "operating_modes",
                "temperature_control",
                "ato_control",
                "ato_reservoir",
                "uvc_control",
                "uvc_maintenance",
                "equipment_control",
                "safety_control",
                "reef_icp",
                "finish",
            ],
        )

    async def async_step_finish(self, user_input=None) -> FlowResult:
        data = sync_legacy_entity_options(dict(self._pending_options))
        data.update(self._pending_profile)

        # The config-entry ID / unique ID deliberately stays unchanged. The
        # update listener consumes this one-shot marker, synchronizes the visible
        # config-entry title and then reloads exactly once.
        data[CONF_PROFILE_TITLE_SYNC_PENDING] = True
        return self.async_create_entry(title="", data=data)

    async def async_step_back_to_main(self, user_input=None) -> FlowResult:
        return await self.async_step_init()

    async def async_step_aquarium_profile(self, user_input=None) -> FlowResult:
        errors = {}
        if user_input is not None:
            name = str(user_input.get(CONF_AQUARIUM_NAME, "")).strip()
            try:
                volume = float(user_input.get(CONF_VOLUME, 0))
            except (TypeError, ValueError):
                volume = 0

            if not name:
                errors["base"] = "invalid_aquarium_name"
            elif volume < 1:
                errors["base"] = "invalid_volume"
            else:
                self._pending_profile.update(
                    {
                        CONF_AQUARIUM_NAME: name,
                        CONF_VOLUME: volume,
                        CONF_TANK_TYPE: user_input.get(
                            CONF_TANK_TYPE, DEFAULT_TANK_TYPE
                        ),
                        CONF_SUPPLY_SYSTEM: user_input.get(
                            CONF_SUPPLY_SYSTEM, DEFAULT_SUPPLY_SYSTEM
                        ),
                        CONF_REEF_METHOD: user_input.get(
                            CONF_REEF_METHOD, DEFAULT_REEF_METHOD
                        ),
                    }
                )
                return await self.async_step_init()

        fields = {
            vol.Required(
                CONF_AQUARIUM_NAME,
                description={
                    "suggested_value": self._profile(
                        CONF_AQUARIUM_NAME, DEFAULT_AQUARIUM_NAME
                    )
                },
            ): str,
            vol.Required(
                CONF_VOLUME,
                description={"suggested_value": self._profile(CONF_VOLUME, 1.0)},
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1,
                    max=100000,
                    step=1,
                    mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="L",
                )
            ),
            vol.Required(
                CONF_TANK_TYPE,
                default=self._profile(CONF_TANK_TYPE, DEFAULT_TANK_TYPE),
            ): vol.In(
                {
                    "mixed_reef": "Mixed Reef",
                    "sps": "SPS Reef",
                    "lps": "LPS Reef",
                    "soft_coral": "Soft Coral Reef",
                    "fish_only": "Fish Only",
                    "other": "Other",
                }
            ),
            vol.Required(
                CONF_SUPPLY_SYSTEM,
                default=self._profile(
                    CONF_SUPPLY_SYSTEM, DEFAULT_SUPPLY_SYSTEM
                ),
            ): vol.In(
                {
                    "none": "None / Other",
                    "fauna_marin_balling_light": "Fauna Marin Balling Light",
                    "ati_essentials": "ATI Essentials",
                    "oceamo_duo": "Oceamo DUO",
                    "triton": "Triton Method",
                    "calcium_reactor": "Calcium Reactor",
                    "other": "Other",
                }
            ),
            vol.Required(
                CONF_REEF_METHOD,
                default=self._profile(CONF_REEF_METHOD, DEFAULT_REEF_METHOD),
            ): vol.In(
                {
                    "none": "None",
                    "berlin": "Berlin Method",
                    "triton": "Triton Method",
                    "dsr": "DSR",
                    "other": "Other",
                }
            ),
        }
        return self.async_show_form(
            step_id="aquarium_profile",
            data_schema=vol.Schema(fields),
            errors=errors,
        )

    async def async_step_entities(self, user_input=None) -> FlowResult:
        equipment_fields = (
            (CONF_SKIMMER_ENTITIES, CONF_SKIMMER_ENTITY, ["switch", "input_boolean"]),
            (CONF_RETURN_PUMP_ENTITIES, CONF_RETURN_PUMP_ENTITY, ["switch", "input_boolean"]),
            (CONF_FLOW_PUMP_ENTITIES, CONF_FLOW_PUMP_ENTITY, ["switch", "input_boolean"]),
            (CONF_UVC_ENTITIES, CONF_UVC_ENTITY, ["switch", "input_boolean"]),
            (CONF_LIGHT_ENTITIES, CONF_LIGHT_ENTITY, ["light", "switch", "input_boolean"]),
            (CONF_HEATER_ENTITIES, CONF_HEATER_ENTITY, ["switch", "input_boolean"]),
            (CONF_ATO_ENTITIES, CONF_ATO_ENTITY, ["switch", "input_boolean"]),
            (CONF_CALCIUM_REACTOR_ENTITIES, None, ["switch", "input_boolean"]),
            (CONF_LEAK_ENTITIES, CONF_LEAK_ENTITY, ["binary_sensor", "input_boolean"]),
        )

        if user_input is not None:
            changes = dict(user_input)
            for plural_key, _legacy_key, _domains in equipment_fields:
                changes[plural_key] = get_entity_list(changes, plural_key)
            self._apply(changes)
            sync_legacy_entity_options(self._pending_options)
            return await self.async_step_init()

        fields = {}
        for plural_key, legacy_key, domains in equipment_fields:
            current = get_entity_list(self._options, plural_key, legacy_key)
            fields[
                vol.Optional(
                    plural_key,
                    description={"suggested_value": current},
                )
            ] = selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=domains,
                    multiple=True,
                    reorder=True,
                )
            )

        return self.async_show_form(step_id="entities", data_schema=vol.Schema(fields))

    async def async_step_water_values(self, user_input=None) -> FlowResult:
        if user_input is not None:
            return await self._apply_and_return(user_input)

        fields = {}
        for key in (
            CONF_TEMPERATURE_ENTITY,
            CONF_PH_ENTITY,
            CONF_SALINITY_ENTITY,
            CONF_CONDUCTIVITY_ENTITY,
            CONF_REDOX_ENTITY,
        ):
            fields[vol.Optional(key, description=self._suggested(key))] = selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["sensor", "input_number"])
            )

        fields[
            vol.Optional(
                CONF_SALINITY_SOURCE,
                default=self._options.get(CONF_SALINITY_SOURCE, DEFAULT_SALINITY_SOURCE),
            )
        ] = selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    selector.SelectOptionDict(value="auto", label="Automatisch"),
                    selector.SelectOptionDict(value="direct", label="Direkter Salinitätssensor"),
                    selector.SelectOptionDict(value="calculated", label="Aus Leitfähigkeit + Temperatur berechnen"),
                ],
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        )
        fields[
            vol.Optional(CONF_WATER_LEVEL_ENTITY, description=self._suggested(CONF_WATER_LEVEL_ENTITY))
        ] = selector.EntitySelector(
            selector.EntitySelectorConfig(
                domain=["binary_sensor", "input_boolean", "sensor", "input_number"]
            )
        )
        return self.async_show_form(step_id="water_values", data_schema=vol.Schema(fields))

    async def async_step_temperature_control(self, user_input=None) -> FlowResult:
        if user_input is not None:
            return await self._apply_and_return(user_input)
        fields = {
            vol.Optional(
                CONF_TEMPERATURE_CONTROL_ENABLED,
                default=self._options.get(
                    CONF_TEMPERATURE_CONTROL_ENABLED, DEFAULT_TEMPERATURE_CONTROL_ENABLED
                ),
            ): bool
        }
        key, value = self._number(CONF_TEMPERATURE_TARGET, DEFAULT_TEMPERATURE_TARGET, 15, 35, 0.1, "°C")
        fields[key] = value
        key, value = self._number(CONF_TEMPERATURE_HYSTERESIS, DEFAULT_TEMPERATURE_HYSTERESIS, 0.1, 2.0, 0.1, "°C")
        fields[key] = value
        key, value = self._number(CONF_TEMPERATURE_MIN_ON_TIME, DEFAULT_TEMPERATURE_MIN_ON_TIME, 0, 30, 1, "min")
        fields[key] = value
        key, value = self._number(CONF_TEMPERATURE_MIN_OFF_TIME, DEFAULT_TEMPERATURE_MIN_OFF_TIME, 0, 30, 1, "min")
        fields[key] = value
        return self.async_show_form(step_id="temperature_control", data_schema=vol.Schema(fields))

    async def async_step_ato_reservoir(self, user_input=None) -> FlowResult:
        """Link a daily volume meter without changing automatic pump control."""
        errors = {}
        values = self._options if user_input is None else user_input
        source = values.get(CONF_RESERVOIR_SOURCE)
        capacity = values.get(CONF_RESERVOIR_CAPACITY, DEFAULT_RESERVOIR_CAPACITY)
        warning = values.get(CONF_RESERVOIR_WARNING, DEFAULT_RESERVOIR_WARNING)
        if user_input is not None:
            meter = self.hass.states.get(source) if source else None
            if source and (not 0 < warning < capacity):
                errors[CONF_RESERVOIR_WARNING] = "invalid_reservoir_warning"
            elif source and (
                meter is None or not meter_unit(meter)
                or meter.attributes.get("ato_reservoir_id")
            ):
                errors[CONF_RESERVOIR_SOURCE] = "invalid_reservoir_source"
            else:
                changes = {
                    CONF_RESERVOIR_CAPACITY: capacity,
                    CONF_RESERVOIR_WARNING: warning,
                }
                if source:
                    changes[CONF_RESERVOIR_SOURCE] = source
                return await self._apply_and_return(
                    changes, remove_keys=(CONF_RESERVOIR_SOURCE,)
                )

        fields = {
            vol.Optional(
                CONF_RESERVOIR_SOURCE, description={"suggested_value": source}
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")),
        }
        for key, value, minimum in (
            (CONF_RESERVOIR_CAPACITY, capacity, 0.2),
            (CONF_RESERVOIR_WARNING, warning, 0.1),
        ):
            fields[vol.Required(key, default=value)] = selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=minimum, max=10000, step=0.1,
                    unit_of_measurement="L", mode=selector.NumberSelectorMode.BOX,
                )
            )
        return self.async_show_form(
            step_id="ato_reservoir", data_schema=vol.Schema(fields), errors=errors,
        )

    async def async_step_ato_control(self, user_input=None) -> FlowResult:
        if user_input is not None:
            return await self._apply_and_return(user_input)
        fields = {
            vol.Optional(
                CONF_ATO_CONTROL_ENABLED,
                default=self._options.get(CONF_ATO_CONTROL_ENABLED, DEFAULT_ATO_CONTROL_ENABLED),
            ): bool,
            vol.Optional(
                CONF_ATO_LOW_STATE,
                default=self._options.get(CONF_ATO_LOW_STATE, DEFAULT_ATO_LOW_STATE),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        selector.SelectOptionDict(value="on", label="ON"),
                        selector.SelectOptionDict(value="off", label="OFF"),
                    ],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_WATER_LEVEL_MODE,
                default=self._options.get(CONF_WATER_LEVEL_MODE, DEFAULT_WATER_LEVEL_MODE),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        selector.SelectOptionDict(value="auto", label="Automatisch"),
                        selector.SelectOptionDict(value="binary", label="Digital / Schwimmerschalter"),
                        selector.SelectOptionDict(value="level_cm", label="Kontinuierlich in cm"),
                    ],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
        }
        key, value = self._number(CONF_ATO_CONFIRM_DELAY, DEFAULT_ATO_CONFIRM_DELAY, 0, 30, 1, "s")
        fields[key] = value
        key, value = self._number(CONF_ATO_MAX_RUNTIME, DEFAULT_ATO_MAX_RUNTIME, 5, 600, 1, "s")
        fields[key] = value
        key, value = self._number(CONF_ATO_COOLDOWN, DEFAULT_ATO_COOLDOWN, 0, 60, 1, "min")
        fields[key] = value
        key, value = self._number(CONF_WATER_LEVEL_LOW_CM, DEFAULT_WATER_LEVEL_LOW_CM, 0, 200, 0.1, "cm")
        fields[key] = value
        key, value = self._number(CONF_WATER_LEVEL_HIGH_CM, DEFAULT_WATER_LEVEL_HIGH_CM, 0, 200, 0.1, "cm")
        fields[key] = value
        return self.async_show_form(step_id="ato_control", data_schema=vol.Schema(fields))

    async def async_step_uvc_control(self, user_input=None) -> FlowResult:
        if user_input is not None:
            return await self._apply_and_return(user_input)
        mode_options = [
            selector.SelectOptionDict(value="continuous", label="Dauerbetrieb"),
            selector.SelectOptionDict(value="schedule", label="Zeitplan"),
            selector.SelectOptionDict(value="off", label="Aus"),
        ]
        fields = {
            vol.Optional(
                CONF_UVC_CONTROL_ENABLED,
                default=self._options.get(CONF_UVC_CONTROL_ENABLED, DEFAULT_UVC_CONTROL_ENABLED),
            ): bool,
            vol.Optional(
                CONF_UVC_MODE,
                default=self._options.get(CONF_UVC_MODE, DEFAULT_UVC_MODE),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=mode_options,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_UVC_START_TIME,
                default=self._options.get(CONF_UVC_START_TIME, DEFAULT_UVC_START_TIME),
            ): selector.TimeSelector(),
            vol.Optional(
                CONF_UVC_END_TIME,
                default=self._options.get(CONF_UVC_END_TIME, DEFAULT_UVC_END_TIME),
            ): selector.TimeSelector(),
        }
        return self.async_show_form(step_id="uvc_control", data_schema=vol.Schema(fields))

    async def async_step_uvc_maintenance(self, user_input=None) -> FlowResult:
        """Choose a UV-C device; maintenance settings are independent per device."""
        devices = get_entity_list(self._options, CONF_UVC_ENTITIES, CONF_UVC_ENTITY)
        if not devices:
            return self.async_show_form(
                step_id="uvc_maintenance_unavailable", data_schema=vol.Schema({})
            )
        if user_input is not None:
            target = user_input.get("uvc_lamp_target")
            if target in devices:
                self._uvc_maintenance_target = target
                return await self.async_step_uvc_maintenance_settings()
        if len(devices) == 1:
            self._uvc_maintenance_target = devices[0]
            return await self.async_step_uvc_maintenance_settings()
        choices = [
            selector.SelectOptionDict(
                value=entity_id,
                label=self.hass.states.get(entity_id).attributes.get("friendly_name", entity_id)
                if self.hass.states.get(entity_id) else entity_id,
            )
            for entity_id in devices
        ]
        return self.async_show_form(
            step_id="uvc_maintenance",
            data_schema=vol.Schema({
                vol.Required("uvc_lamp_target"):
                    selector.SelectSelector(selector.SelectSelectorConfig(
                        options=choices, mode=selector.SelectSelectorMode.DROPDOWN,
                    )),
            }),
        )

    async def async_step_uvc_maintenance_unavailable(self, user_input=None) -> FlowResult:
        if user_input is not None:
            return await self.async_step_init()
        return self.async_show_form(
            step_id="uvc_maintenance_unavailable", data_schema=vol.Schema({})
        )

    async def async_step_uvc_maintenance_settings(self, user_input=None) -> FlowResult:
        target = self._uvc_maintenance_target
        devices = get_entity_list(self._options, CONF_UVC_ENTITIES, CONF_UVC_ENTITY)
        if target not in devices:
            return await self.async_step_uvc_maintenance()
        mapping = dict(self._options.get(CONF_UVC_LAMP_MAINTENANCE, {}) or {})
        settings = dict(mapping.get(target, {}) or {})
        default_name = (self.hass.states.get(target).attributes.get("friendly_name", target)
                        if self.hass.states.get(target) else target)
        if user_input is not None:
            method = user_input.get(CONF_UVC_LAMP_METHOD, DEFAULT_UVC_LAMP_METHOD)
            interval = int(user_input.get(CONF_UVC_LAMP_INTERVAL, DEFAULT_UVC_LAMP_INTERVAL_HOURS))
            warning = int(user_input.get(CONF_UVC_LAMP_WARNING, DEFAULT_UVC_LAMP_WARNING_HOURS))
            if method not in ("hours", "days") or not (1 <= interval <= 100000) or not (0 <= warning < interval):
                errors = {"base": "invalid_maintenance_interval"}
            else:
                mapping[target] = {
                    "enabled": bool(user_input.get(CONF_UVC_LAMP_ENABLED, True)),
                    "method": method,
                    "interval": interval,
                    "warning": warning,
                    "name": str(user_input.get(CONF_UVC_LAMP_NAME) or default_name).strip()[:100],
                }
                self._apply({CONF_UVC_LAMP_MAINTENANCE: mapping})
                self._uvc_maintenance_target = None
                return await self.async_step_init()
        else:
            errors = {}
        methods = [
            selector.SelectOptionDict(value="hours", label="Betriebsstunden"),
            selector.SelectOptionDict(value="days", label="Kalendertage"),
        ]
        fields = {
            vol.Optional(CONF_UVC_LAMP_ENABLED, default=settings.get("enabled", True)): bool,
            vol.Optional(CONF_UVC_LAMP_NAME, description={"suggested_value": settings.get("name", default_name)}):
                selector.TextSelector(),
            vol.Optional(CONF_UVC_LAMP_METHOD, default=settings.get("method", DEFAULT_UVC_LAMP_METHOD)):
                selector.SelectSelector(selector.SelectSelectorConfig(
                    options=methods, mode=selector.SelectSelectorMode.DROPDOWN,
                )),
        }
        for key, default in (
            (CONF_UVC_LAMP_INTERVAL, settings.get("interval", DEFAULT_UVC_LAMP_INTERVAL_HOURS)),
            (CONF_UVC_LAMP_WARNING, settings.get("warning", DEFAULT_UVC_LAMP_WARNING_HOURS)),
        ):
            fkey, val = self._number(key, default, 0 if key == CONF_UVC_LAMP_WARNING else 1, 100000, 1)
            fields[fkey] = val
        return self.async_show_form(
            step_id="uvc_maintenance_settings", data_schema=vol.Schema(fields), errors=errors,
            description_placeholders={"device": target},
        )

    async def async_step_equipment_control(self, user_input=None) -> FlowResult:
        if user_input is not None:
            return await self._apply_and_return(user_input)
        fields = {
            vol.Optional(
                CONF_EQUIPMENT_CONTROL_ENABLED,
                default=self._options.get(
                    CONF_EQUIPMENT_CONTROL_ENABLED, DEFAULT_EQUIPMENT_CONTROL_ENABLED
                ),
            ): bool,
            vol.Optional(
                CONF_RETURN_MASTER_SKIMMER,
                default=self._options.get(CONF_RETURN_MASTER_SKIMMER, DEFAULT_RETURN_MASTER_SKIMMER),
            ): bool,
            vol.Optional(
                CONF_RETURN_MASTER_UVC,
                default=self._options.get(CONF_RETURN_MASTER_UVC, DEFAULT_RETURN_MASTER_UVC),
            ): bool,
            vol.Optional(
                CONF_RETURN_MASTER_ATO,
                default=self._options.get(CONF_RETURN_MASTER_ATO, DEFAULT_RETURN_MASTER_ATO),
            ): bool,
            vol.Optional(
                CONF_RETURN_MASTER_FLOW,
                default=self._options.get(CONF_RETURN_MASTER_FLOW, DEFAULT_RETURN_MASTER_FLOW),
            ): bool,
        }
        key, value = self._number(CONF_EQUIPMENT_SKIMMER_DELAY, DEFAULT_EQUIPMENT_SKIMMER_DELAY, 0, 30, 1, "min")
        fields[key] = value
        key, value = self._number(CONF_EQUIPMENT_UVC_DELAY, DEFAULT_EQUIPMENT_UVC_DELAY, 0, 30, 1, "min")
        fields[key] = value
        key, value = self._number(CONF_EQUIPMENT_FLOW_DELAY, DEFAULT_EQUIPMENT_FLOW_DELAY, 0, 30, 1, "min")
        fields[key] = value
        return self.async_show_form(step_id="equipment_control", data_schema=vol.Schema(fields))

    async def async_step_safety_control(self, user_input=None) -> FlowResult:
        if user_input is not None:
            return await self._apply_and_return(user_input)
        fields = {
            vol.Optional(
                CONF_SAFETY_CONTROL_ENABLED,
                default=self._options.get(CONF_SAFETY_CONTROL_ENABLED, DEFAULT_SAFETY_CONTROL_ENABLED),
            ): bool,
            vol.Optional(
                CONF_SAFETY_HEATER_HIGH_TEMP,
                default=self._options.get(CONF_SAFETY_HEATER_HIGH_TEMP, DEFAULT_SAFETY_HEATER_HIGH_TEMP),
            ): bool,
            vol.Optional(
                CONF_SAFETY_HEATER_SENSOR_FAIL,
                default=self._options.get(CONF_SAFETY_HEATER_SENSOR_FAIL, DEFAULT_SAFETY_HEATER_SENSOR_FAIL),
            ): bool,
            vol.Optional(
                CONF_LEAK_ACTIVE_STATE,
                default=self._options.get(CONF_LEAK_ACTIVE_STATE, DEFAULT_LEAK_ACTIVE_STATE),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        selector.SelectOptionDict(value="on", label="ON"),
                        selector.SelectOptionDict(value="off", label="OFF"),
                    ],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_SAFETY_LEAK_SHUTDOWN,
                default=self._options.get(CONF_SAFETY_LEAK_SHUTDOWN, DEFAULT_SAFETY_LEAK_SHUTDOWN),
            ): bool,
            vol.Optional(
                CONF_SAFETY_LEAK_RETURN_PUMP,
                default=self._options.get(CONF_SAFETY_LEAK_RETURN_PUMP, DEFAULT_SAFETY_LEAK_RETURN_PUMP),
            ): bool,
            vol.Optional(
                CONF_SAFETY_LEAK_SKIMMER,
                default=self._options.get(CONF_SAFETY_LEAK_SKIMMER, DEFAULT_SAFETY_LEAK_SKIMMER),
            ): bool,
            vol.Optional(
                CONF_SAFETY_LEAK_UVC,
                default=self._options.get(CONF_SAFETY_LEAK_UVC, DEFAULT_SAFETY_LEAK_UVC),
            ): bool,
            vol.Optional(
                CONF_SAFETY_LEAK_ATO,
                default=self._options.get(CONF_SAFETY_LEAK_ATO, DEFAULT_SAFETY_LEAK_ATO),
            ): bool,
            vol.Optional(
                CONF_SAFETY_LEAK_HEATER,
                default=self._options.get(CONF_SAFETY_LEAK_HEATER, DEFAULT_SAFETY_LEAK_HEATER),
            ): bool,
        }
        return self.async_show_form(step_id="safety_control", data_schema=vol.Schema(fields))

    async def async_step_system_modules(self, user_input=None) -> FlowResult:
        recommendations = set(self._recommended_module_names())
        menu_options = []

        if (
            "refugium" in recommendations
            or self._options.get(
                CONF_REFUGIUM_MODULE_ENABLED, DEFAULT_REFUGIUM_MODULE_ENABLED
            )
            or get_entity_list(self._options, CONF_REFUGIUM_LIGHT_ENTITIES)
            or get_entity_list(self._options, CONF_REFUGIUM_PUMP_ENTITIES)
        ):
            menu_options.append("refugium_module")

        if (
            "dosing" in recommendations
            or self._options.get(
                CONF_DOSING_MODULE_ENABLED, DEFAULT_DOSING_MODULE_ENABLED
            )
            or get_entity_list(self._options, CONF_DOSING_PUMP_ENTITIES)
            or get_entity_list(self._options, CONF_TRACE_DOSING_ENTITIES)
        ):
            menu_options.append("dosing_module")

        if (
            "calcium_reactor" in recommendations
            or self._options.get(
                CONF_CALCIUM_REACTOR_MODULE_ENABLED,
                DEFAULT_CALCIUM_REACTOR_MODULE_ENABLED,
            )
            or get_entity_list(self._options, CONF_CALCIUM_REACTOR_ENTITIES)
            or self._options.get(CONF_CALCIUM_REACTOR_PH_ENTITY)
            or self._options.get(CONF_CALCIUM_REACTOR_CO2_ENTITY)
        ):
            menu_options.append("calcium_reactor_module")

        if "reef_icp" in recommendations:
            menu_options.append("reef_icp")

        if not menu_options:
            return await self.async_step_system_modules_none()

        menu_options.append("back_to_main")
        return self.async_show_menu(
            step_id="system_modules",
            menu_options=menu_options,
        )

    async def async_step_system_modules_none(self, user_input=None) -> FlowResult:
        if user_input is not None:
            return await self.async_step_init()
        return self.async_show_form(
            step_id="system_modules_none",
            data_schema=vol.Schema({}),
        )

    async def async_step_refugium_module(self, user_input=None) -> FlowResult:
        if user_input is not None:
            changes = dict(user_input)
            changes[CONF_REFUGIUM_LIGHT_ENTITIES] = get_entity_list(
                changes, CONF_REFUGIUM_LIGHT_ENTITIES
            )
            changes[CONF_REFUGIUM_PUMP_ENTITIES] = get_entity_list(
                changes, CONF_REFUGIUM_PUMP_ENTITIES
            )
            self._apply(changes)
            return await self.async_step_system_modules()

        fields = {
            vol.Optional(
                CONF_REFUGIUM_MODULE_ENABLED,
                default=self._options.get(
                    CONF_REFUGIUM_MODULE_ENABLED,
                    DEFAULT_REFUGIUM_MODULE_ENABLED,
                ),
            ): bool,
            vol.Optional(
                CONF_REFUGIUM_LIGHT_ENTITIES,
                description={
                    "suggested_value": get_entity_list(
                        self._options, CONF_REFUGIUM_LIGHT_ENTITIES
                    )
                },
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["light", "switch", "input_boolean"],
                    multiple=True,
                    reorder=True,
                )
            ),
            vol.Optional(
                CONF_REFUGIUM_PUMP_ENTITIES,
                description={
                    "suggested_value": get_entity_list(
                        self._options, CONF_REFUGIUM_PUMP_ENTITIES
                    )
                },
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["switch", "input_boolean"],
                    multiple=True,
                    reorder=True,
                )
            ),
            vol.Optional(
                CONF_REFUGIUM_LIGHT_START,
                default=self._options.get(
                    CONF_REFUGIUM_LIGHT_START, DEFAULT_REFUGIUM_LIGHT_START
                ),
            ): selector.TimeSelector(),
            vol.Optional(
                CONF_REFUGIUM_LIGHT_END,
                default=self._options.get(
                    CONF_REFUGIUM_LIGHT_END, DEFAULT_REFUGIUM_LIGHT_END
                ),
            ): selector.TimeSelector(),
        }
        return self.async_show_form(
            step_id="refugium_module",
            data_schema=vol.Schema(fields),
        )

    async def async_step_dosing_module(self, user_input=None) -> FlowResult:
        if user_input is not None:
            changes = dict(user_input)
            changes[CONF_DOSING_PUMP_ENTITIES] = get_entity_list(
                changes, CONF_DOSING_PUMP_ENTITIES
            )
            changes[CONF_TRACE_DOSING_ENTITIES] = get_entity_list(
                changes, CONF_TRACE_DOSING_ENTITIES
            )
            self._apply(changes)
            return await self.async_step_system_modules()

        dosing_domains = [
            "switch",
            "number",
            "input_number",
            "button",
            "select",
            "input_boolean",
        ]
        fields = {
            vol.Optional(
                CONF_DOSING_MODULE_ENABLED,
                default=self._options.get(
                    CONF_DOSING_MODULE_ENABLED,
                    DEFAULT_DOSING_MODULE_ENABLED,
                ),
            ): bool,
            vol.Optional(
                CONF_DOSING_PUMP_ENTITIES,
                description={
                    "suggested_value": get_entity_list(
                        self._options, CONF_DOSING_PUMP_ENTITIES
                    )
                },
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=dosing_domains,
                    multiple=True,
                    reorder=True,
                )
            ),
            vol.Optional(
                CONF_TRACE_DOSING_ENTITIES,
                description={
                    "suggested_value": get_entity_list(
                        self._options, CONF_TRACE_DOSING_ENTITIES
                    )
                },
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=dosing_domains,
                    multiple=True,
                    reorder=True,
                )
            ),
        }
        return self.async_show_form(
            step_id="dosing_module",
            data_schema=vol.Schema(fields),
        )

    async def async_step_calcium_reactor_module(
        self, user_input=None
    ) -> FlowResult:
        if user_input is not None:
            changes = dict(user_input)
            components = get_entity_list(
                changes, CONF_CALCIUM_REACTOR_ENTITIES
            )
            co2_entity = changes.get(CONF_CALCIUM_REACTOR_CO2_ENTITY)
            if co2_entity and co2_entity not in components:
                components.append(co2_entity)
            changes[CONF_CALCIUM_REACTOR_ENTITIES] = components

            remove_keys = [
                key
                for key in (
                    CONF_CALCIUM_REACTOR_PH_ENTITY,
                    CONF_CALCIUM_REACTOR_CO2_ENTITY,
                )
                if not changes.get(key)
            ]
            self._apply(changes, remove_keys=remove_keys)
            return await self.async_step_system_modules()

        fields = {
            vol.Optional(
                CONF_CALCIUM_REACTOR_MODULE_ENABLED,
                default=self._options.get(
                    CONF_CALCIUM_REACTOR_MODULE_ENABLED,
                    DEFAULT_CALCIUM_REACTOR_MODULE_ENABLED,
                ),
            ): bool,
            vol.Optional(
                CONF_CALCIUM_REACTOR_ENTITIES,
                description={
                    "suggested_value": get_entity_list(
                        self._options, CONF_CALCIUM_REACTOR_ENTITIES
                    )
                },
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["switch", "input_boolean"],
                    multiple=True,
                    reorder=True,
                )
            ),
            vol.Optional(
                CONF_CALCIUM_REACTOR_PH_ENTITY,
                description=self._suggested(CONF_CALCIUM_REACTOR_PH_ENTITY),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["sensor", "input_number"]
                )
            ),
            vol.Optional(
                CONF_CALCIUM_REACTOR_CO2_ENTITY,
                description=self._suggested(CONF_CALCIUM_REACTOR_CO2_ENTITY),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["switch", "input_boolean"]
                )
            ),
        }
        return self.async_show_form(
            step_id="calcium_reactor_module",
            data_schema=vol.Schema(fields),
        )

    async def async_step_reef_icp(self, user_input=None) -> FlowResult:
        if user_input is not None:
            selected = user_input.get(CONF_REEF_ICP_ENTRY)
            if selected == "__none__" or not selected:
                return await self._apply_and_return({}, remove_keys=(CONF_REEF_ICP_ENTRY,))
            return await self._apply_and_return({CONF_REEF_ICP_ENTRY: selected})

        entries = self.hass.config_entries.async_entries(REEF_ICP_DOMAIN)
        options = [selector.SelectOptionDict(value="__none__", label="Keine Verknüpfung")]
        options.extend(
            selector.SelectOptionDict(
                value=e.entry_id,
                label=e.title or f"Reef ICP ({e.entry_id[:8]})",
            )
            for e in entries
        )
        current = self._options.get(CONF_REEF_ICP_ENTRY)
        if current and not any(e.entry_id == current for e in entries):
            current = "__none__"
        return self.async_show_form(
            step_id="reef_icp",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_REEF_ICP_ENTRY,
                        default=current or "__none__",
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=options,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
        )

    async def async_step_reef_icp_unavailable(self, user_input=None) -> FlowResult:
        if user_input is not None:
            return await self._apply_and_return({}, remove_keys=(CONF_REEF_ICP_ENTRY,))
        return self.async_show_form(step_id="reef_icp_unavailable", data_schema=vol.Schema({}))

    async def async_step_limits(self, user_input=None) -> FlowResult:
        return self.async_show_menu(
            step_id="limits",
            menu_options=[
                "temperature_limits",
                "ph_limits",
                "salinity_limits",
                "redox_limits",
                "back_to_main",
            ],
        )

    async def async_step_temperature_limits(self, user_input=None) -> FlowResult:
        definitions = [
            (CONF_TEMPERATURE_MIN, DEFAULT_TEMPERATURE_MIN, 0, 50, 0.1, "°C"),
            (CONF_TEMPERATURE_MAX, DEFAULT_TEMPERATURE_MAX, 0, 50, 0.1, "°C"),
            (CONF_TEMPERATURE_CRITICAL_MIN, DEFAULT_TEMPERATURE_CRITICAL_MIN, 0, 50, 0.1, "°C"),
            (CONF_TEMPERATURE_CRITICAL_MAX, DEFAULT_TEMPERATURE_CRITICAL_MAX, 0, 50, 0.1, "°C"),
        ]
        return await self._limits_form(
            "temperature_limits",
            user_input,
            definitions,
            (
                CONF_TEMPERATURE_CRITICAL_MIN,
                CONF_TEMPERATURE_MIN,
                CONF_TEMPERATURE_MAX,
                CONF_TEMPERATURE_CRITICAL_MAX,
            ),
            (
                DEFAULT_TEMPERATURE_CRITICAL_MIN,
                DEFAULT_TEMPERATURE_MIN,
                DEFAULT_TEMPERATURE_MAX,
                DEFAULT_TEMPERATURE_CRITICAL_MAX,
            ),
        )

    async def async_step_ph_limits(self, user_input=None) -> FlowResult:
        definitions = [
            (CONF_PH_MIN, DEFAULT_PH_MIN, 0, 14, 0.01, None),
            (CONF_PH_MAX, DEFAULT_PH_MAX, 0, 14, 0.01, None),
            (CONF_PH_CRITICAL_MIN, DEFAULT_PH_CRITICAL_MIN, 0, 14, 0.01, None),
            (CONF_PH_CRITICAL_MAX, DEFAULT_PH_CRITICAL_MAX, 0, 14, 0.01, None),
        ]
        return await self._limits_form(
            "ph_limits",
            user_input,
            definitions,
            (CONF_PH_CRITICAL_MIN, CONF_PH_MIN, CONF_PH_MAX, CONF_PH_CRITICAL_MAX),
            (DEFAULT_PH_CRITICAL_MIN, DEFAULT_PH_MIN, DEFAULT_PH_MAX, DEFAULT_PH_CRITICAL_MAX),
        )

    async def async_step_salinity_limits(self, user_input=None) -> FlowResult:
        definitions = [
            (CONF_SALINITY_MIN, DEFAULT_SALINITY_MIN, 0, 100, 0.1, "ppt"),
            (CONF_SALINITY_MAX, DEFAULT_SALINITY_MAX, 0, 100, 0.1, "ppt"),
            (CONF_SALINITY_CRITICAL_MIN, DEFAULT_SALINITY_CRITICAL_MIN, 0, 100, 0.1, "ppt"),
            (CONF_SALINITY_CRITICAL_MAX, DEFAULT_SALINITY_CRITICAL_MAX, 0, 100, 0.1, "ppt"),
        ]
        return await self._limits_form(
            "salinity_limits",
            user_input,
            definitions,
            (
                CONF_SALINITY_CRITICAL_MIN,
                CONF_SALINITY_MIN,
                CONF_SALINITY_MAX,
                CONF_SALINITY_CRITICAL_MAX,
            ),
            (
                DEFAULT_SALINITY_CRITICAL_MIN,
                DEFAULT_SALINITY_MIN,
                DEFAULT_SALINITY_MAX,
                DEFAULT_SALINITY_CRITICAL_MAX,
            ),
        )

    async def async_step_redox_limits(self, user_input=None) -> FlowResult:
        definitions = [
            (CONF_REDOX_MIN, DEFAULT_REDOX_MIN, -1000, 1000, 1, "mV"),
            (CONF_REDOX_MAX, DEFAULT_REDOX_MAX, -1000, 1000, 1, "mV"),
            (CONF_REDOX_CRITICAL_MIN, DEFAULT_REDOX_CRITICAL_MIN, -1000, 1000, 1, "mV"),
            (CONF_REDOX_CRITICAL_MAX, DEFAULT_REDOX_CRITICAL_MAX, -1000, 1000, 1, "mV"),
        ]
        return await self._limits_form(
            "redox_limits",
            user_input,
            definitions,
            (CONF_REDOX_CRITICAL_MIN, CONF_REDOX_MIN, CONF_REDOX_MAX, CONF_REDOX_CRITICAL_MAX),
            (DEFAULT_REDOX_CRITICAL_MIN, DEFAULT_REDOX_MIN, DEFAULT_REDOX_MAX, DEFAULT_REDOX_CRITICAL_MAX),
        )

    async def _limits_form(self, step_id, user_input, definitions, keys, defaults):
        errors = {}
        if user_input is not None:
            values = [float(user_input.get(k, d)) for k, d in zip(keys, defaults)]
            if values[0] <= values[1] < values[2] <= values[3]:
                self._apply(user_input)
                return await self.async_step_limits()
            errors["base"] = "invalid_limits"

        fields = {}
        for args in definitions:
            key, value = self._number(*args)
            fields[key] = value
        return self.async_show_form(
            step_id=step_id,
            data_schema=vol.Schema(fields),
            errors=errors,
        )

    async def async_step_operating_modes(self, user_input=None) -> FlowResult:
        if user_input is not None:
            return await self._apply_and_return(user_input)
        fields = {}
        key, value = self._number(CONF_FEEDING_DURATION, DEFAULT_FEEDING_DURATION, 1, 120, 1, "min")
        fields[key] = value
        key, value = self._number(CONF_SKIMMER_DELAY, DEFAULT_SKIMMER_DELAY, 0, 120, 1, "min")
        fields[key] = value
        bools = {
            CONF_FEEDING_PAUSE_SKIMMER: True,
            CONF_FEEDING_PAUSE_RETURN_PUMP: False,
            CONF_FEEDING_PAUSE_FLOW_PUMP: True,
            CONF_FEEDING_PAUSE_UVC: False,
            CONF_FEEDING_PAUSE_ATO: True,
            CONF_FEEDING_PAUSE_CALCIUM_REACTOR: False,
            CONF_MAINTENANCE_PAUSE_SKIMMER: True,
            CONF_MAINTENANCE_PAUSE_RETURN_PUMP: True,
            CONF_MAINTENANCE_PAUSE_FLOW_PUMP: True,
            CONF_MAINTENANCE_PAUSE_UVC: True,
            CONF_MAINTENANCE_PAUSE_ATO: True,
            CONF_MAINTENANCE_PAUSE_HEATER: True,
            CONF_MAINTENANCE_PAUSE_LIGHT: False,
            CONF_MAINTENANCE_PAUSE_CALCIUM_REACTOR: False,
        }
        for key, default in bools.items():
            fields[vol.Optional(key, default=self._options.get(key, default))] = bool
        return self.async_show_form(step_id="operating_modes", data_schema=vol.Schema(fields))
