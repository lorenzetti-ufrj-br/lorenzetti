import { View3D } from "./view_3d.js";
import { renderRZ, renderXY, attachSvgPanZoom } from "./view_2d.js";

const PRESETS = {
  atlas_official: { EMB: "#22C55E", EMEC: "#16A34A", TILE: "#EA580C", HEC: "#D97706", FCAL: "#EAB308", Solenoid: "#0EA5E9", Cryostat: "#94A3B8", Cracks: "#475569", Tracker: "#3B82F6", Other: "#64748B" },
  atlas_classic: { EMB: "#00A3E0", EMEC: "#13B6F0", TILE: "#D64545", HEC: "#F4B740", FCAL: "#7750D8", Solenoid: "#1FA971", Cryostat: "#93A2B2", Cracks: "#495057", Tracker: "#0E2942", Other: "#6C757D" },
  paper_clean: { EMB: "#3B82F6", EMEC: "#60A5FA", TILE: "#EF4444", HEC: "#F59E0B", FCAL: "#8B5CF6", Solenoid: "#10B981", Cryostat: "#CBD5E1", Cracks: "#94A3B8", Tracker: "#334155", Other: "#9CA3AF" },
  grayscale: { EMB: "#495057", EMEC: "#6C757D", TILE: "#212529", HEC: "#343A40", FCAL: "#868E96", Solenoid: "#ADB5BD", Cryostat: "#CED4DA", Cracks: "#DEE2E6", Tracker: "#111827", Other: "#E9ECEF" },
  dark: { EMB: "#38BDF8", EMEC: "#7DD3FC", TILE: "#FB7185", HEC: "#FBBF24", FCAL: "#A78BFA", Solenoid: "#34D399", Cryostat: "#64748B", Cracks: "#475569", Tracker: "#1E293B", Other: "#94A3B8" },
};

const DRAWER_TITLES = {
  controls: "Controls & Appearance",
  events: "HIT / ESD Events",
  export: "Export",
};

const PAGE_INCHES = {
  a4_landscape: [11.69, 8.27],
  a4_portrait: [8.27, 11.69],
  slide_16_9: [13.33, 7.5],
  article_col: [7.0, 4.5],
  square: [8.0, 8.0],
};

function getPageInches(pageKey) {
  if (pageKey === "custom") {
    const w = Math.max(1, Math.min(30, Number(document.getElementById("exp-custom-w")?.value) || 8.0));
    const h = Math.max(1, Math.min(30, Number(document.getElementById("exp-custom-h")?.value) || 8.0));
    return [w, h];
  }
  return PAGE_INCHES[pageKey] || PAGE_INCHES.a4_landscape;
}

const state = {
  view: "3d",
  activeDrawer: null,
  leftDrawerOpen: false,
  geometry: null,
  event: null,
  labelsRZ: [],
  labelsXY: [],
  theme: {
    preset: "atlas_official",
    group_colors: { ...PRESETS.atlas_official },
    volume_colors: {},
    volume_patterns: {},
    group_opacities: {},
    volume_opacities: {},
    hidden_groups: [],
    hidden_volumes: [],
  },
  expandedGroups: {},
};

let view3d = null;
let panZoomRZ = null;
let panZoomXY = null;

function resolveColor(vol, theme) {
  if (theme.hidden_groups.includes(vol.group) || (theme.hidden_volumes || []).includes(vol.name)) return null;
  if ((theme.volume_colors || {})[vol.name]) return theme.volume_colors[vol.name];
  return theme.group_colors[vol.group] || PRESETS[theme.preset]?.[vol.group] || vol.color || "#64748b";
}

function resolveOpacity(vol, theme, globalOpacity) {
  if (theme.volume_opacities && theme.volume_opacities[vol.name] !== undefined) {
    return theme.volume_opacities[vol.name];
  }
  if (theme.group_opacities && theme.group_opacities[vol.group] !== undefined) {
    return theme.group_opacities[vol.group];
  }
  return globalOpacity;
}

function canonicalModuleName(name) {
  return name.replace(/(?:[_-]?(?:side)?(?:a|b|c|pos|neg))$/i, "");
}

function shadeHex(hex, factor) {
  const n = parseInt(hex.replace("#", ""), 16);
  const r = Math.min(255, Math.max(0, Math.round(((n >> 16) & 255) * factor)));
  const g = Math.min(255, Math.max(0, Math.round(((n >> 8) & 255) * factor)));
  const b = Math.min(255, Math.max(0, Math.round((n & 255) * factor)));
  return `#${((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1)}`;
}

function setStatus(leftText) {
  document.getElementById("status-left").textContent = leftText;
}

function activeEvent() {
  const show = document.getElementById("sw-evt-show");
  return (!show || show.checked) ? state.event : null;
}

function refresh3D() {
  if (!state.geometry || !view3d) return;
  const wedgeDeg = Number(document.getElementById("slider-3d-wedge").value);
  const opacity = Number(document.getElementById("slider-3d-opacity").value) / 100;
  const axialCut = document.getElementById("sw-3d-axial").checked;
  const showGrid = document.getElementById("sw-3d-grid").checked;
  const showCellGrid = !!document.getElementById("sw-3d-cell-grid")?.checked;
  const showSolenoid = document.getElementById("sw-3d-solenoid").checked;

  document.getElementById("val-3d-wedge").textContent = `${wedgeDeg}°`;
  document.getElementById("val-3d-opacity").textContent = `${Math.round(opacity * 100)}%`;

  view3d.render(state.geometry, state.theme, { wedgeDeg, opacity, axialCut, showGrid, showCellGrid, showSolenoid }, activeEvent());
  const s = state.geometry.summary;
  setStatus(`${s.detector} v${s.version} · ${s.num_volumes} vols · Wedge ${wedgeDeg}° · Opacity ${Math.round(opacity * 100)}%`);
}

