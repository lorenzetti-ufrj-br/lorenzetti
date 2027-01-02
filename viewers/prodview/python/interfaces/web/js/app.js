const state = {
  overview: null,
  selectedCampaign: null,
  activeTab: "overview",
  browsePath: null,
  jobFilter: "",
  jobPage: 1,
  jobPageSize: 25,
  initialLoad: true,
  timer: null,
};

async function api(path, opts = {}) {
  const res = await fetch(path, { cache: "no-store", ...opts });
  if (!res.ok) throw new Error(await res.text());
  const ct = res.headers.get("content-type") || "";
  return ct.includes("application/json") ? res.json() : res.text();
}

function stateBadge(s) {
  const v = (s || "").toUpperCase();
  if (v === "DONE" || v === "SKIPPED") return `<span class="sensor-badge sensor-badge-healthy">${v}</span>`;
  if (v === "RUNNING") return `<span class="sensor-badge sensor-badge-running">${v}</span>`;
  if (v === "PENDING") return `<span class="sensor-badge sensor-badge-warn">${v}</span>`;
  if (v === "FAILED") return `<span class="sensor-badge sensor-badge-danger">${v}</span>`;
  return `<span class="badge text-bg-secondary">${v || "-"}</span>`;
}

function stageClass(st) {
  const v = (st || "").toUpperCase();
  if (v === "DONE" || v === "SKIPPED") return "done";
  if (v === "RUNNING") return "running";
  if (v === "FAILED") return "failed";
  return "pending";
}

function miniStepper(stageNames, jobStages) {
  return `<div class="pv-mini-bar">${stageNames.map(s => {
    const se = jobStages[s];
    const cls = se ? stageClass(se.status) : "pending";
    const tip = `${s}: ${se ? se.status : "PENDING"}${se && se.duration_s ? ` (${se.duration_s}s)` : ""}`;
    return `<span class="pv-mini-seg ${cls}" title="${tip}"></span>`;
  }).join("")}</div>`;
}

function fullStepper(stageNames, jobStages) {
  return `<div class="pv-segbar">${stageNames.map(s => {
    const se = jobStages[s];
    const cls = se ? stageClass(se.status) : "pending";
    const dur = se && se.duration_s ? `${se.duration_s}s` : (se ? se.status : "PENDING");
    return `<div class="pv-seg ${cls}" title="${s}: ${se ? se.status : "PENDING"}">
      <span>${s}</span>
      <span class="pv-seg-time">${dur}</span>
    </div>`;
  }).join("")}</div>`;
}

function fmtCountPct(n, total) {
  const t = Math.max(1, total);
  const pct = Math.round((100 * n) / t);
  return `${n}/${total} <span class="small opacity-75">(${pct}%)</span>`;
}

const THEME_TOKENS = [
  ["--rail-top", "Sidebar Top"],
  ["--rail-bot", "Sidebar Bottom"],
  ["--rail-icon", "Sidebar Icons"],
  ["--rail-active", "Sidebar Active Pill"],
  ["--bg-main", "Page Background"],
  ["--bg-card", "Cards & Topbar"],
  ["--border-light", "Borders"],
  ["--text-main", "Primary Text"],
  ["--color-done", "Done (Dark Green)"],
  ["--color-running-bar", "Running (Light Green)"],
  ["--color-danger", "Failed (Red)"],
];

