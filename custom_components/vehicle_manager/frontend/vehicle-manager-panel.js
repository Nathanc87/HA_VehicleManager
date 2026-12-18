/* Vehicle Manager Home Assistant panel. */

const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[char]));

const today = () => {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
};

class VehicleManagerPanel extends HTMLElement {
  constructor() {
    super();
    this._hass = null;
    this._vehicles = [];
    this._vehicleId = "";
    this._tab = "overview";
    this._loading = false;
    this._error = "";
    this._loaded = false;
    this._editingFuelId = "";
    this._editingMaintenanceId = "";
    this._editingScheduleId = "";
    this._showRotationGuide = false;
    this.attachShadow({ mode: "open" });
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._loaded && !this._loading) this._load();
  }

  async _load() {
    if (!this._hass) return;
    this._loading = true;
    this._render();
    try {
      const result = await this._hass.callWS({ type: "vehicle_manager/get_data" });
      this._vehicles = result.vehicles || [];
      if (!this._vehicleId || !this._vehicles.some(v => v.vehicle_id === this._vehicleId)) {
        this._vehicleId = this._vehicles[0]?.vehicle_id || "";
      }
      this._error = "";
      this._loaded = true;
    } catch (err) {
      this._error = err.message || "Unable to load Vehicle Manager data.";
    } finally {
      this._loading = false;
      this._render();
    }
  }

  get _vehicle() {
    return this._vehicles.find(v => v.vehicle_id === this._vehicleId) || null;
  }

  _money(value) {
    return new Intl.NumberFormat("en-AU", { style: "currency", currency: "AUD" }).format(Number(value || 0));
  }

  _date(value) {
    if (!value) return "—";
    const parsed = new Date(value + "T00:00:00");
    return Number.isNaN(parsed.getTime()) ? esc(value) : parsed.toLocaleDateString("en-AU");
  }

  _render() {
    if (!this.shadowRoot) return;
    const vehicle = this._vehicle;
    this.shadowRoot.innerHTML = `
      <style>
        :host { display:block; color:var(--primary-text-color); }
        .brand { display:flex; align-items:center; gap:12px; }
        .app-icon { width:46px; height:46px; object-fit:contain; flex:none; }
        * { box-sizing:border-box; }
        .page { width:100%; max-width:none; margin:0; padding:24px; }
        header { display:flex; align-items:center; justify-content:space-between; gap:16px; flex-wrap:wrap; margin-bottom:22px; }
        h1 { font-size:26px; font-weight:500; margin:0; }
        h2 { font-size:19px; font-weight:500; margin:0 0 16px; }
        h3 { font-size:16px; font-weight:500; margin:0 0 8px; }
        .muted { color:var(--secondary-text-color); }
        select, input, textarea { width:100%; min-height:42px; border:1px solid var(--divider-color); border-radius:8px; padding:9px 11px; color:var(--primary-text-color); background:var(--card-background-color); font:inherit; }
        textarea { min-height:76px; resize:vertical; }
        label { display:flex; flex-direction:column; gap:6px; font-size:13px; color:var(--secondary-text-color); }
        button { border:0; border-radius:8px; padding:10px 16px; min-height:40px; background:var(--primary-color); color:var(--text-primary-color, white); font:inherit; cursor:pointer; }
        button.secondary { background:var(--secondary-background-color); color:var(--primary-text-color); }
        button:disabled { opacity:.55; cursor:default; }
        .tabs { display:flex; gap:8px; border-bottom:1px solid var(--divider-color); margin-bottom:20px; overflow:auto; }
        .tabs button { background:transparent; color:var(--secondary-text-color); border-radius:8px 8px 0 0; border-bottom:3px solid transparent; white-space:nowrap; }
        .tabs button.active { color:var(--primary-color); border-bottom-color:var(--primary-color); }
        .grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; margin-bottom:22px; }
        .card, .section { background:var(--card-background-color); border:1px solid var(--divider-color); border-radius:12px; padding:18px; }
        .metric { font-size:25px; font-weight:600; margin-top:8px; overflow-wrap:anywhere; }
        .metric-label { color:var(--secondary-text-color); font-size:13px; }
        .columns { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:16px; align-items:start; }
        form { display:grid; grid-template-columns:1fr 1fr; gap:13px; }
        form .wide { grid-column:1/-1; }
        .check { display:flex; align-items:center; flex-direction:row; gap:9px; padding-top:22px; }
        .check input { width:18px; min-height:18px; }
        .form-actions { grid-column:1/-1; display:flex; justify-content:flex-end; }
        .table-wrap { overflow-x:auto; }
        table { width:100%; border-collapse:collapse; font-size:13px; }
        th, td { padding:11px 8px; border-bottom:1px solid var(--divider-color); text-align:left; white-space:nowrap; }
        th { color:var(--secondary-text-color); font-weight:500; }
        .empty { padding:20px 8px; color:var(--secondary-text-color); text-align:center; }
        .notice { padding:13px 15px; border-radius:8px; background:var(--secondary-background-color); margin:12px 0; }
        .error { color:var(--error-color); }
        .status { font-size:13px; color:var(--secondary-text-color); }
        @media(max-width:800px) { .grid { grid-template-columns:repeat(2,minmax(0,1fr)); } .columns { grid-template-columns:1fr; } .page { padding:16px; } }
        @media(max-width:480px) { form { grid-template-columns:1fr; } form .wide,.form-actions { grid-column:1; } }
      </style>
      <div class="page">
        <header>
          <div class="brand"><img class="app-icon" src="/vehicle_manager_panel/vehicle-manager-logo.svg" alt="Vehicle Manager logo"><div><h1>Vehicle Manager</h1><div class="muted">Fuel economy and maintenance</div></div></div>
          <div style="min-width:220px;max-width:320px;flex:1">
            <label>Vehicle
              <select id="vehicle">
                ${this._vehicles.map(v => `<option value="${esc(v.vehicle_id)}" ${v.vehicle_id === this._vehicleId ? "selected" : ""}>${esc(v.name)}</option>`).join("")}
              </select>
            </label>
          </div>
        </header>
        ${this._error ? `<div class="notice error">${esc(this._error)}</div>` : ""}
        ${this._loading ? '<div class="notice">Loading vehicle records…</div>' : ""}
        ${!this._vehicles.length && this._loaded ? '<div class="section"><h2>No vehicles configured</h2><p class="muted">Add a vehicle through Settings → Devices & services → Add integration → Vehicle Manager.</p></div>' : ""}
        ${vehicle ? this._content(vehicle) : ""}
      </div>
    `;
    this.shadowRoot.querySelector("#vehicle")?.addEventListener("change", (event) => {
      this._vehicleId = event.target.value;
      this._render();
    });
    this.shadowRoot.querySelectorAll("[data-tab]").forEach(button => button.addEventListener("click", () => {
      this._tab = button.dataset.tab;
      this._render();
    }));
    this.shadowRoot.querySelector("#fuel-form")?.addEventListener("submit", event => this._submitFuel(event));
    this.shadowRoot.querySelector("#maintenance-form")?.addEventListener("submit", event => this._submitMaintenance(event));
    this.shadowRoot.querySelector("#schedule-form")?.addEventListener("submit", event => this._submitSchedule(event));
    this.shadowRoot.querySelectorAll("[data-edit-trip]").forEach(button => button.addEventListener("click", () => this._editTrip(button.dataset.editTrip,button.dataset.kind)));
    this.shadowRoot.querySelectorAll("[data-delete-trip]").forEach(button => button.addEventListener("click", () => this._deleteTrip(button.dataset.deleteTrip,button.dataset.kind)));
    this.shadowRoot.querySelector("[data-show-rotation]")?.addEventListener("click", () => { this._showRotationGuide = true; this._render(); });
    this.shadowRoot.querySelector("[data-close-rotation]")?.addEventListener("click", () => { this._showRotationGuide = false; this._render(); });
    this.shadowRoot.querySelectorAll("[data-edit-fuel]").forEach(button => button.addEventListener("click", () => this._editFuel(button.dataset.editFuel)));
    this.shadowRoot.querySelectorAll("[data-delete-fuel]").forEach(button => button.addEventListener("click", () => this._deleteFuel(button.dataset.deleteFuel)));
    this.shadowRoot.querySelectorAll("[data-edit-maintenance]").forEach(button => button.addEventListener("click", () => this._editMaintenance(button.dataset.editMaintenance)));
    this.shadowRoot.querySelectorAll("[data-edit-schedule]").forEach(button => button.addEventListener("click", () => this._editSchedule(button.dataset.editSchedule)));
    this.shadowRoot.querySelectorAll("[data-delete-maintenance]").forEach(button => button.addEventListener("click", () => this._deleteMaintenance(button.dataset.deleteMaintenance)));
    this.shadowRoot.querySelectorAll("[data-delete-schedule]").forEach(button => button.addEventListener("click", () => this._deleteSchedule(button.dataset.deleteSchedule)));
    this.shadowRoot.querySelector("#cancel-fuel-edit")?.addEventListener("click", () => { this._editingFuelId = ""; this._render(); });
    this.shadowRoot.querySelector("#cancel-maintenance-edit")?.addEventListener("click", () => { this._editingMaintenanceId = ""; this._render(); });
    this.shadowRoot.querySelector("#cancel-schedule-edit")?.addEventListener("click", () => { this._editingScheduleId = ""; this._render(); });
  }

  _content(v) {
    const tabs = `
      <nav class="tabs">
        <button data-tab="overview" class="${this._tab === "overview" ? "active" : ""}">Overview</button>
        <button data-tab="fuel" class="${this._tab === "fuel" ? "active" : ""}">Fuel</button>
        <button data-tab="maintenance" class="${this._tab === "maintenance" ? "active" : ""}">Maintenance</button>
        <button data-tab="trips" class="${this._tab === "trips" ? "active" : ""}">Trip computer</button>
      </nav>`;
    if (this._tab === "fuel") return tabs + this._fuel(v);
    if (this._tab === "maintenance") return tabs + this._maintenance(v);
    if (this._tab === "trips") return tabs + this._trips(v);
    const economy = this._economy(v.fuel_entries);
    const schedules = v.maintenance_schedules || [];
    return tabs + `
      <div class="grid">
        <div class="card"><div class="metric-label">Odometer</div><div class="metric">${v.odometer == null ? "Unavailable" : Math.round(v.odometer).toLocaleString("en-AU") + " km"}</div><div class="status">${esc(v.odometer_entity || "No source selected")}</div></div>
        <div class="card"><div class="metric-label">Average fuel economy</div><div class="metric">${economy == null ? "—" : economy.toFixed(1) + " L/100 km"}</div><div class="status">Full-to-full calculation</div></div>
        <div class="card"><div class="metric-label">Recorded fuel fills</div><div class="metric">${v.fuel_entries.length}</div><div class="status">Manual and detected entries</div></div>
        <div class="card"><div class="metric-label">Maintenance schedules</div><div class="metric">${schedules.length}</div><div class="status">${v.maintenance_entries.length} completed records</div></div>
      </div>
      <div class="columns">
        <section class="section"><h2>Maintenance schedule</h2>${this._scheduleTable(v)}</section>
        <section class="section"><h2>Recent fuel fills</h2>${this._fuelTable(v, 5)}</section>
      </div>`;
  }


  _trips(v) {
    const trips = [...(v.trips || [])].sort((a,b) => (b.started_at || "").localeCompare(a.started_at || ""));
    const towing = trips.filter(t => t.towing);
    const idleSessions = v.idle_sessions || [];
    const idleFuel = idleSessions.reduce((sum, row) => sum + Number(row.fuel_used_litres || 0), 0);
    const idleMinutes = idleSessions.reduce((sum, row) => sum + Number(row.duration_minutes || 0), 0);
    const average = rows => {
      const valid = rows.filter(t => Number(t.distance_km) > 0 && Number(t.fuel_used_litres) >= 0);
      const km = valid.reduce((s,t) => s + Number(t.distance_km), 0);
      const litres = valid.reduce((s,t) => s + Number(t.fuel_used_litres || 0), 0);
      return km > 0 ? (litres / km * 100).toFixed(1) + " L/100 km" : "—";
    };
    const active = v.active_trip;
    return `
      <div class="grid">
        <div class="card"><div class="metric-label">Trip status</div><div class="metric">${active ? "In progress" : "Stopped"}</div><div class="status">${active ? this._date(active.started_at?.slice(0,10)) + " · " + Number(active.start_odometer).toLocaleString("en-AU") + " km start" : "Waiting for configured engine signal"}</div></div>
        <div class="card"><div class="metric-label">Recorded trips</div><div class="metric">${trips.length}</div><div class="status">Automatically captured</div></div>
        <div class="card"><div class="metric-label">Average economy · towing</div><div class="metric">${average(towing)}</div><div class="status">${towing.length} towing trips</div></div>
        <div class="card"><div class="metric-label">Average economy · not towing</div><div class="metric">${average(trips.filter(t => !t.towing))}</div><div class="status">Non-towing trips</div></div>
        <div class="card"><div class="metric-label">Idle / short-run fuel</div><div class="metric">${idleFuel.toFixed(2)} L</div><div class="status">${idleSessions.length} sessions · ${(idleMinutes / 60).toFixed(1)} hours</div></div>
      </div>
      <section class="section">
        <h2>Trip computer settings</h2>
        <p class="muted">Configure the fuel-rate sensor and engine-running signal in Settings → Devices & services → Vehicle Manager → Configure. Fuel use is integrated from timestamped sensor updates. Samples separated by more than the configured maximum gap are not counted.</p>
        <div class="status">Fuel rate: ${esc(v.trip_settings?.fuel_rate_entity || "Not configured")} · Engine signal: ${esc(v.trip_settings?.engine_entity || "Not configured")} · Trip end delay: ${Number(v.trip_settings?.trip_end_delay || 300)} seconds · Minimum distance: ${Number(v.trip_settings?.min_trip_distance || 1).toFixed(0)} km</div>
        <p class="muted">Engine runs shorter than the minimum distance are excluded from trip history and retained separately in the idle / short-run fuel total.</p>
      </section>
      <section class="section" style="margin-top:16px"><h2>Trip history</h2>
        ${!trips.length ? '<div class="empty">No trips recorded yet. Configure the engine-running and fuel-rate entities to begin automatic capture.</div>' : `
          <div class="table-wrap"><table><thead><tr><th>Start</th><th>Distance</th><th>Duration</th><th>Fuel</th><th>Economy</th><th>Avg speed</th><th>Towing</th><th>Notes</th><th></th></tr></thead><tbody>
          ${trips.map(t => `<tr>
            <td>${esc((t.started_at || "").replace("T"," ").slice(0,16))}</td>
            <td>${t.distance_km == null ? "In progress" : Number(t.distance_km).toFixed(1) + " km"}</td>
            <td>${t.duration_minutes == null ? "—" : Number(t.duration_minutes).toFixed(0) + " min"}</td>
            <td>${Number(t.fuel_used_litres || 0).toFixed(2)} L</td>
            <td>${t.economy_l_per_100km == null ? "—" : Number(t.economy_l_per_100km).toFixed(1) + " L/100 km"}</td>
            <td>${t.average_speed_kmh == null ? "—" : Number(t.average_speed_kmh).toFixed(1) + " km/h"}</td>
            <td>${t.towing ? "Yes" : "No"}</td>
            <td>${esc(t.notes || "")}</td>
            <td><button type="button" class="secondary" data-edit-trip="${esc(t.id)}" data-kind="trip">Edit</button> <button type="button" class="secondary" data-delete-trip="${esc(t.id)}" data-kind="trip">Delete</button></td>
          </tr>`).join("")}
          </tbody></table></div>`}
      </section>
      <section class="section" style="margin-top:16px"><h2>Idle / short-run sessions</h2>
      ${!idleSessions.length ? '<div class="empty">No idle sessions.</div>' : `<div class="table-wrap"><table><thead><tr><th>Start</th><th>Distance</th><th>Fuel</th><th>Actions</th></tr></thead><tbody>
      ${idleSessions.map(t => `<tr><td>${esc((t.started_at || "").replace("T"," ").slice(0,16))}</td><td>${Number(t.distance_km || 0).toFixed(1)} km</td><td>${Number(t.fuel_used_litres || 0).toFixed(2)} L</td><td><button type="button" class="secondary" data-edit-trip="${esc(t.id)}" data-kind="idle">Edit</button> <button type="button" class="secondary" data-delete-trip="${esc(t.id)}" data-kind="idle">Delete</button></td></tr>`).join("")}
      </tbody></table></div>`}`;
  }

  async _editTrip(id,kind) {
    const rows = kind === "idle" ? this._vehicle.idle_sessions : this._vehicle.trips;
    const t = (rows || []).find(row => row.id === id);
    if (!t) return;
    const start = prompt("Start date/time (ISO 8601)",t.started_at || "");
    if (start === null) return;
    const end = prompt("End date/time (ISO 8601)",t.ended_at || "");
    if (end === null) return;
    const startKm = prompt("Start odometer (km); blank if unknown",t.start_odometer ?? "");
    if (startKm === null) return;
    const endKm = prompt("End odometer (km); blank if unknown",t.end_odometer ?? "");
    if (endKm === null) return;
    const fuel = prompt("Fuel consumed (L)",t.fuel_used_litres ?? 0);
    if (fuel === null) return;
    const notes = prompt("Notes",t.notes || "");
    if (notes === null) return;
    const towing = kind === "trip" ? confirm("Was this trip towing? Select OK for yes, Cancel for no.") : false;
    const payload = {vehicle_id:this._vehicleId,trip_id:id,record_type:kind,started_at:start,ended_at:end,fuel_used_litres:Number(fuel),notes};
    if (startKm.trim() !== "") payload.start_odometer=Number(startKm);
    if (endKm.trim() !== "") payload.end_odometer=Number(endKm);
    if (kind === "trip") payload.towing=towing;
    if (!Number.isFinite(payload.fuel_used_litres) || payload.fuel_used_litres < 0 || (startKm.trim() !== "" && !Number.isFinite(payload.start_odometer)) || (endKm.trim() !== "" && !Number.isFinite(payload.end_odometer))) {
      alert("Invalid numeric value."); return;
    }
    await this._action("update_trip",payload,null);
  }

  async _deleteTrip(id,kind) {
    if (!confirm("Permanently delete this " + (kind === "idle" ? "idle session" : "trip") + "?")) return;
    await this._action("delete_trip",{vehicle_id:this._vehicleId,trip_id:id,record_type:kind},null);
  }

  _economy(entries) {
    const sorted = [...entries].sort((a,b) => a.odometer - b.odometer);
    const full = sorted.map((row,i) => row.full_tank ? i : -1).filter(i => i >= 0);
    let litres = 0, distance = 0;
    for (let i=1;i<full.length;i++) {
      const a=full[i-1], b=full[i];
      const km=Number(sorted[b].odometer)-Number(sorted[a].odometer);
      if(km>0) {
        distance += km;
        litres += sorted.slice(a+1,b+1).reduce((sum,row)=>sum+Number(row.litres||0),0);
      }
    }
    return distance > 0 ? litres / distance * 100 : null;
  }

  _fuel(v) {
    const editing = v.fuel_entries.find(r => r.id === this._editingFuelId);
    return `
      <div class="columns">
        <section class="section">
          <h2>${editing ? "Edit fuel entry" : "Record fuel fill"}</h2>
          <form id="fuel-form">
            <label>Date<input name="date" type="date" value="${esc(editing?.date || today())}" required></label>
            <label>Odometer (km)<input name="odometer" type="number" min="0" step="0.1" value="${esc(editing?.odometer ?? (v.odometer ?? ""))}" required></label>
            <label>Litres<input name="litres" type="number" min="0.01" step="0.01" value="${esc(editing?.litres ?? "")}" required></label>
            <label class="wide">Fuel station<input name="station" type="text" placeholder="Optional" value="${esc(editing?.station || "")}"></label>
            <label class="check wide"><input name="full_tank" type="checkbox" ${editing ? (editing.full_tank ? "checked" : "") : "checked"}> Filled tank completely</label>
            <div class="form-actions"><button type="submit">${editing ? "Update fuel entry" : "Save fuel entry"}</button>${editing ? '<button type="button" class="secondary" id="cancel-fuel-edit">Cancel</button>' : ""}</div>
          </form>
        </section>
        <section class="section"><h2>Fuel summary</h2>
          <div class="grid" style="grid-template-columns:1fr 1fr">
            <div><div class="metric-label">Average economy</div><div class="metric">${this._economy(v.fuel_entries) == null ? "—" : this._economy(v.fuel_entries).toFixed(1) + " L/100 km"}</div></div>
            <div><div class="metric-label">Recorded fills</div><div class="metric">${v.fuel_entries.length}</div></div>
          </div>
          <p class="muted">Automatic detection is enabled when a fuel-level sensor is configured. A rise of at least the configured threshold must remain stable for the configured period before a fill is recorded. Detected entries are estimates and can be edited or deleted below. For accurate full-to-full economy, mark only genuinely full fills as full.</p>
        </section>
      </div>
      <section class="section" style="margin-top:16px"><h2>Fuel history</h2>${this._fuelTable(v)}</section>`;
  }

  _maintenance(v) {
    return `
      <div class="columns">
        <section class="section">
          <h2>${this._editingMaintenanceId ? "Edit completed maintenance" : "Record completed maintenance"}</h2>
          <form id="maintenance-form">
            <input type="hidden" name="record_id" value="${esc(this._editingMaintenanceId)}">
            <label class="wide">Work performed<input name="item" type="text" placeholder="e.g. Engine oil and filter" value="${esc(this._editingMaintenanceId ? (v.maintenance_entries.find(r => r.id === this._editingMaintenanceId)?.item || "") : "")}" required></label>
            <label class="wide">Link to maintenance schedule<select name="schedule_id"><option value="">Not linked</option>${v.maintenance_schedules.map(s => {
              const current = v.maintenance_entries.find(r => r.id === this._editingMaintenanceId);
              return `<option value="${esc(s.id)}" ${current?.schedule_id === s.id ? "selected" : ""}>${esc(s.item)}</option>`;
            }).join("")}</select></label>
            <label>Date<input name="date" type="date" value="${esc(this._editingMaintenanceId ? (v.maintenance_entries.find(r => r.id === this._editingMaintenanceId)?.date || today()) : today())}" required></label>
            <label>Odometer (km)<input name="odometer" type="number" min="0" step="0.1" value="${esc(this._editingMaintenanceId ? (v.maintenance_entries.find(r => r.id === this._editingMaintenanceId)?.odometer ?? "") : (v.odometer ?? ""))}" required></label>
            <label>Cost (AUD)<input name="cost" type="number" min="0" step="0.01" value="${esc(this._editingMaintenanceId ? (v.maintenance_entries.find(r => r.id === this._editingMaintenanceId)?.cost ?? 0) : 0)}"></label>
            <label class="wide">Notes<textarea name="notes" placeholder="Parts, workshop, details…">${esc(this._editingMaintenanceId ? (v.maintenance_entries.find(r => r.id === this._editingMaintenanceId)?.notes || "") : "")}</textarea></label>
            <div class="form-actions"><button type="submit">${this._editingMaintenanceId ? "Update maintenance record" : "Save maintenance record"}</button>${this._editingMaintenanceId ? '<button type="button" class="secondary" id="cancel-maintenance-edit">Cancel</button>' : ""}</div>
          </form>
        </section>
        <section class="section">
          <h2>${this._editingScheduleId ? "Edit maintenance schedule" : "Set maintenance schedule"}</h2>
          <form id="schedule-form">
            <input type="hidden" name="schedule_id" value="${esc(this._editingScheduleId)}">
            <label class="wide">Maintenance item<input name="item" type="text" placeholder="e.g. Engine oil and filter" value="${esc(this._editingScheduleId ? (v.maintenance_schedules.find(s => s.id === this._editingScheduleId)?.item || "") : "")}" required></label>
            <label>Interval (km)<input name="interval_km" type="number" min="1" step="1" placeholder="e.g. 15000" value="${esc(this._editingScheduleId ? (v.maintenance_schedules.find(s => s.id === this._editingScheduleId)?.interval_km ?? "") : "")}"></label>
            <label>Interval (days)<input name="interval_days" type="number" min="1" step="1" placeholder="e.g. 365" value="${esc(this._editingScheduleId ? (v.maintenance_schedules.find(s => s.id === this._editingScheduleId)?.interval_days ?? "") : "")}"></label>
            <div class="form-actions"><button type="submit">${this._editingScheduleId ? "Update schedule" : "Save schedule"}</button>${this._editingScheduleId ? '<button type="button" class="secondary" id="cancel-schedule-edit">Cancel</button>' : ""}</div>
          </form>
          <p class="muted">Set one interval or both. When both are set, the earlier due point applies. Link each completed service to its schedule. The latest linked record supplies the starting odometer and date for the next due calculation.</p>
        </section>
      </div>
      <section class="section" style="margin-top:16px"><h2>Maintenance schedules</h2>${this._scheduleTable(v)}</section>
      <section class="section" style="margin-top:16px"><h2>Service history</h2>${this._maintenanceTable(v)}</section>`;
  }

  _fuelTable(v, limit = null) {
    const rows = [...v.fuel_entries].sort((a,b)=>(b.date||"").localeCompare(a.date||"") || b.odometer-a.odometer);
    const shown = limit ? rows.slice(0,limit) : rows;
    if (!shown.length) return '<div class="empty">No fuel entries recorded yet.</div>';
    return `<div class="table-wrap"><table><thead><tr><th>Date</th><th>Odometer</th><th>Litres</th><th>Station</th><th>Full tank</th><th>Source</th><th>Fuel level</th><th>Actions</th></tr></thead><tbody>${shown.map(r=>{
      return `<tr><td>${this._date(r.date)}</td><td>${Number(r.odometer).toLocaleString("en-AU")} km</td><td>${Number(r.litres).toFixed(2)} L</td><td>${esc(r.station || "—")}</td><td>${r.full_tank ? "Yes" : "No"}</td><td>${r.source === "automatic" ? "Automatic" : "Manual"}</td><td>${r.source === "automatic" && r.fuel_level_before != null ? `${Number(r.fuel_level_before).toFixed(1)}% → ${Number(r.fuel_level_after).toFixed(1)}%` : "—"}</td><td><button type="button" class="secondary" data-edit-fuel="${esc(r.id)}">Edit</button> <button type="button" class="secondary" data-delete-fuel="${esc(r.id)}">Delete</button></td></tr>`;
    }).join("")}</tbody></table></div>`;
  }

  _scheduleTable(v) {
    if (!v.maintenance_schedules.length) return '<div class="empty">No maintenance schedules configured.</div>';
    const history = v.maintenance_entries || [];
    return `<div class="table-wrap"><table><thead><tr><th>Item</th><th>Interval</th><th>Last completed</th><th>Next due</th><th>Status</th><th>Actions</th></tr></thead><tbody>${v.maintenance_schedules.map(s=>{
      const linked = history.filter(r => r.schedule_id === s.id || (!r.schedule_id && r.item.toLowerCase() === s.item.toLowerCase()));
      const last = linked.sort((a,b)=>(b.date||"").localeCompare(a.date||"") || Number(b.odometer||0)-Number(a.odometer||0))[0];
      const interval=[s.interval_km ? Number(s.interval_km).toLocaleString("en-AU")+" km" : "",s.interval_days ? s.interval_days+" days" : ""].filter(Boolean).join(" / ") || "—";
      const dueKm = last && s.interval_km ? Number(last.odometer) + Number(s.interval_km) : null;
      const remaining = dueKm !== null && v.odometer != null ? dueKm - Number(v.odometer) : null;
      const dueDate = last && s.interval_days ? new Date(new Date(last.date+"T00:00:00").getTime()+Number(s.interval_days)*86400000).toISOString().slice(0,10) : null;
      const kmText = dueKm === null ? "—" : dueKm.toLocaleString("en-AU",{maximumFractionDigits:0})+" km";
      const status = !last ? "No completion linked" : remaining !== null ? (remaining < 0 ? Math.abs(Math.round(remaining)).toLocaleString("en-AU")+" km overdue" : Math.round(remaining).toLocaleString("en-AU")+" km remaining") : (dueDate ? "Due "+this._date(dueDate) : "—");
      const lastText = last ? this._date(last.date)+" · "+Number(last.odometer).toLocaleString("en-AU")+" km" : "Not recorded";
      const dueText = [kmText, dueDate ? this._date(dueDate) : ""].filter(x=>x!=="—" && x!=="").join(" / ") || "—";
      const infoButton = s.item.trim().toLowerCase() === "tyre rotation" ? `<button type="button" class="secondary" data-show-rotation title="Show five-tyre rotation guide">ⓘ Info</button>` : "";
      return `<tr><td>${esc(s.item)}</td><td>${interval}</td><td>${lastText}</td><td>${dueText}</td><td>${status}</td><td><button type="button" class="secondary" data-edit-schedule="${esc(s.id)}">Edit</button> <button type="button" class="secondary" data-delete-schedule="${esc(s.id)}">Delete</button> ${infoButton}</td></tr>`;
    }).join("")}</tbody></table></div>${this._showRotationGuide ? `<div role="dialog" aria-modal="true" style="position:fixed;inset:0;z-index:1000;background:rgba(0,0,0,.72);display:flex;align-items:center;justify-content:center;padding:20px"><div style="background:var(--card-background-color);border-radius:14px;padding:16px;max-width:900px;width:100%;max-height:95vh;overflow:auto"><div style="display:flex;justify-content:space-between;align-items:center"><h2>Tyre Rotation · Five-tyre pattern</h2><button type="button" class="secondary" data-close-rotation>Close</button></div><img src="/vehicle_manager_panel/tyre-rotation-guide.svg" alt="Five-tyre rotation diagram" style="width:100%;height:auto;max-height:78vh;object-fit:contain"></div></div>` : ""}`;
  }

  _maintenanceTable(v) {
    const rows=[...v.maintenance_entries].sort((a,b)=>(b.date||"").localeCompare(a.date||"")||b.odometer-a.odometer);
    if(!rows.length) return '<div class="empty">No completed maintenance recorded yet.</div>';
    return `<div class="table-wrap"><table><thead><tr><th>Date</th><th>Work</th><th>Odometer</th><th>Cost</th><th>Linked schedule</th><th>Notes</th><th></th></tr></thead><tbody>${rows.map(r=>{ const linked=v.maintenance_schedules.find(s=>s.id===r.schedule_id); return `<tr><td>${this._date(r.date)}</td><td>${esc(r.item)}</td><td>${Number(r.odometer).toLocaleString("en-AU")} km</td><td>${this._money(r.cost)}</td><td>${esc(linked?.item || "—")}</td><td></td><td>${esc(r.notes || "—")}</td><td><button type="button" class="secondary" data-edit-maintenance="${esc(r.id)}">Edit</button> <button type="button" class="secondary" data-delete-maintenance="${esc(r.id)}">Delete</button></td></tr>`; }).join("")}</tbody></table></div>`;
  }

  async _submitFuel(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form).entries());
    const payload = {
      vehicle_id: this._vehicleId, date: data.date,
      odometer: Number(data.odometer), litres: Number(data.litres),
      station: data.station || "",
      full_tank: form.elements.full_tank.checked,
    };
    const editing = this._editingFuelId;
    if (editing) {
      payload.record_id = editing;
      this._editingFuelId = "";
    }
    await this._action(editing ? "update_fuel" : "add_fuel", payload, form);
  }

  _editFuel(id) {
    this._editingFuelId = id;
    this._tab = "fuel";
    this._render();
    this.shadowRoot.querySelector("#fuel-form")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async _deleteFuel(id) {
    const record = this._vehicle?.fuel_entries.find(row => row.id === id);
    if (!record || !window.confirm(`Delete this fuel entry (${Number(record.litres).toFixed(2)} L on ${this._date(record.date)})? This cannot be undone.`)) return;
    await this._action("delete_fuel", { vehicle_id: this._vehicleId, record_id: id }, null);
  }

  async _submitMaintenance(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form).entries());
    const payload = {
      vehicle_id: this._vehicleId, item: data.item.trim(),
      date: data.date, odometer: Number(data.odometer),
      cost: Number(data.cost || 0), notes: data.notes || "",
      schedule_id: data.schedule_id || null,
    };
    if (this._editingMaintenanceId) {
      payload.record_id = this._editingMaintenanceId;
      this._editingMaintenanceId = "";
      await this._action("update_maintenance", payload, form);
    } else {
      await this._action("add_maintenance", payload, form);
    }
  }

  async _submitSchedule(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form).entries());
    const payload = { vehicle_id: this._vehicleId, item: data.item.trim() };
    if (this._editingScheduleId) payload.schedule_id = this._editingScheduleId;
    if (data.interval_km) payload.interval_km = Number(data.interval_km);
    if (data.interval_days) payload.interval_days = Number(data.interval_days);
    payload.rotation_pattern = data.rotation_pattern || "";
    if (!payload.interval_km && !payload.interval_days) {
      this._error = "Enter a kilometre interval, a day interval, or both.";
      this._render();
      return;
    }
    const editing = this._editingScheduleId;
    this._editingScheduleId = "";
    await this._action(editing ? "update_maintenance_schedule" : "set_maintenance_schedule", payload, form);
  }

  _editMaintenance(id) {
    this._editingMaintenanceId = id;
    this._tab = "maintenance";
    this._render();
    this.shadowRoot.querySelector("#maintenance-form")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  _editSchedule(id) {
    this._editingScheduleId = id;
    this._tab = "maintenance";
    this._render();
    this.shadowRoot.querySelector("#schedule-form")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async _deleteMaintenance(id) {
    const record = this._vehicle?.maintenance_entries.find(row => row.id === id);
    if (!record || !window.confirm(`Delete the completed maintenance record "${record.item}"? This cannot be undone.`)) return;
    await this._action("delete_maintenance", { vehicle_id: this._vehicleId, record_id: id }, null);
  }

  async _deleteSchedule(id) {
    const schedule = this._vehicle?.maintenance_schedules.find(row => row.id === id);
    if (!schedule || !window.confirm(`Delete the schedule "${schedule.item}"? Completed history will be kept but unlinked from this schedule.`)) return;
    await this._action("delete_maintenance_schedule", { vehicle_id: this._vehicleId, schedule_id: id }, null);
  }

  async _action(service, payload, form) {
    try {
      await this._hass.callService("vehicle_manager", service, payload);
      if (form) form.reset();
      this._error = "";
      await this._load();
    } catch (err) {
      this._error = err.message || "Unable to save the record.";
      this._render();
    }
  }
}

if (!customElements.get("vehicle-manager-panel")) {
  customElements.define("vehicle-manager-panel", VehicleManagerPanel);
}