function refreshLabelsUI(listId, labelsArr, rerenderFn) {
  const box = document.getElementById(listId);
  if (!box) return;
  if (!labelsArr.length) {
    box.innerHTML = `<div class="text-muted" style="font-size:.72rem">No labels added. Supports LaTeX with <code>$...$</code>.</div>`;
    return;
  }
  box.innerHTML = "";
  labelsArr.forEach((lbl, idx) => {
    const row = document.createElement("div");
    row.className = "border rounded p-1 d-flex flex-column gap-1";
    row.innerHTML = `
      <div class="d-flex align-items-center gap-1">
        <input type="text" class="form-control form-control-sm lbl-text py-0 px-1" data-idx="${idx}" value="${(lbl.text || "").replace(/"/g, "&quot;")}" placeholder="Text or $LaTeX$" style="font-size:.74rem" />
        <button class="btn btn-outline-danger btn-sm py-0 px-1 lbl-del" data-idx="${idx}" title="Remove" style="font-size:.7rem"><i class="bi bi-x-lg"></i></button>
      </div>
      <div class="d-flex align-items-center gap-1">
        <input type="color" class="form-control form-control-color form-control-sm lbl-color" data-idx="${idx}" value="${lbl.color || "#0E2942"}" title="Text color" style="width:28px;height:22px;padding:1px" />
        <input type="number" class="form-control form-control-sm lbl-size py-0 px-1" data-idx="${idx}" min="8" max="500" value="${lbl.font_size || 13}" title="Font size" style="width:62px;font-size:.72rem" />
        <button class="btn btn-sm py-0 px-2 lbl-bold ${lbl.bold !== false ? "btn-primary" : "btn-outline-secondary"}" data-idx="${idx}" title="Bold" style="font-size:.72rem;font-weight:700">B</button>
        <button class="btn btn-sm py-0 px-2 lbl-italic ${lbl.italic ? "btn-primary" : "btn-outline-secondary"}" data-idx="${idx}" title="Italic" style="font-size:.72rem;font-style:italic">I</button>
      </div>`;
    box.appendChild(row);
  });

  box.querySelectorAll(".lbl-text").forEach((inp) =>
    inp.addEventListener("input", (e) => {
      labelsArr[Number(e.target.dataset.idx)].text = e.target.value;
      rerenderFn();
    })
  );
  box.querySelectorAll(".lbl-color").forEach((inp) =>
    inp.addEventListener("input", (e) => {
      labelsArr[Number(e.target.dataset.idx)].color = e.target.value;
      rerenderFn();
    })
  );
  box.querySelectorAll(".lbl-size").forEach((inp) =>
    inp.addEventListener("input", (e) => {
      labelsArr[Number(e.target.dataset.idx)].font_size = Math.max(8, Math.min(500, Number(e.target.value) || 13));
      rerenderFn();
    })
  );
  box.querySelectorAll(".lbl-bold").forEach((btn) =>
    btn.addEventListener("click", () => {
      const i = Number(btn.dataset.idx);
      labelsArr[i].bold = labelsArr[i].bold === false;
      refreshLabelsUI(listId, labelsArr, rerenderFn);
      rerenderFn();
    })
  );
  box.querySelectorAll(".lbl-italic").forEach((btn) =>
    btn.addEventListener("click", () => {
      const i = Number(btn.dataset.idx);
      labelsArr[i].italic = !labelsArr[i].italic;
      refreshLabelsUI(listId, labelsArr, rerenderFn);
      rerenderFn();
    })
  );
  box.querySelectorAll(".lbl-del").forEach((btn) =>
    btn.addEventListener("click", () => {
      labelsArr.splice(Number(btn.dataset.idx), 1);
      refreshLabelsUI(listId, labelsArr, rerenderFn);
      rerenderFn();
    })
  );
}

function refreshRZLabelsUI() {
  refreshLabelsUI("rz-labels-list", state.labelsRZ, refreshRZ);
}

function refreshXYLabelsUI() {
  refreshLabelsUI("xy-labels-list", state.labelsXY, refreshXY);
}

function refreshRZ() {
  if (!state.geometry) return;
  const opts = {
    symmetry: document.getElementById("sel-rz-sym").value,
    showEta: document.getElementById("sw-rz-eta").checked,
    showCellGrid: !!document.getElementById("sw-rz-cell-grid")?.checked,
    showSolenoid: document.getElementById("sw-rz-solenoid").checked,
    showDims: document.getElementById("sw-rz-dims").checked,
    opacity: Number(document.getElementById("slider-3d-opacity")?.value || 100) / 100,
  };
  renderRZ(document.getElementById("svg-rz"), state.geometry, state.theme, opts, state.labelsRZ, resolveColor, resolveOpacity, activeEvent());
  const s = state.geometry.summary;
  setStatus(`2D R-Z · R_max=${s.rmax_mm} mm · L_Z=${s.lz_mm} mm · Drag labels or click + use arrow keys`);
}

function refreshXY() {
  if (!state.geometry) return;
  const zSlice = Number(document.getElementById("slider-xy-z").value);
  const showPhi = document.getElementById("sw-xy-phi").checked;
  const showCellGrid = !!document.getElementById("sw-xy-cell-grid")?.checked;
  const opacity = Number(document.getElementById("slider-3d-opacity")?.value || 100) / 100;
  document.getElementById("val-xy-z").textContent = `${zSlice} mm`;
  const vols = renderXY(document.getElementById("svg-xy"), state.geometry, state.theme, { zSlice, showPhi, showCellGrid, opacity }, state.labelsXY, resolveColor, resolveOpacity, activeEvent());
  setStatus(`2D X-Y · Z Slice = ${zSlice} mm · ${vols.length} layers intersected`);
}