const THEME_PRESETS = {
  "ProdView Emerald": {
    rail:  { "--rail-top": "#0F3D34", "--rail-bot": "#06211C", "--rail-icon": "#d1fae5", "--rail-active": "#10b981" },
    light: { "--bg-main": "#F4FAF8", "--bg-card": "#FFFFFF", "--border-light": "#D1E7E0", "--text-main": "#0F2922" },
    dark:  { "--bg-main": "#041A16", "--bg-card": "#0B2B25", "--border-light": "#18443B", "--text-main": "#E6F4F0" },
  },
  "GeoView Navy": {
    rail:  { "--rail-top": "#0E2942", "--rail-bot": "#001C33", "--rail-icon": "#dbeafe", "--rail-active": "#0d6efd" },
    light: { "--bg-main": "#F7FAFC", "--bg-card": "#FFFFFF", "--border-light": "#DEE2E6", "--text-main": "#212529" },
    dark:  { "--bg-main": "#001C33", "--bg-card": "#0E2942", "--border-light": "#223548", "--text-main": "#EAF0F6" },
  },
  "ProdView Indigo": {
    rail:  { "--rail-top": "#1E1B4B", "--rail-bot": "#0F0D2E", "--rail-icon": "#e0e7ff", "--rail-active": "#6366f1" },
    light: { "--bg-main": "#F6F7FC", "--bg-card": "#FFFFFF", "--border-light": "#DDE1F4", "--text-main": "#1E1B4B" },
    dark:  { "--bg-main": "#0B0A1F", "--bg-card": "#17153B", "--border-light": "#2C2863", "--text-main": "#EEF0FF" },
  },
  "ProdView Carbon": {
    rail:  { "--rail-top": "#1F242D", "--rail-bot": "#0D1017", "--rail-icon": "#e5e7eb", "--rail-active": "#f59e0b" },
    light: { "--bg-main": "#F8F9FA", "--bg-card": "#FFFFFF", "--border-light": "#DEE2E6", "--text-main": "#1F242D" },
    dark:  { "--bg-main": "#0D1017", "--bg-card": "#181C24", "--border-light": "#2A303C", "--text-main": "#F1F5F9" },
  },
  "ProdView Teal Ocean": {
    rail:  { "--rail-top": "#0D3B4C", "--rail-bot": "#051E28", "--rail-icon": "#cffafe", "--rail-active": "#06b6d4" },
    light: { "--bg-main": "#F2FAFC", "--bg-card": "#FFFFFF", "--border-light": "#CBE8F0", "--text-main": "#083344" },
    dark:  { "--bg-main": "#041821", "--bg-card": "#0A2A38", "--border-light": "#16465B", "--text-main": "#ECFEFF" },
  },
  "ProdView Crimson": {
    rail:  { "--rail-top": "#3B0F1A", "--rail-bot": "#1D060C", "--rail-icon": "#ffe4e6", "--rail-active": "#e11d48" },
    light: { "--bg-main": "#FDF6F7", "--bg-card": "#FFFFFF", "--border-light": "#F3D5DC", "--text-main": "#3B0F1A" },
    dark:  { "--bg-main": "#19060B", "--bg-card": "#2B0D15", "--border-light": "#4C1A27", "--text-main": "#FFF1F2" },
  },
  "ProdView Purple Plum": {
    rail:  { "--rail-top": "#2E1042", "--rail-bot": "#170624", "--rail-icon": "#f3e8ff", "--rail-active": "#a855f7" },
    light: { "--bg-main": "#FAF6FD", "--bg-card": "#FFFFFF", "--border-light": "#E7D5F5", "--text-main": "#2E1042" },
    dark:  { "--bg-main": "#12061D", "--bg-card": "#220D33", "--border-light": "#3E1B59", "--text-main": "#FAF5FF" },
  },
  "ProdView Slate Steel": {
    rail:  { "--rail-top": "#1E293B", "--rail-bot": "#0F172A", "--rail-icon": "#e2e8f0", "--rail-active": "#38bdf8" },
    light: { "--bg-main": "#F8FAFC", "--bg-card": "#FFFFFF", "--border-light": "#CBD5E1", "--text-main": "#0F172A" },
    dark:  { "--bg-main": "#0B1120", "--bg-card": "#162033", "--border-light": "#27354F", "--text-main": "#F1F5F9" },
  },
};

function applyPreset(name) {
  const p = THEME_PRESETS[name];
  if (!p) return;
  const mode = document.documentElement.getAttribute("data-bs-theme") === "dark" ? "dark" : "light";
  const vars = { ...p.rail, ...p[mode] };
  applyThemeVars(vars);
  localStorage.setItem("pv_preset", name);
  localStorage.removeItem("pv_theme");
  if (state.activeTab === "theme") renderThemeStudio();
}

function applyRailGradient(enabled) {
  const bg = enabled ? "linear-gradient(180deg, var(--rail-top), var(--rail-bot))" : "var(--rail-top)";
  document.documentElement.style.setProperty("--rail-bg", bg);
  localStorage.setItem("pv_rail_gradient", enabled ? "1" : "0");
}

function isRailGradientEnabled() {
  return localStorage.getItem("pv_rail_gradient") !== "0";
}

function applyThemeVars(vars) {
  const root = document.documentElement;
  for (const [k, v] of Object.entries(vars || {})) {
    if (k === "--rail-bg") {
      root.style.setProperty("--rail-bg", v);
      localStorage.setItem("pv_rail_gradient", v.includes("gradient") ? "1" : "0");
    } else if (k.startsWith("--") && v) {
      root.style.setProperty(k, v);
    }
  }
}

function getCurrentThemeVars() {
  const cs = getComputedStyle(document.documentElement);
  const out = {};
  for (const [k] of THEME_TOKENS) {
    out[k] = cs.getPropertyValue(k).trim();
  }
  out["--rail-bg"] = isRailGradientEnabled()
    ? `linear-gradient(180deg, ${out["--rail-top"]}, ${out["--rail-bot"]})`
    : out["--rail-top"];
  return out;
}

