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
  controls: "Controles da Vista",
  colors: "Cores & Módulos",
  events: "Eventos HIT / ESD",
  export: "Exportação Vetorial",
};

const state = {
  view: "3d",
  activeDrawer: null,
  geometry: null,
  event: null,
  labelsRZ: [],
  theme: {
    preset: "atlas_official",
    group_colors: { ...PRESETS.atlas_official },
    volume_colors: {},
    volume_patterns: {},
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

function refresh3D() {
  if (!state.geometry || !view3d) return;
  const wedgeDeg = Number(document.getElementById("slider-3d-wedge").value);
  const opacity = Number(document.getElementById("slider-3d-opacity").value) / 100;
  const axialCut = document.getElementById("sw-3d-axial").checked;
  const showGrid = document.getElementById("sw-3d-grid").checked;
  const showSolenoid = document.getElementById("sw-3d-solenoid").checked;

  document.getElementById("val-3d-wedge").textContent = `${wedgeDeg}°`;
  document.getElementById("val-3d-opacity").textContent = `${Math.round(opacity * 100)}%`;

  view3d.render(state.geometry, state.theme, { wedgeDeg, opacity, axialCut, showGrid, showSolenoid }, state.event);
  const s = state.geometry.summary;
  setStatus(`${s.detector} v${s.version} · ${s.num_volumes} vols · Wedge ${wedgeDeg}° · Opacidade ${Math.round(opacity * 100)}%`);
}

function refreshRZ() {
  if (!state.geometry) return;
  const opts = {
    symmetry: document.getElementById("sel-rz-sym").value,
    showEta: document.getElementById("sw-rz-eta").checked,
    showSolenoid: document.getElementById("sw-rz-solenoid").checked,
    showDims: document.getElementById("sw-rz-dims").checked,
  };
  renderRZ(document.getElementById("svg-rz"), state.geometry, state.theme, opts, state.labelsRZ, resolveColor);
  const s = state.geometry.summary;
  setStatus(`2D R-Z · R_max=${s.rmax_mm} mm · L_Z=${s.lz_mm} mm · Arraste textos com o mouse`);
}

function refreshXY() {
  if (!state.geometry) return;
  const zSlice = Number(document.getElementById("slider-xy-z").value);
  const showPhi = document.getElementById("sw-xy-phi").checked;
  document.getElementById("val-xy-z").textContent = `${zSlice} mm`;
  const vols = renderXY(document.getElementById("svg-xy"), state.geometry, state.theme, { zSlice, showPhi }, resolveColor);
  setStatus(`2D X-Y · Fatia Z = ${zSlice} mm · ${vols.length} camadas interceptadas`);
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
  if (expBadge) expBadge.textContent = `Vista ativa: ${viewNames[view] || view}`;
  refreshActiveView();
}

function toggleDrawer(name) {
  const drawer = document.getElementById("gv-drawer");
  if (state.activeDrawer === name) {
    state.activeDrawer = null;
    drawer.classList.add("d-none");
  } else {
    state.activeDrawer = name;
    drawer.classList.remove("d-none");
    document.getElementById("drawer-title").textContent = DRAWER_TITLES[name] || name;
    document.querySelectorAll(".drawer-panel").forEach((p) => p.classList.add("d-none"));
    document.getElementById(`panel-${name}`)?.classList.remove("d-none");
    if (name === "colors") refreshColors();
    if (name === "events") refreshEvents();
  }
  document.querySelectorAll(".gv-rail .rail-btn[data-drawer]").forEach((b) =>
    b.classList.toggle("active", b.dataset.drawer === state.activeDrawer)
  );
}

function refreshColors() {
  if (!state.geometry) return;
  const list = document.getElementById("colors-list");
  list.innerHTML = "";
  for (const g of state.geometry.groups) {
    const visible = !state.theme.hidden_groups.includes(g.name);
    const color = state.theme.group_colors[g.name] || g.color;
    const isOpen = !!state.expandedGroups[g.name];

    const card = document.createElement("div");
    card.className = "border rounded p-2";
    const volRows = isOpen
      ? `<div class="mt-2 pt-2 border-top d-flex flex-column gap-1">
          <div class="d-flex gap-1 mb-1">
            <button class="btn btn-outline-primary btn-sm py-0 flex-fill grp-grad" data-group="${g.name}" style="font-size:.72rem">Degradê Auto</button>
            <button class="btn btn-outline-secondary btn-sm py-0 grp-clear" data-group="${g.name}" style="font-size:.72rem">Reset</button>
          </div>
          ${g.volumes.map((vn) => {
            const vc = state.theme.volume_colors[vn] || color;
            const vp = state.theme.volume_patterns[vn] || "solid";
            const vv = !state.theme.hidden_volumes.includes(vn);
            return `<div class="d-flex align-items-center justify-content-between gap-1">
              <span class="text-truncate" style="font-size:.74rem;max-width:105px" title="${vn}">${vn}</span>
              <div class="d-flex align-items-center gap-1">
                <input type="color" class="form-control form-control-color form-control-sm vol-color" data-vol="${vn}" value="${vc}" style="width:26px;height:22px;padding:1px" />
                <select class="form-select form-select-sm vol-pat py-0 px-1" data-vol="${vn}" style="font-size:.7rem;width:68px">
                  <option value="solid" ${vp === "solid" ? "selected" : ""}>Sólido</option>
                  <option value="hatch_diag" ${vp === "hatch_diag" ? "selected" : ""}>///</option>
                  <option value="hatch_cross" ${vp === "hatch_cross" ? "selected" : ""}>XXX</option>
                  <option value="hatch_dots" ${vp === "hatch_dots" ? "selected" : ""}>···</option>
                  <option value="gradient" ${vp === "gradient" ? "selected" : ""}>Degradê</option>
                </select>
                <input type="checkbox" class="form-check-input vol-vis m-0" data-vol="${vn}" ${vv ? "checked" : ""} />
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
  list.querySelectorAll(".grp-clear").forEach((b) =>
    b.addEventListener("click", () => {
      const grp = state.geometry.groups.find((x) => x.name === b.dataset.group);
      if (!grp) return;
      grp.volumes.forEach((vn) => {
        delete state.theme.volume_colors[vn];
        delete state.theme.volume_patterns[vn];
      });
      refreshColors();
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

async function refreshEvents() {
  const info = await (await fetch("/api/events/info")).json();
  const box = document.getElementById("events-content");
  if (!info.loaded) {
    box.innerHTML = `<div class="text-muted text-center py-3"><i class="bi bi-activity fs-3 d-block mb-1"></i>Nenhum arquivo HIT/ESD carregado.</div>`;
    return;
  }
  state.event = await (await fetch("/api/events/0")).json();
  document.getElementById("slider-3d-opacity").value = "30";
  const badge = document.getElementById("badge-event");
  badge.classList.remove("d-none");
  badge.innerHTML = `<i class="bi bi-activity"></i> ${info.source_type} (${info.total_events} evts)`;
  const top = [...(state.event.cells || [])].sort((a, b) => b.energy - a.energy).slice(0, 10);
  box.innerHTML = `<div class="mb-2 fw-semibold">E_tot: ${state.event.total_energy_gev} GeV (${state.event.cells.length} células)</div>` +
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
  if (statusEl) statusEl.innerHTML = `<div class="alert alert-success py-1 px-2 mb-0">Baixado: ${a.download}</div>`;
}

async function init() {
  state.geometry = await (await fetch("/api/geometry")).json();
  state.labelsRZ = structuredClone(state.geometry.default_labels || []);
  const s = state.geometry.summary;
  document.getElementById("badge-detector").innerHTML = `<i class="bi bi-cpu"></i> ${s.detector} v${s.version} · ${s.num_volumes} vols`;

  view3d = new View3D(document.getElementById("viewport-3d"), document.getElementById("tooltip-3d"), resolveColor);
  panZoomRZ = attachSvgPanZoom(document.getElementById("svg-rz"), 1200, 720);
  panZoomXY = attachSvgPanZoom(document.getElementById("svg-xy"), 900, 720);

  document.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => setView(b.dataset.view)));
  document.querySelectorAll("[data-drawer]").forEach((b) => b.addEventListener("click", () => toggleDrawer(b.dataset.drawer)));
  document.getElementById("btn-close-drawer").addEventListener("click", () => toggleDrawer(state.activeDrawer));
  window.addEventListener("keydown", (e) => { if (e.key === "Escape" && state.activeDrawer) toggleDrawer(state.activeDrawer); });

  // Theme toggle
  document.getElementById("theme-button").addEventListener("click", () => {
    const html = document.documentElement;
    const next = html.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
    html.setAttribute("data-bs-theme", next);
    document.getElementById("theme-icon").className = next === "dark" ? "bi bi-sun" : "bi bi-moon";
  });

  // Floating Dock quick actions
  document.getElementById("dock-align").addEventListener("click", () => view3d.alignHorizontal());
  document.getElementById("dock-rot-up").addEventListener("click", (e) => view3d.rotateAroundZ(e.shiftKey ? 5 : 15));
  document.getElementById("dock-rot-down").addEventListener("click", (e) => view3d.rotateAroundZ(e.shiftKey ? -5 : -15));
  document.getElementById("dock-reset").addEventListener("click", () => {
    if (state.view === "3d") view3d.resetCamera();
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
    const fmt = overrides.fmt || "pdf";
    const drawing = {
      view,
      symmetry: document.getElementById("sel-rz-sym").value,
      z_slice: Number(document.getElementById("slider-xy-z").value),
      wedge_deg: Number(document.getElementById("slider-3d-wedge").value),
      axial_cut: document.getElementById("sw-3d-axial").checked,
      opacity: Number(document.getElementById("slider-3d-opacity").value) / 100,
      show_solenoid: document.getElementById("sw-3d-solenoid").checked,
      labels: view === "rz" ? state.labelsRZ : [],
      camera_3d: view3d ? view3d.getCameraState() : undefined,
    };
    const payload = {
      view,
      fmt,
      theme: state.theme,
      drawing,
      ...overrides,
    };
    if (view === "3d" && fmt === "png" && view3d) payload.snapshot_3d_b64 = view3d.captureHighResDataUrl();
    else if (view === "rz" && panZoomRZ) payload.view_limits = panZoomRZ.getLimits();
    else if (view === "xy" && panZoomXY) payload.view_limits = panZoomXY.getLimits();
    return payload;
  };

  document.getElementById("dock-pdf").addEventListener("click", () =>
    triggerExport(buildExportPayload({ fmt: "pdf" }))
  );

  // Controls listeners
  ["slider-3d-wedge", "slider-3d-opacity", "sw-3d-axial", "sw-3d-grid", "sw-3d-solenoid"].forEach((id) =>
    document.getElementById(id).addEventListener("input", refresh3D)
  );
  ["sel-rz-sym", "sw-rz-eta", "sw-rz-solenoid", "sw-rz-dims"].forEach((id) =>
    document.getElementById(id).addEventListener("change", refreshRZ)
  );
  document.getElementById("btn-rz-add-label").addEventListener("click", () => {
    state.labelsRZ.push({ id: `lbl_${Date.now()}`, text: "Novo Texto", x: 0, y: state.geometry.summary.rmax_mm * 0.6 });
    refreshRZ();
  });
  document.getElementById("btn-rz-reset-labels").addEventListener("click", () => {
    state.labelsRZ = structuredClone(state.geometry.default_labels || []);
    refreshRZ();
  });
  document.getElementById("slider-xy-z").addEventListener("input", refreshXY);
  document.getElementById("sw-xy-phi").addEventListener("change", refreshXY);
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
  document.getElementById("btn-load-event").addEventListener("click", async () => {
    const fp = document.getElementById("inp-event-path").value.trim();
    if (!fp) return;
    await fetch("/api/events/load", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ filepath: fp }) });
    await refreshEvents();
    refreshActiveView();
  });
  document.getElementById("exp-fmt").addEventListener("change", (e) => {
    document.getElementById("exp-dpi-wrap").classList.toggle("d-none", e.target.value !== "png");
  });
  document.getElementById("btn-run-export").addEventListener("click", () =>
    triggerExport(
      buildExportPayload({
        fmt: document.getElementById("exp-fmt").value,
        dpi: Number(document.getElementById("exp-dpi").value || 600),
        page_size: document.getElementById("exp-page").value,
        title: document.getElementById("exp-title").value || null,
        transparent_bg: document.getElementById("exp-transparent").checked,
        show_legend: document.getElementById("exp-legend").checked,
        show_dimensions: document.getElementById("exp-dims").checked,
      }),
      document.getElementById("exp-status")
    )
  );

  setView("3d");
}

init();