function refreshActiveView() {
  if (state.view === "3d") refresh3D();
  else if (state.view === "rz") refreshRZ();
  else if (state.view === "xy") refreshXY();
}

function setView(view) {
  state.view = view;
  ["3d", "rz", "xy"].forEach((v) => {
    document.getElementById(`stage-${v}`).classList.toggle("d-none", v !== view);
    document.getElementById(`ctrl-${v}`).classList.toggle("d-none", v !== view);
  });
  document.querySelectorAll("#view-tabs button").forEach((b) => {
    const on = b.dataset.view === view;
    b.className = on ? "btn btn-primary active" : "btn btn-outline-secondary";
  });
  document.querySelectorAll(".gv-rail .rail-btn[data-view]").forEach((b) =>
    b.classList.toggle("active", b.dataset.view === view)
  );
  const viewNames = { "3d": "3D", rz: "2D R-Z", xy: "2D X-Y" };
  const expBadge = document.getElementById("exp-active-view");
  if (expBadge) expBadge.textContent = `Active view: ${viewNames[view] || view}`;

  const defaultFmt = view === "3d" ? "png" : "pdf";
  const expFmt = document.getElementById("exp-fmt");
  if (expFmt) {
    expFmt.value = defaultFmt;
    document.getElementById("exp-dpi-wrap")?.classList.toggle("d-none", defaultFmt !== "png");
  }
  const dockLbl = document.getElementById("dock-export-label");
  if (dockLbl) dockLbl.textContent = defaultFmt.toUpperCase();

  refreshActiveView();
}

function toggleLeftDrawer() {
  const drawer = document.getElementById("gv-drawer-left");
  state.leftDrawerOpen = !state.leftDrawerOpen;
  drawer?.classList.toggle("d-none", !state.leftDrawerOpen);
  if (state.leftDrawerOpen) refreshEvents();
  document.querySelectorAll('.gv-rail .rail-btn[data-drawer="events"]').forEach((b) =>
    b.classList.toggle("active", state.leftDrawerOpen)
  );
}

function toggleDrawer(name) {
  if (name === "events") {
    toggleLeftDrawer();
    return;
  }
  const drawer = document.getElementById("gv-drawer");
  if (state.activeDrawer === name) {
    state.activeDrawer = null;
    drawer.classList.add("d-none");
  } else {
    state.activeDrawer = name;
    drawer.classList.remove("d-none");
    document.getElementById("drawer-title").textContent = DRAWER_TITLES[name] || name;
    drawer.querySelectorAll(".drawer-panel").forEach((p) => p.classList.add("d-none"));
    document.getElementById(`panel-${name}`)?.classList.remove("d-none");
    if (name === "controls") refreshColors();
  }
  document.querySelectorAll('.gv-rail .rail-btn[data-drawer]:not([data-drawer="events"])').forEach((b) =>
    b.classList.toggle("active", b.dataset.drawer === state.activeDrawer)
  );
}