function renderThemeStudio() {
  const cur = getCurrentThemeVars();
  const presetBtns = Object.keys(THEME_PRESETS).map(p =>
    `<button class="btn btn-sm btn-outline-primary" onclick="applyPreset('${p}')">${p}</button>`
  ).join("");
  const pickers = THEME_TOKENS.map(([k, label]) => `
    <div class="col-md-4 col-sm-6">
      <label class="form-label small mb-1">${label} <code class="small">${k}</code></label>
      <div class="input-group input-group-sm">
        <input type="color" class="form-control form-control-color" value="${cur[k].startsWith('#') ? cur[k] : '#0E2942'}" onchange="setThemeToken('${k}', this.value)" />
        <input type="text" class="form-control" value="${cur[k]}" onchange="setThemeToken('${k}', this.value)" />
      </div>
    </div>`).join("");

  document.getElementById("content").innerHTML = `
    <div class="pv-card">
      <div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-3">
        <strong><i class="bi bi-palette me-1"></i>Theme Studio (--dev-theme)</strong>
        <div class="d-flex gap-2 flex-wrap">
          <button class="btn btn-sm btn-primary" onclick="exportThemeJson()"><i class="bi bi-download me-1"></i>Export Theme JSON</button>
          <label class="btn btn-sm btn-outline-secondary mb-0"><i class="bi bi-upload me-1"></i>Import JSON<input type="file" accept=".json" class="d-none" onchange="importThemeJson(this)" /></label>
          <button class="btn btn-sm btn-outline-secondary" onclick="copyThemeCss()"><i class="bi bi-clipboard me-1"></i>Copy CSS</button>
          <button class="btn btn-sm btn-outline-danger" onclick="resetThemeVars()"><i class="bi bi-arrow-counterclockwise me-1"></i>Reset</button>
        </div>
      </div>
      <div class="d-flex align-items-center justify-content-between flex-wrap gap-2 mb-3">
        <div><span class="small text-muted me-2">Presets:</span><div class="d-inline-flex gap-2 flex-wrap">${presetBtns}</div></div>
        <div class="form-check form-switch mb-0">
          <input class="form-check-input" type="checkbox" id="sw-rail-gradient" ${isRailGradientEnabled() ? "checked" : ""} onchange="applyRailGradient(this.checked)" />
          <label class="form-check-label small" for="sw-rail-gradient">Sidebar Gradient</label>
        </div>
      </div>
      <div class="row g-3">${pickers}</div>
      <div class="small text-muted mt-3">Load your exported theme anytime with: <code>prod_manager.py monitor --theme prodview_theme.json</code></div>
    </div>`;
}

function setThemeToken(k, v) {
  document.documentElement.style.setProperty(k, v);
  const saved = JSON.parse(localStorage.getItem("pv_theme") || "{}");
  saved[k] = v;
  localStorage.setItem("pv_theme", JSON.stringify(saved));
  renderThemeStudio();
}

function resetThemeVars() {
  for (const [k] of THEME_TOKENS) document.documentElement.style.removeProperty(k);
  localStorage.removeItem("pv_theme");
  localStorage.removeItem("pv_preset");
  renderThemeStudio();
}

