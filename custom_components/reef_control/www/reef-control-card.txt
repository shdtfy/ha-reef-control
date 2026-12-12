class ReefControlCard extends HTMLElement {
  setConfig(config) {
    this.config = config || {};
    this.detailsOpen = false;
    this.techOpen = false;
    this.renderCard();
  }

  set hass(hass) {
    this._hass = hass;
    this.renderCard();
  }

  getCardSize() { return 7; }

  norm(value) {
    return String(value ?? "").toLowerCase()
      .normalize("NFD").replace(/[\u0300-\u036f]/g, "")
      .replace(/ß/g, "ss").replace(/[^a-z0-9]+/g, "_")
      .replace(/^_+|_+$/g, "");
  }

  aquariumPrefix(aquarium) {
    if (!aquarium?.entity_id) return null;
    const id = aquarium.entity_id.split(".")[1] || "";
    for (const ending of ["_aquarium", "_reef_aquarium"]) {
      if (id.endsWith(ending)) return id.slice(0, -ending.length);
    }
    return id || null;
  }

  candidates(domain, prefix) {
    if (!this._hass) return [];
    return Object.values(this._hass.states).filter(s => {
      if (!s.entity_id.startsWith(domain + ".")) return false;
      if (!prefix) return true;
      const id = s.entity_id.split(".")[1] || "";
      return id === prefix || id.startsWith(prefix + "_");
    });
  }

  find(names, domain="sensor", prefix=null) {
    const aliases = names.map(x => this.norm(x));
    const list = this.candidates(domain, prefix);
    for (const alias of aliases) {
      const hit = list.find(s => {
        const id = this.norm(s.entity_id.split(".")[1] || "");
        return id === alias || id.endsWith("_" + alias);
      });
      if (hit) return hit;
    }
    for (const alias of aliases) {
      const hit = list.find(s => {
        const n = this.norm(s.attributes?.friendly_name);
        return n === alias || n.endsWith("_" + alias);
      });
      if (hit) return hit;
    }
    for (const alias of aliases) {
      const tokens = alias.split("_").filter(Boolean);
      const hit = list.find(s => {
        const h = this.norm(`${s.entity_id} ${s.attributes?.friendly_name || ""}`);
        return tokens.every(t => h.includes(t));
      });
      if (hit) return hit;
    }
    if (prefix) {
      const all = this.candidates(domain, null);
      for (const alias of aliases) {
        const hits = all.filter(s => {
          const id = this.norm(s.entity_id.split(".")[1] || "");
          const n = this.norm(s.attributes?.friendly_name);
          return id === alias || id.endsWith("_"+alias) || n === alias || n.endsWith("_"+alias);
        });
        if (hits.length === 1) return hits[0];
      }
    }
    return null;
  }

  findAcross(names, domains=["switch","input_boolean","light"]) {
    if (!this._hass) return null;
    const aliases = names.map(x => this.norm(x));
    const states = Object.values(this._hass.states).filter(
      s => domains.some(domain => s.entity_id.startsWith(domain + "."))
    );

    for (const alias of aliases) {
      const exact = states.filter(s => {
        const id=this.norm(s.entity_id.split(".")[1] || "");
        const name=this.norm(s.attributes?.friendly_name || "");
        return id===alias || id.endsWith("_"+alias) || name===alias || name.endsWith("_"+alias);
      });
      if (exact.length===1) return exact[0];
    }

    for (const alias of aliases) {
      const tokens=alias.split("_").filter(Boolean);
      const matches=states.filter(s => {
        const hay=this.norm(`${s.entity_id} ${s.attributes?.friendly_name || ""}`);
        return tokens.every(t => hay.includes(t));
      });
      if (matches.length===1) return matches[0];
    }
    return null;
  }

  available(s) {
    if (!s) return false;
    return !["unknown","unavailable","nicht konfiguriert","nicht verfügbar","none","null",""].includes(
      String(s.state ?? "").toLowerCase()
    );
  }

  number(v) {
    if (v === null || v === undefined || v === "") return NaN;
    return Number(String(v).replace(",", "."));
  }

  format(s) {
    if (!s) return "";
    let value = s.state;
    const n = this.number(value);
    if (Number.isFinite(n)) {
      const id = this.norm(s.entity_id);
      const digits = /temperatur|temperature|salinitat|salinity/.test(id) ? 1 :
                     /redox|wasserstand|water_level/.test(id) ? 0 : 2;
      value = n.toLocaleString("de-DE", {minimumFractionDigits:digits, maximumFractionDigits:digits});
    }
    let unit = s.attributes?.unit_of_measurement ?? s.attributes?.unit ?? "";
    if (unit && typeof unit === "object") unit = unit.name || unit.value || "";
    if (typeof unit !== "string" && typeof unit !== "number") unit = "";
    return `${value}${unit ? " " + unit : ""}`;
  }

  statusClass(s) {
    if (!s) return "";
    const a=s.attributes||{}, n=this.number(s.state);
    const min=this.number(a.minimum), max=this.number(a.maximum);
    const cmin=this.number(a.critical_minimum), cmax=this.number(a.critical_maximum);
    if (Number.isFinite(n)) {
      if (Number.isFinite(cmin) && n<cmin) return "bad";
      if (Number.isFinite(cmax) && n>cmax) return "bad";
      if (Number.isFinite(min) && n<min) return "warn";
      if (Number.isFinite(max) && n>max) return "warn";
      if ([min,max,cmin,cmax].some(Number.isFinite)) return "good";
    }
    const st=this.norm(this.statusText(s));
    if (["auffallig","warnung","warning"].includes(st)) return "warn";
    if (st.includes("kritisch") || st.includes("zu_hoch") || st.includes("zu_niedrig")) return st.includes("kritisch") ? "bad" : "warn";
    if (["ok","normal","normalbetrieb","bereit"].includes(st)) return "good";
    return "";
  }

  statusText(s) {
    if (!s) return "";
    const a=s.attributes||{}, n=this.number(s.state);
    const min=this.number(a.minimum), max=this.number(a.maximum);
    const cmin=this.number(a.critical_minimum), cmax=this.number(a.critical_maximum);
    if (Number.isFinite(n)) {
      if (Number.isFinite(cmin)&&n<cmin) return "Kritisch niedrig";
      if (Number.isFinite(cmax)&&n>cmax) return "Kritisch hoch";
      if (Number.isFinite(min)&&n<min) return "Zu niedrig";
      if (Number.isFinite(max)&&n>max) return "Zu hoch";
      if ([min,max,cmin,cmax].some(Number.isFinite)) return "OK";
    }
    const raw = a.status;
    if (typeof raw === "string" && raw !== "[object Object]") {
      return raw.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
    }
    if (!raw) return "";
    const dir = raw.direction;
    if (raw.severity === "ok") return "OK";
    if (raw.severity === "critical") return dir === "low" ? "Kritisch niedrig" : dir === "high" ? "Kritisch hoch" : "Kritisch";
    if (raw.severity === "warning") return dir === "low" ? "Zu niedrig" : dir === "high" ? "Zu hoch" : "Auffällig";
    return "Nicht bewertet";
  }

  moreInfo(s) {
    if (!s?.entity_id) return;
    const ev = new Event("hass-more-info", {bubbles:true, composed:true});
    ev.detail = {entityId:s.entity_id};
    this.dispatchEvent(ev);
  }

  toggle(s) {
    if (!s || !this._hass) return;
    this._hass.callService(s.entity_id.split(".")[0], s.state==="on" ? "turn_off" : "turn_on", {entity_id:s.entity_id});
  }

  valueObject(v) {
    if (v == null) return null;
    if (typeof v === "object") {
      if (v.value == null) return null;
      let unit=v.unit || v.unit_of_measurement || "";
      if (unit && typeof unit==="object") unit=unit.name || unit.value || "";
      return {value:v.value, unit:typeof unit==="string" ? unit : ""};
    }
    return {value:v, unit:""};
  }

  icpValue(values, aliases) {
    for (const key of aliases) {
      if (Object.prototype.hasOwnProperty.call(values,key)) {
        const v=this.valueObject(values[key]);
        if (v) return v;
      }
    }
    return null;
  }

  formatIcp(item) {
    if (!item) return {value:"",unit:""};
    const n=this.number(item.value);
    return {
      value:Number.isFinite(n) ? n.toLocaleString("de-DE",{maximumFractionDigits:3}) : String(item.value),
      unit:item.unit || ""
    };
  }

  stateById(entityId) {
    return entityId && this._hass?.states?.[entityId] ? this._hass.states[entityId] : null;
  }

  equipmentIds(config, pluralKey, singularKey=null) {
    const raw=config?.[pluralKey];
    let ids=Array.isArray(raw) ? raw : (typeof raw==="string" && raw ? [raw] : []);
    if (!ids.length && singularKey && typeof config?.[singularKey]==="string" && config[singularKey]) {
      ids=[config[singularKey]];
    }
    return [...new Set(ids.filter(x=>typeof x==="string" && x))];
  }

  statesByIds(ids) {
    return (ids || []).map(id=>this.stateById(id)).filter(Boolean);
  }

  profileLabel(kind, value) {
    const maps={
      tank_type:{
        mixed_reef:"Mixed Reef",sps:"SPS Reef",lps:"LPS Reef",
        soft_coral:"Soft Coral Reef",fish_only:"Fish Only",other:"Andere"
      },
      reef_method:{
        none:"Keine feste Methode",berlin:"Berlin Method",
        triton:"Triton Method",dsr:"DSR",other:"Andere"
      },
      supply_system:{
        none:"Keine / Andere",
        fauna_marin_balling_light:"Fauna Marin Balling Light",
        ati_essentials:"ATI Essentials",
        oceamo_duo:"Oceamo DUO",
        triton:"Triton",
        calcium_reactor:"Kalkreaktor",
        other:"Andere"
      }
    };
    return maps[kind]?.[String(value ?? "")] || String(value ?? "");
  }

  ageText(days, date) {
    const d=Number(days);
    if (Number.isFinite(d)) {
      if (d===0) return "heute";
      if (d===1) return "vor 1 Tag";
      if (d<31) return `vor ${d} Tagen`;
      if (d<365) {
        const m=Math.floor(d/30);
        return `vor ${m} ${m===1 ? "Monat" : "Monaten"}`;
      }
      const y=Math.floor(d/365), m=Math.floor((d%365)/30);
      return `vor ${y} J.${m ? ` ${m} Mon.` : ""}`;
    }
    return date || "";
  }

  reservoirFor(aquarium) {
    const id = aquarium?.attributes?.ato_reservoir_id;
    if (!id) return {};
    // Roles survive translated or renamed entities. Never control another aquarium.
    const roles = {};
    for (const entity of Object.values(this._hass.states)) {
      const a = entity.attributes;
      if (a?.ato_reservoir_id !== id) continue;
      const domain = entity.entity_id.split(".")[0];
      if ((domain === "sensor" && a.reservoir_role === "remaining") ||
          (domain === "number" && a.reservoir_role === "level") ||
          (domain === "button" && a.reservoir_role === "full")) {
        roles[a.reservoir_role] = entity;
      }
    }
    return roles;
  }

  reservoirHtml({remaining, level, full}) {
    if (!remaining) return "";
    const a = remaining.attributes;
    const capacity = this.number(a.capacity_l), warning = this.number(a.warning_l);
    if (!(capacity > 0) || !Number.isFinite(warning)) return "";
    const stock = this.number(a.remaining_l), days = this.number(a.remaining_days);
    const known = Number.isFinite(stock);
    const pct = Math.max(0, Math.min(100, this.number(a.remaining_percent) || 0));
    const fmt = (n, min=0) => n.toLocaleString("de-DE", {
      minimumFractionDigits:min, maximumFractionDigits:3
    });
    const online = a.source_available === true;
    const low = a.low === true;
    const note = !online ? "Tageszähler nicht verfügbar. Schätzung pausiert." :
      !known ? "Bitte aktuellen Inhalt eintragen oder den vollen Tank bestätigen." :
      a.check_level ? "Zähler unterbrochen. Bitte Restmenge prüfen." : "";
    const tag = low ? "Bitte auffüllen" : known ? fmt(pct) + " %" : "Startwert fehlt";
    const avg = this.number(a.average_l_day);
    const count = this.number(a.history_days);
    let forecast = "";
    if (!note && Number.isFinite(days)) {
      const hours = days * 24;
      const duration = stock === 0 ? "0 Std." : hours < 1 ? "&lt; 1 Std." :
        days < 1 ? "ca. " + Math.round(hours) + " Std." :
        "ca. " + fmt(Math.round(days * 10) / 10) + (Math.round(days * 10) === 10 ? " Tag" : " Tage");
      forecast = '<div class="reservoir-meta"><span>Reichweite' +
        (count > 0 && count < 7 ? " (vorläufig)" : "") + '</span><b>' + duration + '</b></div>';
    } else if (!note && count === 0) {
      forecast = '<div class="reservoir-meta">Reichweite ab dem ersten vollständigen Verbrauchstag</div>';
    } else if (!note && avg === 0 && count > 0) {
      forecast = '<div class="reservoir-meta">Noch kein Verbrauch erfasst</div>';
    }
    if (!note && count > 0 && Number.isFinite(avg)) {
      forecast += '<div class="reservoir-meta"><span>Ø Verbrauch (' + count +
        (count === 1 ? " Tag" : " Tage") + ')</span><span>' + fmt(avg) + ' L/Tag</span></div>';
    }
    const controls = online && (level || full);
    return `<section class="sec reservoir ${low ? "low" : ""}">
      <div class="h">ATO-Vorratstank</div>
      <div class="reservoir-body">
        <div class="reservoir-head">
          <button type="button" class="reservoir-volume" data-entity="${remaining.entity_id}" aria-label="Geschätzte Restmenge anzeigen">
            <strong>${known ? stock.toLocaleString("de-DE",{minimumFractionDigits:2, maximumFractionDigits:2}) : "–"} L</strong> von ${fmt(capacity)} L
          </button>
          <b>${tag}</b>
        </div>
        ${known ? `<div class="reservoir-track" role="meter" aria-label="Geschätzter Füllstand"
          aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}">
          <div style="width:${pct}%"></div><i style="left:${100*warning/capacity}%"></i>
        </div>` : ""}
        <div class="reservoir-meta"><span>Schätzung${known && low ? " · " + fmt(pct) + " %" : ""}</span>
          <span>Warnung unter ${fmt(warning)} L</span></div>
        ${forecast}
        ${note ? `<div class="reservoir-note">${note}</div>` : ""}
        ${controls ? `<div class="reservoir-actions">
          ${level && level.state !== "unavailable" ? `<button type="button" data-entity="${level.entity_id}">Restmenge einstellen</button>` : ""}
          ${full && full.state !== "unavailable" ? `<button type="button" data-action="reservoir-full">Tank voll</button>` : ""}
        </div>` : ""}
      </div>
    </section>`;
  }

  renderCard() {
    if (!this._hass || !this.config) return;
    if (!this.shadowRoot) this.attachShadow({mode:"open"});

    const configured=this.config.entity ? this._hass.states[this.config.entity] : null;
    const aquarium=configured || this.find(["aquarium","reef_aquarium"]);
    const prefix=this.aquariumPrefix(aquarium);
    const reservoir=this.reservoirFor(aquarium);
    const f=(names,domain="sensor")=>this.find(names,domain,prefix);

    const operating=f(["betriebsstatus","feeding_status"]);
    const overall=f(["gesamtstatus","overall_status"]);
    const temperature=f(["temperatur","temperature","temperature_status","temperatur_status","wasser_temperatur"]);
    const tankAttrs = aquarium?.attributes || {};
    const salinity = "live_salinity_entity" in tankAttrs
      ? this._hass.states[tankAttrs.live_salinity_entity]
      : prefix ? this.candidates("sensor",prefix).find(s =>
          s.attributes?.source === "calculated" && s.attributes?.calculation === "PSS-78")
        : undefined;
    const ph=f(["ph","ph_status","ph_wert"]);
    const redox=f(["redox","redox_status","orp","orp_status"]);
    const conductivity=f(["leitfahigkeit","leitfaehigkeit","conductivity","conductivity_status"]);
    const waterLevel=f(["wasserstand","water_level","wasserstand_status"]);
    const waterValues=f(["wasserwerte","water_values"]);
    const icp=f(["icp","reef_icp"]);
    const alarms=f(["aktive_alarme","active_alarms"]);
    const alarmReset=f(["alarm_zurucksetzen","alarm_reset"],"button");
    const uvcLampSensors=this.candidates("sensor",prefix).filter(s=>
      s.attributes?.uvc_entity_id && this.norm(s.attributes?.friendly_name).includes("brennerwartung"));
    const uvcLampButtons=this.candidates("button",prefix).filter(s=>
      s.attributes?.uvc_entity_id && s.attributes?.action==="record_replacement");
    const lampHtml=uvcLampSensors.map(s=>{
      const a=s.attributes||{};
      const max=Number(a.interval)||1;
      const left=Number(a.remaining)||0;
      const pct=Math.min(100,Math.max(0,Number(a.progress_percent)||0));
      const unit=a.method==="days"?"Tage":"h";
      const btn=uvcLampButtons.find(x=>x.attributes.uvc_entity_id===a.uvc_entity_id);
      const statusClass=s.state==="Überfällig"?"bad":s.state==="Bald fällig"?"warn":"good";
      const safeName=String(a.name||a.uvc_entity_id||"UV-C").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
      return `<div class="uvclamp ${statusClass}">
        <div class="uvclamp-title"><ha-icon icon="mdi:lightbulb-on-outline"></ha-icon><b>${safeName}</b><span>${s.state}</span></div>
        <div class="uvclamp-numbers"><span>${a.method==="days" ? `${a.age_days} Tage seit Wechsel` : `${Math.round(Number(a.hours)||0)} h Laufzeit`}</span><span>${Math.max(0,Math.round(left))} ${unit} verbleibend</span></div>
        <div class="uvclamp-track"><div style="width:${pct}%"></div></div>
        <div class="uvclamp-foot">Intervall: ${max.toLocaleString("de-DE")} ${unit} · Vorwarnung: ${Number(a.warning)||0} ${unit}</div>
        ${btn?`<button type="button" class="uvclamp-reset" data-lamp-reset="${btn.entity_id}"><ha-icon icon="mdi:lightbulb-refresh-outline"></ha-icon>Brennerwechsel dokumentieren</button>`:""}
      </div>`;
    }).join("");
    const tempControl=f(["temperaturregelung_status","temperature_control_status"]);
    const atoControl=f(["wasserstandsregelung","ato_control"],"switch");
    const feeding=f(["futterungsmodus","feeding_mode"],"switch");
    const maintenance=f(["wartungsmodus","maintenance_mode"],"switch");

    const live=[
      ["Temperatur",temperature,"mdi:thermometer"],
      ["Salinität",salinity,"mdi:waves"]
    ].filter(x=>this.available(x[1]));

    const more=[
      ["pH",ph,"mdi:ph"],
      ["Redox",redox,"mdi:flash-outline"],
      ["Leitfähigkeit",conductivity,"mdi:lightning-bolt-outline"]
    ].filter(x=>this.available(x[1]));

    const values=(waterValues?.attributes?.values && typeof waterValues.attributes.values==="object") ? waterValues.attributes.values : {};
    const wanted=[
      ["KH",["kh","alkalinity","carbonate_hardness"]],
      ["Calcium",["calcium","ca"]],
      ["Magnesium",["magnesium","mg"]],
      ["Nitrat",["nitrate","nitrat","no3"]],
      ["Phosphat",["phosphate","phosphat","po4"]]
    ];
    const icpValues=wanted.map(([l,a])=>[l,this.icpValue(values,a)]).filter(x=>x[1]!==null);

    const rawHints=[
      ...((alarms?.attributes?.alarms||[]).map(x=>typeof x==="string" ? x : (x.message||x.reason||"Aktiver Alarm"))),
      ...((overall?.attributes?.issues||[]))
    ];
    const hints=[], seen=new Set();
    for (const raw of rawHints) {
      if (!raw) continue;
      const text=String(raw).trim().replace(/^temperature:/i,"Temperatur:");
      const key=this.norm(text);
      if (!seen.has(key)) { seen.add(key); hints.push(text); }
    }
    const resetNeeded=Boolean(alarmReset) && hints.some(text=>{
      const n=this.norm(text);
      return n.includes("verriegelt") || n.includes("sicherheitsstopp");
    });

    const tankInfo=reservoir.remaining?.attributes;
    const tankNotice=tankInfo && (tankInfo.low || tankInfo.check_level || tankInfo.source_available === false);
    const baseStatus=overall?.state || "OK";
    const overallState=tankNotice && this.norm(baseStatus)==="ok" ? "Hinweis" : baseStatus;
    const on=this.norm(overallState);
    const overallClass=on.includes("kritisch") ? "bad" : (on.includes("warn")||on.includes("achtung")||on==="hinweis") ? "warn" : "good";
    const equipmentConfig=(aquarium?.attributes?.equipment_entities && typeof aquarium.attributes.equipment_entities==="object")
      ? aquarium.attributes.equipment_entities
      : {};

    const profile=(aquarium?.attributes?.system_profile && typeof aquarium.attributes.system_profile==="object")
      ? aquarium.attributes.system_profile
      : {
          volume_l:aquarium?.attributes?.volume_l,
          tank_type:aquarium?.attributes?.tank_type,
          supply_system:aquarium?.attributes?.supply_system,
          reef_method:aquarium?.attributes?.reef_method
        };
    const systemModules=(aquarium?.attributes?.system_modules && typeof aquarium.attributes.system_modules==="object")
      ? aquarium.attributes.system_modules
      : {};
    const profileMeta=[
      this.profileLabel("tank_type",profile.tank_type),
      this.profileLabel("reef_method",profile.reef_method),
      this.profileLabel("supply_system",profile.supply_system)
    ].filter(x=>x && !["Keine feste Methode","Keine / Andere"].includes(x)).join(" · ");

    const heaterIds=Array.isArray(tempControl?.attributes?.heater_entities)
      ? [...tempControl.attributes.heater_entities]
      : this.equipmentIds(equipmentConfig,"heaters","heater");
    if (!heaterIds.length && tempControl?.attributes?.heater_entity) heaterIds.push(tempControl.attributes.heater_entity);
    const heaterEntities=this.statesByIds(heaterIds);

    const atoIds=Array.isArray(atoControl?.attributes?.ato_entities)
      ? [...atoControl.attributes.ato_entities]
      : this.equipmentIds(equipmentConfig,"ato_pumps","ato");
    if (!atoIds.length && atoControl?.attributes?.ato_entity) atoIds.push(atoControl.attributes.ato_entity);
    const atoEntities=this.statesByIds(atoIds);

    // Dynamic operating mode, highest priority first.
    let operation=operating?.state || "Normalbetrieb", operationClass="good", operationIcon="mdi:check-circle";
    const opNorm=this.norm(operation);
    const tempNorm=this.norm(tempControl?.state || tempControl?.attributes?.status || "");
    const heaterOn=heaterEntities.some(entity=>entity.state==="on") || this.norm(tempControl?.attributes?.heater_state)==="on";
    const atoStatus=this.norm(atoControl?.attributes?.status || atoControl?.attributes?.last_action || "");
    const atoOn=atoEntities.some(entity=>entity.state==="on") || this.norm(atoControl?.attributes?.ato_state)==="on";

    if (maintenance?.state==="on" || opNorm.includes("wart")) {
      operation="Wartung"; operationClass="warn"; operationIcon="mdi:tools";
    } else if (feeding?.state==="on" || opNorm.includes("futter")) {
      operation="Fütterung"; operationClass="feeding"; operationIcon="mdi:fish";
    } else if (atoOn || atoStatus.includes("nachfull") || atoStatus.includes("fullt") || opNorm.includes("nachfull")) {
      operation="Nachfüllung"; operationClass="water"; operationIcon="mdi:water-plus";
    } else if (heaterOn || tempNorm.includes("heizen") || opNorm.includes("heiz")) {
      operation="Heizbetrieb"; operationClass="heating"; operationIcon="mdi:radiator";
    } else {
      operation="Normalbetrieb"; operationClass="good"; operationIcon="mdi:check-circle";
    }

    // Equipment comes only from entities explicitly assigned in Reef Control.
    const groupSpecs=[
      ["Rückförderpumpe",this.equipmentIds(equipmentConfig,"return_pumps","return_pump"),"mdi:pump"],
      ["Abschäumer",this.equipmentIds(equipmentConfig,"skimmers","skimmer"),"mdi:air-filter"],
      ["Strömung",this.equipmentIds(equipmentConfig,"flow_pumps","flow_pump"),"mdi:weather-windy"],
      ["UV-C",this.equipmentIds(equipmentConfig,"uvc_devices","uvc"),"mdi:lightbulb-on-outline"],
      ["Heizung",heaterIds,"mdi:radiator"],
      ["ATO",atoIds,"mdi:water-plus"],
      ["Licht",this.equipmentIds(equipmentConfig,"lights","light"),"mdi:lightbulb"],
      ["Refugium Licht",this.equipmentIds(equipmentConfig,"refugium_lights"),"mdi:leaf"],
      ["Refugium Pumpe",this.equipmentIds(equipmentConfig,"refugium_pumps"),"mdi:pump"],
      ["Kalkreaktor",this.equipmentIds(equipmentConfig,"calcium_reactors"),"mdi:flask-outline"]
    ];
    const techItems=[];
    for (const [baseLabel,ids,icon] of groupSpecs) {
      const entities=this.statesByIds(ids);
      entities.forEach((entity,index)=>{
        const label=entities.length>1
          ? (entity.attributes?.friendly_name || `${baseLabel} ${index+1}`)
          : baseLabel;
        techItems.push([label,entity,icon]);
      });
    }

    const activeChips=[];
    if (maintenance?.state==="on") activeChips.push(["Wartung","mdi:tools","warn"]);
    if (feeding?.state==="on") activeChips.push(["Fütterung","mdi:fish","water"]);
    if (heaterOn) activeChips.push(["Heizung","mdi:radiator","heating"]);
    if (atoOn || atoStatus.includes("nachfull") || atoStatus.includes("fullt")) activeChips.push(["Nachfüllung","mdi:water-plus","water"]);
    const alarmCount=Number(alarms?.state);
    if (Number.isFinite(alarmCount) && alarmCount>0) activeChips.push([`${alarmCount} Alarm${alarmCount===1?"":"e"}`,"mdi:alarm-light","bad"]);

    const title=aquarium?.state || "Aquarium";
    const meta=icp?.attributes || {};
    const provider=meta.provider || meta.icp_provider || meta.lab || meta.source || "";
    const date=meta.analysis_date || meta.icp_analysis_date || meta.date || "";
    const age=meta.analysis_age_days ?? meta.icp_analysis_age_days;
    const connected=this.available(icp);
    if (connected && ((age!==undefined && age!==null) || date)) {
      const d=Number(age);
      const ageClass=Number.isFinite(d) && d>90 ? "bad" : Number.isFinite(d) && d>30 ? "warn" : "neutral";
      activeChips.push([`ICP ${this.ageText(age,date)}`,"mdi:flask-outline",ageClass]);
    }

    const moduleChips=[];
    const addModuleChip=(key,label,icon)=>{
      const info=systemModules?.[key];
      if (!info || (!info.recommended && !info.enabled && !info.configured)) return;
      if (info.enabled || info.configured) {
        moduleChips.push([`${label} ✓`,icon,"configured"]);
      } else if (info.recommended) {
        moduleChips.push([`${label} empfohlen`,icon,"recommended"]);
      }
    };
    addModuleChip("refugium","Refugium","mdi:leaf");
    addModuleChip("dosing","Dosierung","mdi:eyedropper");
    addModuleChip("calcium_reactor","Kalkreaktor","mdi:flask-outline");

    const icpFocus=Boolean(systemModules?.reef_icp?.recommended);
    if (icpFocus) {
      moduleChips.push([
        connected ? "ICP Fokus ✓" : "ICP empfohlen",
        "mdi:flask-outline",
        connected ? "configured" : "recommended"
      ]);
      if (!connected) {
        const text="Triton-Profil: Reef ICP ist noch nicht verknüpft.";
        const key=this.norm(text);
        if (!seen.has(key)) { seen.add(key); hints.push(text); }
      }
    }

    const wlClass=this.statusClass(waterLevel);
    const wlText=this.statusText(waterLevel);
    const wlStatus=this.norm(wlText) === this.norm(waterLevel?.state) ? "" : wlText;
    const wlHtml=this.available(waterLevel) ? `
      <div class="waterline clickable ${wlClass}" data-entity="${waterLevel.entity_id}">
        <div class="wlleft"><ha-icon icon="mdi:waves-arrow-up"></ha-icon><span>Wasserstand</span></div>
        <div class="wlright"><b>${this.format(waterLevel)}</b>${wlStatus ? `<small>${wlStatus}</small>`:""}</div>
      </div>` : "";

    this.shadowRoot.innerHTML=`
      <style>
        :host{display:block} ha-card{overflow:hidden;border-radius:22px}
        .hero{padding:14px 16px 13px;background:radial-gradient(circle at 88% 0%,rgba(0,188,212,.14),transparent 44%),radial-gradient(circle at 5% 100%,rgba(0,150,136,.08),transparent 38%)}
        .top{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}
        .eye{font-size:9px;letter-spacing:.16em;font-weight:800;color:var(--secondary-text-color)}
        .title{font-size:20px;line-height:1.15;font-weight:750;margin:4px 0 8px}
        .mode{display:inline-flex;gap:7px;align-items:center;padding:4px 8px;border-radius:18px;background:rgba(127,127,127,.10);font-size:11px}
        .mode ha-icon{--mdc-icon-size:14px}.mode.good ha-icon{color:#66bb6a}.mode.warn ha-icon{color:#fbc02d}.mode.feeding ha-icon{color:#29b6f6}.mode.water ha-icon{color:#29b6f6}.mode.heating ha-icon{color:#ff9800}
        .chips{display:flex;flex-wrap:wrap;gap:5px;margin-top:7px}.chip{display:inline-flex;align-items:center;gap:4px;padding:3px 7px;border-radius:14px;background:rgba(127,127,127,.09);font-size:8px;color:var(--secondary-text-color)}.chip ha-icon{--mdc-icon-size:12px}.chip.heating ha-icon{color:#ff9800}.chip.water ha-icon{color:#29b6f6}.chip.warn ha-icon{color:#fbc02d}.chip.bad ha-icon{color:#ef5350}.chip.neutral ha-icon{color:#80cbc4}
        .profilemeta{margin-top:6px;font-size:8px;color:var(--secondary-text-color);line-height:1.35}.modulechips{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}.modulechip{display:inline-flex;align-items:center;gap:4px;padding:3px 7px;border-radius:14px;background:rgba(127,127,127,.07);font-size:8px;color:var(--secondary-text-color)}.modulechip ha-icon{--mdc-icon-size:12px}.modulechip.configured ha-icon{color:#66bb6a}.modulechip.recommended ha-icon{color:#80cbc4}
        .right{min-width:80px;text-align:right;font-size:9px;color:var(--secondary-text-color)}.right b{display:block;margin-top:2px;font-size:14px}.right.good b{color:#66bb6a}.right.warn b{color:#fbc02d}.right.bad b{color:#ef5350}
        .sec{padding:0 13px 12px}.h{font-size:10px;font-weight:800;letter-spacing:.06em;color:var(--secondary-text-color);margin:3px 2px 7px;text-transform:uppercase}
        .grid,.actions,.mini{display:grid;grid-template-columns:1fr 1fr;gap:7px}
        .live,.box,.iv,.waterline{background:rgba(127,127,127,.075);border-radius:14px}
        .live{padding:9px 11px 8px;min-height:68px}.lbl{display:flex;gap:6px;align-items:center;font-size:10px;color:var(--secondary-text-color)}.lbl ha-icon{--mdc-icon-size:18px}
        .v{font-size:21px;line-height:1.15;font-weight:800;margin:7px 0 2px}.st{font-size:9px;color:var(--secondary-text-color)}
        .good .v,.good .lbl ha-icon{color:#66bb6a;text-shadow:0 0 11px rgba(102,187,106,.35)}.warn .v,.warn .lbl ha-icon{color:#fbc02d;text-shadow:0 0 11px rgba(251,192,45,.35)}.bad .v,.bad .lbl ha-icon{color:#ef5350;text-shadow:0 0 11px rgba(239,83,80,.45)}
        .clickable{cursor:pointer;transition:transform .12s ease,background .12s ease}.clickable:active{transform:scale(.985);background:rgba(127,127,127,.14)}
        .waterline{margin-top:7px;padding:8px 11px;display:flex;align-items:center;justify-content:space-between}.wlleft{display:flex;align-items:center;gap:7px;font-size:11px}.wlleft ha-icon{--mdc-icon-size:18px}.wlright{text-align:right;font-size:11px}.wlright b{display:block}.wlright small{font-size:8px;color:var(--secondary-text-color)}.waterline.good .wlleft ha-icon,.waterline.good b{color:#66bb6a}.waterline.warn .wlleft ha-icon,.waterline.warn b{color:#fbc02d}.waterline.bad .wlleft ha-icon,.waterline.bad b{color:#ef5350}
        .box{padding:10px;text-align:center;font-size:12px}.box.on{background:rgba(41,182,246,.12)}
        .hints{background:rgba(127,127,127,.065);border-radius:14px;padding:9px 11px;font-size:10px}.hint+.hint{margin-top:5px}
        .alarm-reset{margin-top:7px;display:flex;align-items:center;justify-content:center;gap:7px;padding:9px 11px;border-radius:14px;background:rgba(239,83,80,.10);color:#ef5350;font-size:10px;font-weight:700;cursor:pointer}.alarm-reset ha-icon{--mdc-icon-size:16px}.alarm-reset:active{background:rgba(239,83,80,.18);transform:scale(.99)}
        .icps{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}.iv{padding:7px 4px;text-align:center;min-width:0}.iv .il{font-size:8px;color:var(--secondary-text-color)}.iv .in{font-size:14px;font-weight:750;margin-top:3px;white-space:nowrap}.iv .iu{font-size:7px;font-weight:400;color:var(--secondary-text-color);margin-left:2px}
        .meta{font-size:8px;color:var(--secondary-text-color);margin:7px 2px 0}.expand{text-align:center;padding:9px;border-top:1px solid rgba(127,127,127,.10);font-size:10px;cursor:pointer}
        .techlist{padding:0 13px 11px;display:grid;grid-template-columns:1fr 1fr;gap:6px}.tech{display:flex;align-items:center;justify-content:space-between;gap:6px;padding:8px 9px;border-radius:12px;background:rgba(127,127,127,.065);font-size:9px}.tech .tl{display:flex;align-items:center;gap:5px;min-width:0}.tech .tl span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.tech ha-icon{--mdc-icon-size:15px}.tech .ts{font-weight:700}.tech.on .ts,.tech.on ha-icon{color:#66bb6a}.tech.off .ts{color:var(--secondary-text-color)}.tech.bad .ts,.tech.bad ha-icon{color:#ef5350}
        .mini{padding:0 13px 13px}.mini .live{min-height:52px}.mini .v{font-size:14px}
        .reservoir{--liquid:var(--primary-color,#039be5)}
        .reservoir.low{--liquid:var(--error-color,#ef5350)}
        .reservoir-body{padding:10px 12px 11px;background:rgba(127,127,127,.075);border-radius:14px}
        .reservoir-head,.reservoir-meta,.reservoir-actions{display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap}
        .reservoir-head{font-size:12px}.reservoir-head b{color:var(--liquid)}
        .reservoir button{font:inherit;color:inherit;cursor:pointer;background:none;border:0;padding:0}
        .reservoir-volume strong{font-size:19px;font-weight:750;margin-right:2px}
        .reservoir-track{height:8px;position:relative;margin:8px 0 6px;border-radius:6px;background:rgba(127,127,127,.2)}
        .reservoir-track div{height:100%;border-radius:6px;background:var(--liquid)}
        .reservoir-track i{position:absolute;top:-2px;height:12px;width:2px;border-radius:1px;background:var(--primary-text-color);opacity:.70}
        .reservoir-meta{font-size:11px;color:var(--secondary-text-color)}
        .reservoir-note{font-size:12px;margin-top:8px;line-height:1.35}
        .reservoir-actions{margin-top:10px;font-size:12px}
        .reservoir-actions button{flex:1 1 auto;padding:7px 10px;min-height:36px;border:1px solid rgba(127,127,127,.25);border-radius:10px}
        .reservoir-actions button:active{background:rgba(127,127,127,.15)}
        .uvclamp{padding:12px;border-radius:13px;background:rgba(127,127,127,.075);margin-top:7px}
        .uvclamp-title{display:flex;align-items:center;gap:6px;font-size:11px}.uvclamp-title ha-icon{--mdc-icon-size:17px;color:#26a69a}.uvclamp-title b{flex:1}.uvclamp-title span{font-size:9px;font-weight:700}
        .uvclamp.warn .uvclamp-title span{color:#fbc02d}.uvclamp.bad .uvclamp-title span{color:#ef5350}.uvclamp.good .uvclamp-title span{color:#66bb6a}
        .uvclamp-numbers{margin-top:9px;display:flex;justify-content:space-between;font-size:10px;gap:8px}
        .uvclamp-track{margin-top:6px;border-radius:8px;height:7px;background:rgba(127,127,127,.18);overflow:hidden}.uvclamp-track div{height:100%;background:#26a69a}
        .uvclamp.warn .uvclamp-track div{background:#fbc02d}.uvclamp.bad .uvclamp-track div{background:#ef5350}
        .uvclamp-foot{font-size:9px;color:var(--secondary-text-color);margin-top:6px}
        .uvclamp-reset{margin-top:8px;border:1px solid rgba(127,127,127,.18);border-radius:10px;background:rgba(127,127,127,.07);color:inherit;font:inherit;font-size:10px;cursor:pointer;padding:8px;width:100%;display:flex;gap:6px;align-items:center;justify-content:center}.uvclamp-reset ha-icon{--mdc-icon-size:15px}
        @media(max-width:360px){.title{font-size:18px}.icps{grid-template-columns:repeat(3,1fr)}}
      </style>
      <ha-card>
        <div class="hero">
          <div class="top">
            <div><div class="eye">REEF CONTROL</div><div class="title">${title}</div>
              <div class="mode ${operationClass}"><ha-icon icon="${operationIcon}"></ha-icon>${operation}</div>
              ${activeChips.length ? `<div class="chips">${activeChips.map(([label,icon,cls])=>`<span class="chip ${cls}"><ha-icon icon="${icon}"></ha-icon>${label}</span>`).join("")}</div>` : ""}
              ${profileMeta ? `<div class="profilemeta">${profileMeta}${profile.volume_l ? ` · ${profile.volume_l} L` : ""}</div>` : ""}
              ${moduleChips.length ? `<div class="modulechips">${moduleChips.map(([label,icon,cls])=>`<span class="modulechip ${cls}"><ha-icon icon="${icon}"></ha-icon>${label}</span>`).join("")}</div>` : ""}
            </div>
            <div class="right ${overallClass}">Gesamtstatus<b>${overallState}</b></div>
          </div>
        </div>

        ${live.length ? `<div class="sec"><div class="h">Live-Wasserwerte</div><div class="grid">
          ${live.map(([l,s,i])=>`<div class="live clickable ${this.statusClass(s)}" data-entity="${s.entity_id}">
            <div class="lbl"><ha-icon icon="${i}"></ha-icon>${l}</div><div class="v">${this.format(s)}</div><div class="st">${this.statusText(s)}</div>
          </div>`).join("")}
        </div>${wlHtml}</div>` : (wlHtml ? `<div class="sec"><div class="h">Live-Wasserwerte</div>${wlHtml}</div>`:"")}

        ${this.reservoirHtml(reservoir)}

        ${(feeding||maintenance) ? `<div class="sec"><div class="h">Schnellaktionen</div><div class="actions">
          ${feeding ? `<div class="box action ${feeding.state==="on"?"on":""}" data-action="feed">🐟 Fütterung</div>`:""}
          ${maintenance ? `<div class="box action ${maintenance.state==="on"?"on":""}" data-action="maint">🔧 Wartung</div>`:""}
        </div></div>`:""}

        ${techItems.length ? `<div class="tech-expand expand">${this.techOpen ? "Technik ausblenden ▲" : "Technik anzeigen ▼"}</div>
          ${this.techOpen ? `<div class="techlist">${techItems.map(([label,entity,icon])=>{
            const st=String(entity.state||"").toLowerCase();
            const cls=st==="on" ? "on" : (st==="unavailable"||st==="unknown" ? "bad" : "off");
            const stateLabel=st==="on" ? "EIN" : st==="off" ? "AUS" : (st==="unavailable" ? "NICHT VERFÜGBAR" : String(entity.state||"").toUpperCase());
            return `<div class="tech clickable ${cls}" data-entity="${entity.entity_id}"><div class="tl"><ha-icon icon="${icon}"></ha-icon><span>${label}</span></div><span class="ts">${stateLabel}</span></div>`;
          }).join("")}</div>` : ""}` : ""}

        ${hints.length ? `<div class="sec"><div class="h">Aktuelle Hinweise</div><div class="hints">${hints.map(x=>`<div class="hint">⚠ ${x}</div>`).join("")}</div>${resetNeeded ? `<div class="alarm-reset" data-action="reset-alarm"><ha-icon icon="mdi:alarm-light-off"></ha-icon>Alarm zurücksetzen</div>`:""}</div>`:""}

        ${lampHtml ? `<div class="sec"><div class="h">UV-C Brennerwartung</div>${lampHtml}</div>` : ""}

        ${icpValues.length ? `<div class="sec"><div class="h">Letzte Wasserwerte / ICP</div><div class="icps">
          ${icpValues.map(([l,x])=>{const q=this.formatIcp(x);return `<div class="iv"><div class="il">${l}</div><div class="in">${q.value}<span class="iu">${q.unit}</span></div></div>`}).join("")}
        </div><div class="meta">ICP: ${connected ? "Verbunden":"Nicht verbunden"}${provider ? ` · ${provider}`:""}${(age!==undefined&&age!==null)||date ? ` · ${this.ageText(age,date)}`:""}</div></div>`:""}

        ${more.length ? `<div class="values-expand expand">${this.detailsOpen ? "Weniger anzeigen ▲":"Weitere Werte anzeigen ▼"}</div>
          ${this.detailsOpen ? `<div class="mini">${more.map(([l,s,i])=>`<div class="live clickable ${this.statusClass(s)}" data-entity="${s.entity_id}">
            <div class="lbl"><ha-icon icon="${i}"></ha-icon>${l}</div><div class="v">${this.format(s)}</div>
          </div>`).join("")}</div>`:""}`:""}
      </ha-card>`;

    this.shadowRoot.querySelectorAll("[data-entity]").forEach(el=>{
      el.addEventListener("click",()=>this.moreInfo(this._hass.states[el.dataset.entity]));
    });
    this.shadowRoot.querySelector('[data-action="reservoir-full"]')?.addEventListener("click",()=>{
      const capacity = this.number(reservoir.remaining?.attributes?.capacity_l);
      if (reservoir.full && window.confirm(`Ist der Vorratstank jetzt mit ${capacity.toLocaleString("de-DE")} L gefüllt?`)) {
        this._hass.callService("button","press",{entity_id:reservoir.full.entity_id});
      }
    });
    this.shadowRoot.querySelector('[data-action="feed"]')?.addEventListener("click",()=>this.toggle(feeding));
    this.shadowRoot.querySelector('[data-action="maint"]')?.addEventListener("click",()=>this.toggle(maintenance));
    this.shadowRoot.querySelector('[data-action="reset-alarm"]')?.addEventListener("click",()=>{
      if (alarmReset) this._hass.callService("button","press",{entity_id:alarmReset.entity_id});
    });
    this.shadowRoot.querySelectorAll("[data-lamp-reset]").forEach(el=>el.addEventListener("click",()=>{
      const btnId=el.dataset.lampReset;
      if (window.confirm("Wurde der UV-C-Brenner wirklich physisch ersetzt? Dies setzt den Zähler zurück und dokumentiert den Wechsel.")) {
        this._hass.callService("button","press",{entity_id:btnId});
      }
    }));
    this.shadowRoot.querySelector(".values-expand")?.addEventListener("click",()=>{this.detailsOpen=!this.detailsOpen;this.renderCard();});
    this.shadowRoot.querySelector(".tech-expand")?.addEventListener("click",()=>{this.techOpen=!this.techOpen;this.renderCard();});
  }
}

customElements.define("reef-control-card", ReefControlCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type:"reef-control-card",
  name:"Reef Control Card",
  description:"Kompakte Reef-Control-Aquariumkarte"
});