function refreshColors() {
  if (!state.geometry) return;
  const list = document.getElementById("colors-list");
  const globalOpPct = Number(document.getElementById("slider-3d-opacity")?.value || 100);
  list.innerHTML = "";
  for (const g of state.geometry.groups) {
    const visible = !state.theme.hidden_groups.includes(g.name);
    const color = state.theme.group_colors[g.name] || g.color;
    const grpOpPct = state.theme.group_opacities[g.name] !== undefined
      ? Math.round(state.theme.group_opacities[g.name] * 100)
      : globalOpPct;
    const isOpen = !!state.expandedGroups[g.name];

    const card = document.createElement("div");
    card.className = "border rounded p-2";
    const volRows = isOpen
      ? `<div class="mt-2 pt-2 border-top d-flex flex-column gap-1">
          <div class="d-flex align-items-center gap-2 mb-1">
            <span class="text-muted" style="font-size:.7rem;white-space:nowrap">Group Opac.</span>
            <input type="range" class="form-range grp-opacity flex-fill" data-group="${g.name}" min="5" max="100" step="5" value="${grpOpPct}" />
            <span class="grp-op-val text-muted" style="font-size:.7rem;width:30px;text-align:right">${grpOpPct}%</span>
          </div>
          <div class="d-flex gap-1 mb-1">
            <button class="btn btn-outline-primary btn-sm py-0 flex-fill grp-grad" data-group="${g.name}" style="font-size:.72rem">Auto Gradient</button>
            <button class="btn btn-outline-secondary btn-sm py-0 grp-clear" data-group="${g.name}" style="font-size:.72rem">Reset</button>
          </div>
          ${g.volumes.map((vn) => {
            const vc = state.theme.volume_colors[vn] || color;
            const vp = state.theme.volume_patterns[vn] || "solid";
            const vv = !state.theme.hidden_volumes.includes(vn);
            const vOpPct = state.theme.volume_opacities[vn] !== undefined
              ? Math.round(state.theme.volume_opacities[vn] * 100)
              : grpOpPct;
            return `<div class="d-flex flex-column gap-1 py-1 border-top">
              <div class="d-flex align-items-center justify-content-between gap-1">
                <span class="text-truncate" style="font-size:.74rem;max-width:105px" title="${vn}">${vn}</span>
                <div class="d-flex align-items-center gap-1">
                  <input type="color" class="form-control form-control-color form-control-sm vol-color" data-vol="${vn}" value="${vc}" style="width:26px;height:22px;padding:1px" />
                  <select class="form-select form-select-sm vol-pat py-0 px-1" data-vol="${vn}" style="font-size:.7rem;width:68px">
                    <option value="solid" ${vp === "solid" ? "selected" : ""}>Solid</option>
                    <option value="hatch_diag" ${vp === "hatch_diag" ? "selected" : ""}>///</option>
                    <option value="hatch_cross" ${vp === "hatch_cross" ? "selected" : ""}>XXX</option>
                    <option value="hatch_dots" ${vp === "hatch_dots" ? "selected" : ""}>···</option>
                    <option value="gradient" ${vp === "gradient" ? "selected" : ""}>Gradient</option>
                  </select>
                  <input type="checkbox" class="form-check-input vol-vis m-0" data-vol="${vn}" ${vv ? "checked" : ""} />
                </div>
              </div>
              <div class="d-flex align-items-center gap-2">
                <span class="text-muted" style="font-size:.66rem">Opac.</span>
                <input type="range" class="form-range vol-opacity flex-fill" data-vol="${vn}" min="5" max="100" step="5" value="${vOpPct}" />
                <span class="vol-op-val text-muted" style="font-size:.66rem;width:28px;text-align:right">${vOpPct}%</span>
              </div>
            </div>`;
          }).join("")}
        </div>`
      : "";

    card.innerHTML = `
      <div class="d-flex align-items-center justify-content-between">
        <button class="btn btn-link btn-sm p-0 text-decoration-none text-reset grp-toggle d-flex align-items-center gap-1" data-group="${g.name}">
          <i class="bi bi-chevron-${isOpen ? "down" : "right"}" style="font-size:.75rem"></i>
          <span class="small fw-semibold">${g.name} <span class="text-muted">(${g.volumes.length})</span></span>
        </button>
        <div class="d-flex align-items-center gap-2">
          <input type="color" class="form-control form-control-color form-control-sm grp-color" data-group="${g.name}" value="${color}" style="width:30px;height:24px;padding:1px" />
          <input type="checkbox" class="form-check-input grp-vis m-0" data-group="${g.name}" ${visible ? "checked" : ""} />
        </div>
      </div>${volRows}`;
    list.appendChild(card);
  }

  list.querySelectorAll(".grp-toggle").forEach((b) =>
    b.addEventListener("click", () => { state.expandedGroups[b.dataset.group] = !state.expandedGroups[b.dataset.group]; refreshColors(); })
  );
  list.querySelectorAll(".grp-color").forEach((inp) =>
    inp.addEventListener("input", (e) => { state.theme.group_colors[e.target.dataset.group] = e.target.value; refreshActiveView(); })
  );
  list.querySelectorAll(".grp-vis").forEach((sw) =>
    sw.addEventListener("change", (e) => {
      const s = new Set(state.theme.hidden_groups);
      if (e.target.checked) s.delete(e.target.dataset.group); else s.add(e.target.dataset.group);
      state.theme.hidden_groups = [...s];
      refreshActiveView();
    })
  );
  list.querySelectorAll(".grp-grad").forEach((b) =>
    b.addEventListener("click", () => {
      const grp = state.geometry.groups.find((x) => x.name === b.dataset.group);
      if (!grp) return;
      const base = state.theme.group_colors[grp.name] || grp.color;
      const uniqueKeys = [...new Set(grp.volumes.map(canonicalModuleName))];
      const n = Math.max(1, uniqueKeys.length);
      const keyColors = {};
      uniqueKeys.forEach((k, i) => {
        const factor = 1.35 - (0.75 * i) / Math.max(1, n - 1);
        keyColors[k] = shadeHex(base, factor);
      });
      grp.volumes.forEach((vn) => {
        state.theme.volume_colors[vn] = keyColors[canonicalModuleName(vn)];
      });
      refreshColors();
      refreshActiveView();
    })
  );
  list.querySelectorAll(".grp-opacity").forEach((sl) =>
    sl.addEventListener("input", (e) => {
      const pct = Number(e.target.value);
      state.theme.group_opacities[e.target.dataset.group] = pct / 100;
      const lbl = e.target.parentElement.querySelector(".grp-op-val");
      if (lbl) lbl.textContent = `${pct}%`;
      refreshActiveView();
    })
  );
  list.querySelectorAll(".grp-clear").forEach((b) =>
    b.addEventListener("click", () => {
      const grp = state.geometry.groups.find((x) => x.name === b.dataset.group);
      if (!grp) return;
      delete state.theme.group_opacities[grp.name];
      grp.volumes.forEach((vn) => {
        delete state.theme.volume_colors[vn];
        delete state.theme.volume_patterns[vn];
        delete state.theme.volume_opacities[vn];
      });
      refreshColors();
      refreshActiveView();
    })
  );
  list.querySelectorAll(".vol-opacity").forEach((sl) =>
    sl.addEventListener("input", (e) => {
      const pct = Number(e.target.value);
      state.theme.volume_opacities[e.target.dataset.vol] = pct / 100;
      const lbl = e.target.parentElement.querySelector(".vol-op-val");
      if (lbl) lbl.textContent = `${pct}%`;
      refreshActiveView();
    })
  );
  list.querySelectorAll(".vol-color").forEach((inp) =>
    inp.addEventListener("input", (e) => { state.theme.volume_colors[e.target.dataset.vol] = e.target.value; refreshActiveView(); })
  );
  list.querySelectorAll(".vol-pat").forEach((sel) =>
    sel.addEventListener("change", (e) => { state.theme.volume_patterns[e.target.dataset.vol] = e.target.value; refreshActiveView(); })
  );
  list.querySelectorAll(".vol-vis").forEach((sw) =>
    sw.addEventListener("change", (e) => {
      const s = new Set(state.theme.hidden_volumes);
      if (e.target.checked) s.delete(e.target.dataset.vol); else s.add(e.target.dataset.vol);
      state.theme.hidden_volumes = [...s];
      refreshActiveView();
    })
  );
}