function exportThemeJson() {
  const blob = new Blob([JSON.stringify(getCurrentThemeVars(), null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "prodview_theme.json";
  a.click();
}

function importThemeJson(input) {
  const f = input.files && input.files[0];
  if (!f) return;
  const r = new FileReader();
  r.onload = () => {
    try {
      const vars = JSON.parse(r.result);
      applyThemeVars(vars);
      localStorage.setItem("pv_theme", JSON.stringify(vars));
      renderThemeStudio();
    } catch (e) { alert("Invalid JSON: " + e.message); }
  };
  r.readAsText(f);
}

function copyThemeCss() {
  const vars = getCurrentThemeVars();
  const css = ":root {\n" + Object.entries(vars).map(([k, v]) => `  ${k}: ${v};`).join("\n") + "\n}";
  navigator.clipboard.writeText(css).then(() => alert("CSS copied to clipboard!"));
}

function syncTabButtons() {
  const showCampaignTabs = Boolean(state.selectedCampaign && state.activeTab !== "directory" && state.activeTab !== "theme");
  document.getElementById("view-tabs").classList.toggle("d-none", !showCampaignTabs);

  document.querySelectorAll("#view-tabs [data-tab]").forEach(btn => {
    const active = btn.dataset.tab === state.activeTab;
    btn.classList.toggle("active", active);
    btn.classList.toggle("btn-primary", active);
    btn.classList.toggle("btn-outline-secondary", !active);
  });

  document.querySelectorAll("[data-nav]").forEach(btn => {
    const nav = btn.dataset.nav;
    const active = (nav === "directory" && state.activeTab === "directory")
      || (nav === "theme" && state.activeTab === "theme")
      || (nav === "campaigns" && state.activeTab !== "directory" && state.activeTab !== "theme");
    btn.classList.toggle("active", active);
  });
}

function renderCampaignDrawer() {
  const ov = state.overview;
  const list = document.getElementById("campaign-list");
  let html = `<button class="btn btn-sm text-start ${!state.selectedCampaign ? "btn-primary" : "btn-outline-secondary"}" onclick="selectCampaign(null)">
    <i class="bi bi-grid-1x2 me-1"></i>All Campaigns (${ov.total_campaigns})
  </button>`;
  for (const c of ov.campaigns) {
    const active = state.selectedCampaign === c.name;
    html += `<button class="btn btn-sm text-start d-flex justify-content-between align-items-center ${active ? "btn-primary" : "btn-outline-secondary"}" onclick="selectCampaign('${c.name}')">
      <span class="text-truncate">${c.name}</span>
      <span class="small ms-2">${c.progress_pct}%</span>
    </button>`;
  }
  list.innerHTML = html;
}

function scoutBadge(c) {
  if (!c.scout_status) return '<span class="text-muted">-</span>';
  const ratio = c.scout_total ? ` (${c.scout_passed ?? 0}/${c.scout_total})` : "";
  const st = c.scout_status.toUpperCase();
  if (st.includes("PROMOTED")) return `<span class="sensor-badge sensor-badge-healthy">${st}${ratio}</span>`;
  if (st.includes("ABORTED"))  return `<span class="sensor-badge sensor-badge-danger">${st}${ratio}</span>`;
  return `<span class="sensor-badge sensor-badge-neutral">${st}${ratio}</span>`;
}

function renderGlobal() {
  const ov = state.overview;
  const rows = ov.campaigns.map(c => `
    <tr class="pv-clickable" onclick="selectCampaign('${c.name}')">
      <td><strong>${c.name}</strong></td>
      <td>${c.queue}</td>
      <td class="col-rem">${fmtCountPct(c.remaining, c.total_jobs)}</td>
      <td class="col-scout">${scoutBadge(c)}</td>
      <td class="col-run">${fmtCountPct(c.running, c.total_jobs)}</td>
      <td class="col-fail">${fmtCountPct(c.failed, c.total_jobs)}</td>
      <td class="col-done">${fmtCountPct(c.done, c.total_jobs)}</td>
    </tr>`).join("");

  document.getElementById("content").innerHTML = `
    <div class="pv-kpi-grid">
      <div class="pv-kpi"><div class="pv-kpi-label">Campaigns</div><div class="pv-kpi-val">${ov.total_campaigns}</div></div>
      <div class="pv-kpi"><div class="pv-kpi-label">Total Jobs</div><div class="pv-kpi-val">${ov.total_jobs}</div></div>
      <div class="pv-kpi"><div class="pv-kpi-label">Remaining</div><div class="pv-kpi-val">${ov.remaining}</div></div>
      <div class="pv-kpi"><div class="pv-kpi-label">Pending</div><div class="pv-kpi-val val-pend">${ov.pending}</div></div>
      <div class="pv-kpi"><div class="pv-kpi-label">Running</div><div class="pv-kpi-val val-run">${ov.running}</div></div>
      <div class="pv-kpi"><div class="pv-kpi-label">Failed</div><div class="pv-kpi-val val-fail">${ov.failed}</div></div>
      <div class="pv-kpi"><div class="pv-kpi-label">Done</div><div class="pv-kpi-val val-done">${ov.done}</div></div>
    </div>
    <div class="pv-card">
      <div class="d-flex justify-content-between align-items-center mb-2">
        <strong><i class="bi bi-collection me-1"></i>Campaigns</strong>
        <span class="small text-muted">${ov.root_dir}</span>
      </div>
      <div class="table-responsive">
        <table class="table table-sm align-middle mb-0">
          <thead><tr><th>Campaign</th><th>Queue</th><th class="col-rem">Remaining</th><th class="col-scout">Scout</th><th class="col-run">Running</th><th class="col-fail">Failed</th><th class="col-done">Done</th></tr></thead>
          <tbody>${rows || '<tr><td colspan="7" class="text-muted">No campaigns found.</td></tr>'}</tbody>
        </table>
      </div>
    </div>`;
}

async function renderCampaign() {
  const name = state.selectedCampaign;
  const ro = state.overview.read_only;
  const c = await api(`/api/campaigns/${encodeURIComponent(name)}/summary`);

  const actionBtns = ro ? "" : `
    <div class="d-flex gap-2 flex-wrap">
      <button class="btn btn-sm btn-primary" onclick="doAction('${name}','retry',{})"><i class="bi bi-arrow-repeat me-1"></i>Retry Failed</button>
      <button class="btn btn-sm btn-outline-warning" onclick="doAction('${name}','hold',{})"><i class="bi bi-pause-fill me-1"></i>Hold</button>
      <button class="btn btn-sm btn-outline-secondary" onclick="doAction('${name}','release',{})"><i class="bi bi-play-fill me-1"></i>Release</button>
      <button class="btn btn-sm btn-outline-danger" onclick="confirmCancel('${name}')"><i class="bi bi-x-circle me-1"></i>Cancel</button>
    </div>`;

  let tabBody = "";
  if (state.activeTab === "overview") {
    const srows = c.stages.map(s => `
      <tr><td><strong>${s.name}</strong></td><td class="col-rem">${fmtCountPct(s.remaining, c.total_jobs)}</td><td class="col-run">${fmtCountPct(s.running, c.total_jobs)}</td><td class="col-fail">${fmtCountPct(s.failed, c.total_jobs)}</td><td class="col-done">${fmtCountPct(s.done, c.total_jobs)}</td><td>${s.avg_duration_s ?? "-"} s</td></tr>`).join("");
    tabBody = `<div class="table-responsive"><table class="table table-sm align-middle mb-0"><thead><tr><th>Stage</th><th class="col-rem">Remaining</th><th class="col-run">Running</th><th class="col-fail">Failed</th><th class="col-done">Done</th><th>Avg Time</th></tr></thead><tbody>${srows}</tbody></table></div>`;
  } else if (state.activeTab === "jobs") {
    const pageSize = state.jobPageSize || 25;
    const params = new URLSearchParams();
    if (state.jobFilter) params.set("state", state.jobFilter);
    params.set("limit", String(pageSize));
    params.set("offset", String((state.jobPage - 1) * pageSize));
    let data = await api(`/api/campaigns/${encodeURIComponent(name)}/jobs?${params.toString()}`);
    const totalPages = Math.max(1, Math.ceil(data.total / pageSize));
    if (state.jobPage > totalPages) {
      state.jobPage = totalPages;
      params.set("offset", String((state.jobPage - 1) * pageSize));
      data = await api(`/api/campaigns/${encodeURIComponent(name)}/jobs?${params.toString()}`);
    }
    const startIdx = data.total === 0 ? 0 : (state.jobPage - 1) * pageSize + 1;
    const endIdx = Math.min(data.total, (state.jobPage - 1) * pageSize + data.items.length);
    const stageNames = c.stages.map(s => s.name);
    const jrows = data.items.map(j => `
      <tr>
        <td><code>task_${String(j.task_id).padStart(4, "0")}</code> ${j.is_scout ? '<span class="sensor-badge sensor-badge-neutral ms-1">SCOUT</span>' : ""}</td>
        <td>${stateBadge(j.state)}</td>
        <td>${miniStepper(stageNames, j.stages)}</td>
        <td>${j.hostname || "-"}</td>
        <td>${j.slurm_job_id || "-"}</td>
        <td class="small text-muted">${j.updated_at || "-"}</td>
        <td class="text-end"><button class="btn btn-sm btn-outline-primary py-0 px-2" onclick="openJob('${name}', ${j.task_id})"><i class="bi bi-search me-1"></i>Inspect</button></td>
      </tr>`).join("");

    const pageNums = [];
    const cur = state.jobPage;
    for (let p = 1; p <= totalPages; p++) {
      if (p === 1 || p === totalPages || Math.abs(p - cur) <= 2) {
        pageNums.push(p);
      } else if (pageNums[pageNums.length - 1] !== "...") {
        pageNums.push("...");
      }
    }
    const pageButtons = pageNums.map(p => p === "..."
      ? `<li class="page-item disabled"><span class="page-link">…</span></li>`
      : `<li class="page-item ${p === cur ? "active" : ""}"><button class="page-link" onclick="setJobPage(${p})">${p}</button></li>`
    ).join("");
    const paginationHtml = totalPages > 1 ? `
      <nav class="d-flex justify-content-between align-items-center mt-3 flex-wrap gap-2" aria-label="Jobs pagination">
        <span class="small text-muted">Page ${cur} of ${totalPages} (${pageSize} per page)</span>
        <ul class="pagination pagination-sm mb-0">
          <li class="page-item ${cur <= 1 ? "disabled" : ""}"><button class="page-link" onclick="setJobPage(${cur - 1})">&laquo; Prev</button></li>
          ${pageButtons}
          <li class="page-item ${cur >= totalPages ? "disabled" : ""}"><button class="page-link" onclick="setJobPage(${cur + 1})">Next &raquo;</button></li>
        </ul>
      </nav>` : "";

    tabBody = `
      <div class="d-flex align-items-center justify-content-between flex-wrap gap-2 mb-2">
        <div class="d-flex align-items-center gap-2">
          <select class="form-select form-select-sm" style="width:160px" onchange="state.jobFilter=this.value;state.jobPage=1;renderCampaign()">
            <option value="" ${!state.jobFilter ? "selected" : ""}>All States</option>
            <option value="SCOUT" ${state.jobFilter==="SCOUT"?"selected":""}>Scout Only</option>
            <option value="DONE" ${state.jobFilter==="DONE"?"selected":""}>DONE</option>
            <option value="RUNNING" ${state.jobFilter==="RUNNING"?"selected":""}>RUNNING</option>
            <option value="PENDING" ${state.jobFilter==="PENDING"?"selected":""}>PENDING</option>
            <option value="FAILED" ${state.jobFilter==="FAILED"?"selected":""}>FAILED</option>
          </select>
          <span class="small text-muted">Showing ${startIdx}–${endIdx} of ${data.total}</span>
        </div>
        ${totalPages > 1 ? `<ul class="pagination pagination-sm mb-0"><li class="page-item ${cur <= 1 ? "disabled" : ""}"><button class="page-link" onclick="setJobPage(${cur - 1})">&laquo; Prev</button></li>${pageButtons}<li class="page-item ${cur >= totalPages ? "disabled" : ""}"><button class="page-link" onclick="setJobPage(${cur + 1})">Next &raquo;</button></li></ul>` : ""}
      </div>
      <div class="table-responsive"><table class="table table-sm align-middle mb-0"><thead><tr><th>Task</th><th>State</th><th>Stages</th><th>Host</th><th>SLURM ID</th><th>Updated</th><th class="text-end">Action</th></tr></thead><tbody>${jrows}</tbody></table></div>
      ${paginationHtml}`;
  } else if (state.activeTab === "errors") {
    const errs = await api(`/api/campaigns/${encodeURIComponent(name)}/errors`);
    tabBody = errs.length === 0 ? `<div class="text-muted">No failed tasks.</div>` : errs.map(e => `
      <div class="pv-card mb-2">
        <div class="mb-1"><span class="sensor-badge sensor-badge-danger">${e.stage}</span> <strong>${e.reason}</strong> — ${e.count} tasks (<code>${e.compressed_ids}</code>)</div>
        <div class="small text-muted mb-2">Hosts: ${e.hostnames.join(", ") || "-"} | Log: ${e.sample_log || "-"}</div>
        <pre class="pv-log">${(e.sample_error_tail || "").replace(/</g, "&lt;")}</pre>
      </div>`).join("");
  } else if (state.activeTab === "config") {
    const cfg = await api(`/api/campaigns/${encodeURIComponent(name)}/config`);
    tabBody = `<pre class="pv-log">${(cfg.raw_yaml || JSON.stringify(cfg.parsed, null, 2)).replace(/</g, "&lt;")}</pre>`;
  }

  document.getElementById("content").innerHTML = `
    <div class="pv-card">
      <div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-3">
        <div>
          <button class="btn btn-sm btn-outline-secondary me-2" onclick="selectCampaign(null)"><i class="bi bi-arrow-left"></i></button>
          <strong>${c.name}</strong>
          ${c.scout_status ? `<span class="sensor-badge sensor-badge-neutral ms-1">${c.scout_status}</span>` : ""}
          <span class="small text-muted ms-2">${c.path}</span>
        </div>
        ${actionBtns}
      </div>
      <div class="pv-kpi-grid">
        <div class="pv-kpi"><div class="pv-kpi-label">Finished</div><div class="pv-kpi-val val-done">${c.done}</div></div>
        <div class="pv-kpi"><div class="pv-kpi-label">Running</div><div class="pv-kpi-val val-run">${c.running}</div></div>
        <div class="pv-kpi"><div class="pv-kpi-label">Pending</div><div class="pv-kpi-val val-pend">${c.pending}</div></div>
        <div class="pv-kpi"><div class="pv-kpi-label">Failed</div><div class="pv-kpi-val val-fail">${c.failed}</div></div>
        <div class="pv-kpi"><div class="pv-kpi-label">Remaining</div><div class="pv-kpi-val">${c.remaining}</div></div>
      </div>
    </div>
    <div class="pv-card">${tabBody}</div>`;
}

let inspectorState = { name: null, taskId: null, job: null, stageNames: [], tab: "stages", configYaml: "" };

async function openJob(name, taskId) {
  const [j, c, cfg] = await Promise.all([
    api(`/api/campaigns/${encodeURIComponent(name)}/jobs/${taskId}`),
    api(`/api/campaigns/${encodeURIComponent(name)}/summary`),
    api(`/api/campaigns/${encodeURIComponent(name)}/config`),
  ]);
  const stageNames = c.stages.map(s => s.name);
  inspectorState = { name, taskId, job: j, stageNames, tab: "stages", configYaml: cfg.raw_yaml || "" };
  document.getElementById("pv-modal-inspector").classList.remove("d-none");
  renderInspector();
}

async function downloadStageLog(name, taskId, stage) {
  const txt = await api(`/api/campaigns/${encodeURIComponent(name)}/jobs/${taskId}/logs/${stage}`);
  const blob = new Blob([txt], { type: "text/plain" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `task_${String(taskId).padStart(4, "0")}_${stage}.log`;
  a.click();
}

function renderInspector() {
  const { name, taskId, job: j, stageNames, tab, configYaml } = inspectorState;
  const ro = state.overview.read_only;
  const totalDur = Object.values(j.stages).reduce((acc, s) => acc + (s.duration_s || 0), 0).toFixed(1);

  document.getElementById("inspector-title").innerHTML =
    `<i class="bi bi-terminal me-1"></i>Job <code>task_${String(taskId).padStart(4, "0")}</code> ${stateBadge(j.state)} ${j.is_scout ? '<span class="sensor-badge sensor-badge-neutral">SCOUT</span>' : ""}`;

  const jobBtns = ro ? "" : `
    <div class="d-flex gap-2">
      <button class="btn btn-sm btn-primary" onclick="doAction('${name}','retry',{jobs:'${taskId}'})"><i class="bi bi-arrow-repeat me-1"></i>Retry Job</button>
      <button class="btn btn-sm btn-outline-danger" onclick="doAction('${name}','cancel',{jobs:'${taskId}'})"><i class="bi bi-x-circle me-1"></i>Cancel Job</button>
    </div>`;

  let bodyHtml = "";
  if (tab === "stages") {
    const rows = stageNames.map(s => {
      const se = j.stages[s] || {};
      return `<tr>
        <td><strong>${s}</strong></td>
        <td>${stateBadge(se.status || "PENDING")}</td>
        <td>${se.duration_s ?? "-"} s</td>
        <td>${se.exit_code ?? "-"}</td>
        <td>${se.reason || "-"}</td>
        <td class="small text-muted">${se.output || "-"}</td>
        <td class="text-end"><button class="btn btn-sm btn-outline-secondary py-0 px-2" onclick="downloadStageLog('${name}', ${taskId}, '${s}')"><i class="bi bi-download me-1"></i>Log</button></td>
      </tr>`;
    }).join("");
    bodyHtml = `<div class="table-responsive"><table class="table table-sm align-middle mb-0"><thead><tr><th>Stage</th><th>Status</th><th>Duration</th><th>Exit</th><th>Reason</th><th>Output</th><th class="text-end">Log</th></tr></thead><tbody>${rows}</tbody></table></div>`;
  } else {
    bodyHtml = `<pre class="pv-log">${configYaml.replace(/</g, "&lt;")}</pre>`;
  }

  document.getElementById("inspector-body").innerHTML = `
    <div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-3">
      <div class="small text-muted">Host: <strong>${j.hostname || "-"}</strong> · SLURM ID: <strong>${j.slurm_job_id || "-"}</strong> · Total: <strong>${totalDur}s</strong> · Updated: <strong>${j.updated_at || "-"}</strong></div>
      ${jobBtns}
    </div>
    <div class="mb-3">${fullStepper(stageNames, j.stages)}</div>
    <div class="btn-group btn-group-sm mb-3">
      <button class="btn ${tab==="stages"?"btn-primary":"btn-outline-secondary"}" onclick="inspectorState.tab='stages';renderInspector()"><i class="bi bi-diagram-3 me-1"></i>Stages</button>
      <button class="btn ${tab==="config"?"btn-primary":"btn-outline-secondary"}" onclick="inspectorState.tab='config';renderInspector()"><i class="bi bi-file-earmark-code me-1"></i>Config</button>
    </div>
    ${bodyHtml}`;
}

async function doAction(name, action, body) {
  try {
    const res = await api(`/api/campaigns/${encodeURIComponent(name)}/${action}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    alert(res.message);
    refresh();
  } catch (e) {
    alert(`Error: ${e.message}`);
  }
}

function confirmCancel(name) {
  if (confirm(`Cancel all active SLURM jobs for campaign '${name}'?`)) {
    doAction(name, "cancel", {});
  }
}

function setJobPage(p) {
  if (p < 1) return;
  state.jobPage = p;
  renderCampaign();
}

function selectCampaign(name) {
  state.selectedCampaign = name;
  state.activeTab = "overview";
  state.jobPage = 1;
  syncTabButtons();
  if (name) renderCampaign(); else renderGlobal();
}

async function renderDirectory(path = null) {
  const target = path || state.browsePath || (state.overview ? state.overview.root_dir : "");
  const q = target ? `?path=${encodeURIComponent(target)}` : "";
  const data = await api(`/api/fs/browse${q}`);
  state.browsePath = data.current;

  const rows = data.entries.map(e => {
    let badge = "";
    let act = `<button class="btn btn-sm btn-outline-secondary" onclick="setMonitorRoot('${e.path.replace(/'/g, "\\'")}')">Select</button>`;
    if (e.is_campaign) {
      badge = `<span class="sensor-badge sensor-badge-healthy ms-2">Campaign</span>`;
      act = `<button class="btn btn-sm btn-primary" onclick="setMonitorRoot('${e.path.replace(/'/g, "\\'")}')">Open</button>`;
    } else if (e.child_campaigns > 0) {
      badge = `<span class="sensor-badge sensor-badge-neutral ms-2">${e.child_campaigns} campaigns</span>`;
      act = `<button class="btn btn-sm btn-primary" onclick="setMonitorRoot('${e.path.replace(/'/g, "\\'")}')">Monitor Here</button>`;
    }
    return `<tr>
      <td class="pv-clickable" onclick="renderDirectory('${e.path.replace(/'/g, "\\'")}')"><i class="bi bi-folder-fill text-warning me-2"></i><strong>${e.name}</strong>${badge}</td>
      <td class="text-end">${act}</td>
    </tr>`;
  }).join("");

  document.getElementById("content").innerHTML = `
    <div class="pv-card">
      <div class="d-flex justify-content-between align-items-center mb-3">
        <strong><i class="bi bi-folder2-open me-1"></i>Host Directory Browser</strong>
        <button class="btn btn-sm btn-primary" onclick="setMonitorRoot('${data.current.replace(/'/g, "\\'")}')"><i class="bi bi-check2-circle me-1"></i>Monitor Current Folder</button>
      </div>
      <div class="input-group input-group-sm mb-3">
        <button class="btn btn-outline-secondary" ${data.parent ? `onclick="renderDirectory('${data.parent.replace(/'/g, "\\'")}')"` : "disabled"} title="Parent Directory"><i class="bi bi-arrow-up"></i> Up</button>
        <input id="inp-dir-path" type="text" class="form-control" value="${data.current}" />
        <button class="btn btn-outline-secondary" onclick="renderDirectory(document.getElementById('inp-dir-path').value)">Browse</button>
        <button class="btn btn-primary" onclick="setMonitorRoot(document.getElementById('inp-dir-path').value)">Load</button>
      </div>
      <div class="table-responsive">
        <table class="table table-sm align-middle mb-0">
          <thead><tr><th>Directory</th><th class="text-end">Action</th></tr></thead>
          <tbody>${rows || '<tr><td colspan="2" class="text-muted">No subdirectories found.</td></tr>'}</tbody>
        </table>
      </div>
    </div>`;
}

async function setMonitorRoot(path) {
  try {
    state.overview = await api("/api/root", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path }),
    });
    state.selectedCampaign = state.overview.mode === "single" && state.overview.campaigns.length === 1
      ? state.overview.campaigns[0].name
      : null;
    state.activeTab = "overview";
    state.browsePath = state.overview.root_dir;
    await refresh();
  } catch (e) {
    alert(`Error: ${e.message}`);
  }
}

async function refresh() {
  const ov = await api("/api/campaigns");
  state.overview = ov;
  if (state.initialLoad) {
    if (ov.theme_overrides && Object.keys(ov.theme_overrides).length) {
      applyThemeVars(ov.theme_overrides);
    } else {
      const saved = JSON.parse(localStorage.getItem("pv_theme") || "{}");
      if (Object.keys(saved).length) applyThemeVars(saved);
    }
    if (ov.mode === "single" && !state.selectedCampaign && ov.campaigns.length === 1) {
      state.selectedCampaign = ov.campaigns[0].name;
    }
  }
  state.initialLoad = false;
  document.getElementById("rail-theme").classList.toggle("d-none", !ov.dev_theme);
  document.getElementById("badge-summary").innerHTML = `<i class="bi bi-cpu"></i> ${ov.total_campaigns} camp · ${ov.done}/${ov.total_jobs} DONE`;
  document.getElementById("badge-readonly").classList.toggle("d-none", !ov.read_only);
  const nowStr = new Date().toLocaleTimeString();
  document.getElementById("status-left").textContent = `Root: ${ov.root_dir} · ${ov.total_campaigns} campaigns · ${ov.done}/${ov.total_jobs} DONE · ${ov.remaining} remaining`;
  document.getElementById("status-right").textContent = `FastAPI + SLURM · Updated: ${nowStr} · Esc: close inspector`;
  syncTabButtons();
  if (state.activeTab === "directory") {
    await renderDirectory();
  } else if (state.activeTab === "theme") {
    renderThemeStudio();
  } else if (state.selectedCampaign) {
    await renderCampaign();
  } else {
    renderGlobal();
  }
}

// Global rail navigation (Campaigns vs Directory vs Theme Studio)
document.querySelectorAll("[data-nav]").forEach(btn => {
  btn.onclick = () => {
    if (btn.dataset.nav === "directory") {
      state.activeTab = "directory";
      syncTabButtons();
      renderDirectory();
    } else if (btn.dataset.nav === "theme") {
      state.activeTab = "theme";
      syncTabButtons();
      renderThemeStudio();
    } else {
      state.selectedCampaign = null;
      state.activeTab = "overview";
      syncTabButtons();
      renderGlobal();
    }
  };
});

// Contextual campaign tabs (Topbar)
document.querySelectorAll("#view-tabs [data-tab]").forEach(btn => {
  btn.onclick = () => {
    if (!state.selectedCampaign) return;
    state.activeTab = btn.dataset.tab;
    syncTabButtons();
    renderCampaign();
  };
});
document.getElementById("btn-close-right").onclick = () => document.getElementById("pv-modal-inspector").classList.add("d-none");
document.getElementById("pv-modal-inspector").onclick = (e) => {
  if (e.target.id === "pv-modal-inspector") e.target.classList.add("d-none");
};
document.getElementById("btn-refresh").onclick = refresh;
document.getElementById("theme-button").onclick = () => {
  const html = document.documentElement;
  const next = html.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
  html.setAttribute("data-bs-theme", next);
  document.getElementById("theme-icon").className = next === "dark" ? "bi bi-sun" : "bi bi-moon";
  const presetName = localStorage.getItem("pv_preset");
  if (presetName && THEME_PRESETS[presetName]) {
    applyPreset(presetName);
  } else {
    // Clear inline surface overrides so CSS [data-bs-theme] takes effect cleanly
    for (const k of ["--bg-main", "--bg-card", "--border-light", "--text-main"]) {
      html.style.removeProperty(k);
    }
    if (state.activeTab === "theme") renderThemeStudio();
  }
};
document.getElementById("refresh-select").onchange = (e) => {
  clearInterval(state.timer);
  const ms = Number(e.target.value);
  if (ms > 0) state.timer = setInterval(refresh, ms);
};
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    document.getElementById("pv-modal-inspector").classList.add("d-none");
  }
});

refresh();
state.timer = setInterval(refresh, 10000);