async function refreshEvents(eventIdx = null) {
  const info = await (await fetch("/api/events/info")).json();
  const box = document.getElementById("events-content");
  const navBar = document.getElementById("event-nav-bar");
  if (!info.loaded) {
    navBar?.classList.add("d-none");
    const errHtml = info.error
      ? `<div class="alert alert-danger py-1 px-2 mb-2 small">${info.error}</div>`
      : "";
    box.innerHTML = `${errHtml}<div class="text-muted text-center py-3"><i class="bi bi-activity fs-3 d-block mb-1"></i>No HIT/ESD file loaded.</div>`;
    return;
  }
  const idxInp = document.getElementById("inp-evt-idx");
  const minEInp = document.getElementById("inp-evt-min-e");
  const maxIdx = Math.max(0, (info.total_events || 1) - 1);
  const idx = eventIdx !== null ? Math.max(0, Math.min(maxIdx, eventIdx)) : Math.max(0, Math.min(maxIdx, Number(idxInp?.value || 0)));
  const minE = Math.max(0, Number(minEInp?.value || 50));

  if (idxInp) { idxInp.value = String(idx); idxInp.max = String(maxIdx); }
  const totalLbl = document.getElementById("lbl-evt-total");
  if (totalLbl) totalLbl.textContent = `/ ${maxIdx}`;
  navBar?.classList.remove("d-none");

  state.event = await (await fetch(`/api/events/${idx}?min_energy_mev=${minE}`)).json();
  const badge = document.getElementById("badge-event");
  badge.classList.remove("d-none");
  badge.innerHTML = `<i class="bi bi-activity"></i> ${info.source_type} (${info.total_events} evts)`;
  const top = [...(state.event.cells || [])].sort((a, b) => b.energy - a.energy).slice(0, 10);
  box.innerHTML = `<div class="mb-2 fw-semibold">Evt #${idx} · E_tot: ${state.event.total_energy_gev} GeV (${state.event.cells.length} cells)</div>` +
    `<table class="table table-sm mb-0"><thead><tr><th>Layer</th><th>η</th><th>E [MeV]</th></tr></thead><tbody>${top.map((c) => `<tr><td>${c.layer}</td><td>${c.eta.toFixed(2)}</td><td>${c.energy.toFixed(1)}</td></tr>`).join("")}</tbody></table>`;
}

async function triggerExport(payload, statusEl = null) {
  const resp = await fetch("/api/export", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${state.geometry.summary.detector}_${payload.view}.${payload.fmt}`;
  a.click();
  URL.revokeObjectURL(url);
  if (statusEl) statusEl.innerHTML = `<div class="alert alert-success py-1 px-2 mb-0">Downloaded: ${a.download}</div>`;
}

async function init() {
  try {
  state.geometry = await (await fetch("/api/geometry")).json();
  state.labelsRZ = [];
  state.labelsXY = [];
  refreshRZLabelsUI();
  refreshXYLabelsUI();
  const s = state.geometry.summary;
  document.getElementById("badge-detector").innerHTML = `<i class="bi bi-cpu"></i> ${s.detector} v${s.version} · ${s.num_volumes} vols`;

  try {
    view3d = new View3D(document.getElementById("viewport-3d"), document.getElementById("tooltip-3d"), resolveColor, resolveOpacity);
  } catch (webglErr) {
    console.warn("WebGL unavailable:", webglErr);
    view3d = null;
    const vp = document.getElementById("viewport-3d");
    if (vp) {
      vp.innerHTML = `<div class="d-flex flex-column align-items-center justify-content-center h-100 text-muted p-4 text-center">
        <i class="bi bi-exclamation-triangle fs-1 mb-2"></i>
        <div class="fw-semibold mb-1">WebGL 3D unavailable in this tab</div>
        <div class="small">Close duplicate tabs or restart your browser to free WebGL contexts. 2D R-Z and 2D X-Y views continue working normally.</div>
      </div>`;
    }
  }
  panZoomRZ = attachSvgPanZoom(document.getElementById("svg-rz"), 1000, 580);
  panZoomXY = attachSvgPanZoom(document.getElementById("svg-xy"), 800, 580);

  document.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => setView(b.dataset.view)));
  document.querySelectorAll("[data-drawer]").forEach((b) => b.addEventListener("click", () => toggleDrawer(b.dataset.drawer)));
  document.getElementById("btn-close-drawer").addEventListener("click", () => toggleDrawer(state.activeDrawer));
  document.getElementById("btn-close-drawer-left")?.addEventListener("click", () => { if (state.leftDrawerOpen) toggleLeftDrawer(); });
  window.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    if (state.activeDrawer) toggleDrawer(state.activeDrawer);
    if (state.leftDrawerOpen) toggleLeftDrawer();
  });

  // Theme toggle
  document.getElementById("theme-button").addEventListener("click", () => {
    const html = document.documentElement;
    const next = html.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
    html.setAttribute("data-bs-theme", next);
    document.getElementById("theme-icon").className = next === "dark" ? "bi bi-sun" : "bi bi-moon";
  });

  // Floating Dock quick actions
  document.getElementById("dock-align").addEventListener("click", () => view3d?.alignHorizontal());
  document.getElementById("dock-rot-up").addEventListener("click", (e) => view3d?.rotateAroundZ(e.shiftKey ? 5 : 15));
  document.getElementById("dock-rot-down").addEventListener("click", (e) => view3d?.rotateAroundZ(e.shiftKey ? -5 : -15));
  const applyZoom = (zoomIn, fine = false) => {
    const f3d = fine ? 0.95 : 0.85;
    const f2d = fine ? 1.04 : 1.18;
    if (state.view === "3d") view3d?.zoom(zoomIn ? f3d : 1 / f3d);
    else if (state.view === "rz") panZoomRZ?.zoomBy(zoomIn ? f2d : 1 / f2d);
    else if (state.view === "xy") panZoomXY?.zoomBy(zoomIn ? f2d : 1 / f2d);
  };
  document.getElementById("dock-zoom-in").addEventListener("click", (e) => applyZoom(true, e.shiftKey));
  document.getElementById("dock-zoom-out").addEventListener("click", (e) => applyZoom(false, e.shiftKey));
  window.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const tag = document.activeElement?.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    const isPlus = e.code === "Equal" || e.code === "NumpadAdd" || e.key === "+";
    const isMinus = e.code === "Minus" || e.code === "NumpadSubtract" || e.key === "-" || e.key === "_";
    if (!isPlus && !isMinus) return;
    e.preventDefault();
    applyZoom(isPlus, e.shiftKey);
  });
  document.getElementById("dock-reset").addEventListener("click", () => {
    if (state.view === "3d") view3d?.resetCamera();
    else if (state.view === "rz") panZoomRZ?.reset();
    else if (state.view === "xy") panZoomXY?.reset();
  });
  document.getElementById("dock-axial").addEventListener("click", () => {
    const sw = document.getElementById("sw-3d-axial");
    sw.checked = !sw.checked;
    refresh3D();
  });
  document.getElementById("dock-grid").addEventListener("click", () => {
    const sw = document.getElementById("sw-3d-grid");
    sw.checked = !sw.checked;
    refresh3D();
  });
  document.getElementById("dock-controls").addEventListener("click", () => toggleDrawer("controls"));
  const buildExportPayload = (overrides = {}) => {
    const view = state.view;
    const fmt = overrides.fmt || (view === "3d" ? "png" : "pdf");
    const dpi = Number(overrides.dpi || document.getElementById("exp-dpi")?.value || 600);
    const pageSize = overrides.page_size || document.getElementById("exp-page")?.value || "a4_landscape";
    const transparentBg = overrides.transparent_bg !== undefined
      ? overrides.transparent_bg
      : !!document.getElementById("exp-transparent")?.checked;
    const drawing = {
      view,
      symmetry: document.getElementById("sel-rz-sym").value,
      z_slice: Number(document.getElementById("slider-xy-z").value),
      wedge_deg: Number(document.getElementById("slider-3d-wedge").value),
      axial_cut: document.getElementById("sw-3d-axial").checked,
      opacity: Number(document.getElementById("slider-3d-opacity").value) / 100,
      show_solenoid: document.getElementById("sw-3d-solenoid").checked,
      show_eta_rays: !!document.getElementById("sw-rz-eta")?.checked,
      show_cell_grid: view === "3d"
        ? !!document.getElementById("sw-3d-cell-grid")?.checked
        : (view === "rz" ? !!document.getElementById("sw-rz-cell-grid")?.checked : !!document.getElementById("sw-xy-cell-grid")?.checked),
      min_energy_mev: Math.max(0, Number(document.getElementById("inp-evt-min-e")?.value || 50)),
      labels: view === "rz" ? state.labelsRZ : (view === "xy" ? state.labelsXY : []),
      camera_3d: view3d ? view3d.getCameraState() : undefined,
    };
    const [wIn, hIn] = getPageInches(pageSize);
    const payload = {
      view,
      fmt,
      dpi,
      page_size: pageSize,
      custom_width_in: pageSize === "custom" ? wIn : null,
      custom_height_in: pageSize === "custom" ? hIn : null,
      transparent_bg: transparentBg,
      show_title: !!document.getElementById("exp-show-title")?.checked,
      show_axes: !!document.getElementById("exp-show-axes")?.checked,
      show_grid: !!document.getElementById("exp-show-grid")?.checked,
      show_event: !!activeEvent(),
      event_idx: activeEvent() ? Number(document.getElementById("inp-evt-idx")?.value || 0) : null,
      theme: state.theme,
      drawing,
      ...overrides,
    };
    const cropActive = !!document.getElementById("exp-show-crop")?.checked;
    const cropFrame = cropActive ? document.getElementById("export-crop-frame") : null;
    const cropRect = cropFrame ? cropFrame.getBoundingClientRect() : null;

    if (view === "3d" && fmt === "png" && view3d) {
      let cropNorm = null;
      if (cropRect && cropRect.width > 0 && cropRect.height > 0) {
        const cRect = view3d.renderer.domElement.getBoundingClientRect();
        if (cRect.width > 0 && cRect.height > 0) {
          cropNorm = {
            x: Math.max(0, (cropRect.left - cRect.left) / cRect.width),
            y: Math.max(0, (cropRect.top - cRect.top) / cRect.height),
            w: Math.min(1, cropRect.width / cRect.width),
            h: Math.min(1, cropRect.height / cRect.height),
          };
        }
      }
      payload.snapshot_3d_b64 = view3d.captureHighResDataUrl(wIn * dpi, hIn * dpi, transparentBg, cropNorm);
    } else if (view === "rz" && panZoomRZ) {
      payload.view_limits = cropRect ? panZoomRZ.getLimitsForScreenRect(cropRect) : panZoomRZ.getLimits();
    } else if (view === "xy" && panZoomXY) {
      payload.view_limits = cropRect ? panZoomXY.getLimitsForScreenRect(cropRect) : panZoomXY.getLimits();
    }
    return payload;
  };

  document.getElementById("dock-pdf").addEventListener("click", () => {
    const fmt = document.getElementById("exp-fmt")?.value || (state.view === "3d" ? "png" : "pdf");
    triggerExport(buildExportPayload({ fmt }));
  });

  // Controls listeners
  ["slider-3d-wedge", "slider-3d-opacity", "sw-3d-axial", "sw-3d-grid", "sw-3d-cell-grid", "sw-3d-solenoid"].forEach((id) =>
    document.getElementById(id).addEventListener("input", refresh3D)
  );
  ["sel-rz-sym", "sw-rz-eta", "sw-rz-cell-grid", "sw-rz-solenoid", "sw-rz-dims"].forEach((id) =>
    document.getElementById(id).addEventListener("change", refreshRZ)
  );
  document.getElementById("btn-rz-add-label").addEventListener("click", () => {
    state.labelsRZ.push({
      id: `lbl_${Date.now()}`,
      text: "$\\mathrm{Label}$",
      x: 0,
      y: state.geometry.summary.rmax_mm * 0.6,
      font_size: 13,
      color: "#0E2942",
      bold: true,
      italic: false,
    });
    refreshRZLabelsUI();
    refreshRZ();
  });
  document.getElementById("btn-rz-reset-labels").addEventListener("click", () => {
    state.labelsRZ = [];
    refreshRZLabelsUI();
    refreshRZ();
  });
  document.getElementById("slider-xy-z").addEventListener("input", refreshXY);
  document.getElementById("sw-xy-phi").addEventListener("change", refreshXY);
  document.getElementById("sw-xy-cell-grid").addEventListener("change", refreshXY);
  document.getElementById("btn-xy-add-label").addEventListener("click", () => {
    state.labelsXY.push({
      id: `lbl_xy_${Date.now()}`,
      text: "$\\mathrm{Label}$",
      x: 0,
      y: state.geometry.summary.rmax_mm * 0.6,
      font_size: 13,
      color: "#0E2942",
      bold: true,
      italic: false,
    });
    refreshXYLabelsUI();
    refreshXY();
  });
  document.getElementById("btn-xy-reset-labels").addEventListener("click", () => {
    state.labelsXY = [];
    refreshXYLabelsUI();
    refreshXY();
  });
  document.querySelectorAll(".xy-preset").forEach((b) =>
    b.addEventListener("click", () => { document.getElementById("slider-xy-z").value = b.dataset.z; refreshXY(); })
  );
  document.querySelectorAll(".preset-btn").forEach((b) =>
    b.addEventListener("click", () => {
      state.theme.preset = b.dataset.preset;
      state.theme.group_colors = { ...PRESETS[b.dataset.preset] };
      refreshColors();
      refreshActiveView();
    })
  );
  const loadEventPath = async (fp) => {
    if (!fp) return;
    document.getElementById("inp-event-path").value = fp;
    await fetch("/api/events/load", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filepath: fp }),
    });
    await refreshEvents(0);
    refreshActiveView();
  };

  document.getElementById("btn-load-event").addEventListener("click", () =>
    loadEventPath(document.getElementById("inp-event-path").value.trim())
  );
  document.getElementById("btn-evt-prev")?.addEventListener("click", async () => {
    const cur = Number(document.getElementById("inp-evt-idx")?.value || 0);
    await refreshEvents(cur - 1);
    refreshActiveView();
  });
  document.getElementById("btn-evt-next")?.addEventListener("click", async () => {
    const cur = Number(document.getElementById("inp-evt-idx")?.value || 0);
    await refreshEvents(cur + 1);
    refreshActiveView();
  });
  document.getElementById("inp-evt-idx")?.addEventListener("change", async (e) => {
    await refreshEvents(Number(e.target.value || 0));
    refreshActiveView();
  });
  document.getElementById("inp-evt-min-e")?.addEventListener("change", async () => {
    await refreshEvents();
    refreshActiveView();
  });
  document.getElementById("sw-evt-show")?.addEventListener("change", () => refreshActiveView());

  // File Browser Modal (Server Host + Local Machine)
  const fbModal = document.getElementById("file-browser-modal");
  let fbParentPath = null;
  const loadHostDir = async (dirPath = "") => {
    const url = dirPath ? `/api/events/browse?path=${encodeURIComponent(dirPath)}` : "/api/events/browse";
    const data = await (await fetch(url)).json();
    document.getElementById("fb-path-input").value = data.cwd || "";
    fbParentPath = data.parent || null;
    const list = document.getElementById("fb-list");
    list.innerHTML = "";
    if (!data.dirs.length && !data.files.length) {
      list.innerHTML = `<div class="text-muted text-center py-3 small">No subfolders or .root files in this directory.</div>`;
      return;
    }
    for (const d of data.dirs) {
      const row = document.createElement("div");
      row.className = "fb-item";
      row.innerHTML = `<span><i class="bi bi-folder-fill text-warning me-2"></i>${d.name}</span><i class="bi bi-chevron-right text-muted"></i>`;
      row.addEventListener("click", () => loadHostDir(d.path));
      list.appendChild(row);
    }
    for (const f of data.files) {
      const row = document.createElement("div");
      row.className = "fb-item";
      row.innerHTML = `<span><i class="bi bi-file-earmark-binary text-primary me-2"></i>${f.name}</span><span class="text-muted small">${f.size_mb} MB</span>`;
      row.addEventListener("click", async () => {
        fbModal.classList.add("d-none");
        await loadEventPath(f.path);
      });
      list.appendChild(row);
    }
  };

  document.getElementById("btn-browse-event")?.addEventListener("click", () => {
    fbModal?.classList.remove("d-none");
    loadHostDir(document.getElementById("fb-path-input")?.value.trim() || "");
  });
  document.getElementById("btn-close-fb")?.addEventListener("click", () => fbModal?.classList.add("d-none"));
  document.getElementById("fb-btn-up")?.addEventListener("click", () => { if (fbParentPath) loadHostDir(fbParentPath); });
  document.getElementById("fb-btn-go")?.addEventListener("click", () => loadHostDir(document.getElementById("fb-path-input").value.trim()));
  document.getElementById("fb-tab-host")?.addEventListener("click", () => {
    document.getElementById("fb-tab-host").className = "btn btn-primary active";
    document.getElementById("fb-tab-local").className = "btn btn-outline-secondary";
    document.getElementById("fb-pane-host").classList.remove("d-none");
    document.getElementById("fb-pane-local").classList.add("d-none");
  });
  document.getElementById("fb-tab-local")?.addEventListener("click", () => {
    document.getElementById("fb-tab-local").className = "btn btn-primary active";
    document.getElementById("fb-tab-host").className = "btn btn-outline-secondary";
    document.getElementById("fb-pane-local").classList.remove("d-none");
    document.getElementById("fb-pane-host").classList.add("d-none");
  });
  document.getElementById("btn-upload-root")?.addEventListener("click", async () => {
    const inp = document.getElementById("inp-local-root");
    const status = document.getElementById("fb-upload-status");
    if (!inp?.files?.length) {
      if (status) status.innerHTML = `<span class="text-danger">Please choose a .root file first.</span>`;
      return;
    }
    if (status) status.innerHTML = `<span class="text-muted">Uploading...</span>`;
    const file = inp.files[0];
    const resp = await fetch(`/api/events/upload?filename=${encodeURIComponent(file.name)}`, {
      method: "POST",
      headers: { "Content-Type": "application/octet-stream" },
      body: file,
    });
    const info = await resp.json();
    if (info.loaded) {
      document.getElementById("inp-event-path").value = info.file || inp.files[0].name;
      fbModal.classList.add("d-none");
      if (status) status.innerHTML = "";
      await refreshEvents(0);
      refreshActiveView();
    } else if (status) {
      status.innerHTML = `<span class="text-danger">${info.error || "Failed to load uploaded ROOT file."}</span>`;
    }
  });
  const updateCropBox = () => {
    const on = !!document.getElementById("exp-show-crop")?.checked;
    const overlay = document.getElementById("export-crop-overlay");
    const frame = document.getElementById("export-crop-frame");
    const lbl = document.getElementById("export-crop-label");
    if (!overlay || !frame) return;
    overlay.classList.toggle("d-none", !on);
    if (!on) return;

    const stage = document.querySelector(".gv-stage");
    const pageSel = document.getElementById("exp-page");
    const pageKey = pageSel?.value || "a4_landscape";
    const [wIn, hIn] = getPageInches(pageKey);
    const ratio = wIn / hIn;
    const maxW = (stage?.clientWidth || 900) * 0.78;
    const maxH = (stage?.clientHeight || 600) * 0.78;
    let bw = maxW;
    let bh = bw / ratio;
    if (bh > maxH) {
      bh = maxH;
      bw = bh * ratio;
    }
    frame.style.width = `${Math.round(bw)}px`;
    frame.style.height = `${Math.round(bh)}px`;
    if (lbl && pageSel) {
      const optText = pageKey === "custom"
        ? `Custom (${wIn} × ${hIn} in)`
        : (pageSel.options[pageSel.selectedIndex]?.text || pageKey);
      lbl.textContent = `Export Area · ${optText}`;
    }
  };
  document.getElementById("exp-show-crop")?.addEventListener("change", updateCropBox);
  document.getElementById("exp-page")?.addEventListener("change", (e) => {
    document.getElementById("exp-custom-size-wrap")?.classList.toggle("d-none", e.target.value !== "custom");
    updateCropBox();
  });
  document.getElementById("exp-custom-w")?.addEventListener("input", updateCropBox);
  document.getElementById("exp-custom-h")?.addEventListener("input", updateCropBox);
  window.addEventListener("resize", updateCropBox);

  document.getElementById("exp-fmt").addEventListener("change", (e) => {
    const fmt = e.target.value;
    document.getElementById("exp-dpi-wrap").classList.toggle("d-none", fmt !== "png");
    const dockLbl = document.getElementById("dock-export-label");
    if (dockLbl) dockLbl.textContent = fmt.toUpperCase();
  });
  document.getElementById("btn-run-export").addEventListener("click", () =>
    triggerExport(
      buildExportPayload({
        fmt: document.getElementById("exp-fmt").value,
        dpi: Number(document.getElementById("exp-dpi").value || 600),
        page_size: document.getElementById("exp-page").value,
        title: document.getElementById("exp-title").value || null,
        transparent_bg: document.getElementById("exp-transparent").checked,
        show_title: document.getElementById("exp-show-title").checked,
        show_axes: document.getElementById("exp-show-axes").checked,
        show_grid: document.getElementById("exp-show-grid").checked,
        show_legend: document.getElementById("exp-legend").checked,
        show_dimensions: document.getElementById("exp-dims").checked,
      }),
      document.getElementById("exp-status")
    )
  );

  setView(view3d ? "3d" : "rz");
  } catch (err) {
    console.error("GeoView init error:", err);
    setStatus(`Initialization error: ${err?.message || err}`);
  }
}

init();
