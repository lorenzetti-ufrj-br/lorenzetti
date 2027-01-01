/* GeoView Extras: Detector JSON Browser + Theme Studio (--dev-theme / --theme) */
(function () {
  const TOKENS = [
    ["--rail-top", "Sidebar Top"],
    ["--rail-bot", "Sidebar Bottom"],
    ["--rail-icon", "Sidebar Icons"],
    ["--rail-active", "Sidebar Active Pill"],
    ["--bg-main", "Viewport Background"],
    ["--bg-card", "Topbar & Statusbar"],
    ["--border-light", "Borders"],
    ["--text-main", "Primary Text"],
  ];

  const PRESETS = {
    "GeoView Navy": {
      rail:  { "--rail-top": "#0E2942", "--rail-bot": "#001C33", "--rail-icon": "#dbeafe", "--rail-active": "#0d6efd" },
      light: { "--bg-main": "#F7FAFC", "--bg-card": "#FFFFFF", "--border-light": "#DEE2E6", "--text-main": "#212529" },
      dark:  { "--bg-main": "#001C33", "--bg-card": "#0E2942", "--border-light": "#223548", "--text-main": "#EAF0F6" },
    },
    "ProdView Emerald": {
      rail:  { "--rail-top": "#0F3D34", "--rail-bot": "#06211C", "--rail-icon": "#d1fae5", "--rail-active": "#10b981" },
      light: { "--bg-main": "#F4FAF8", "--bg-card": "#FFFFFF", "--border-light": "#D1E7E0", "--text-main": "#0F2922" },
      dark:  { "--bg-main": "#041A16", "--bg-card": "#0B2B25", "--border-light": "#18443B", "--text-main": "#E6F4F0" },
    },
    "Indigo": {
      rail:  { "--rail-top": "#1E1B4B", "--rail-bot": "#0F0D2E", "--rail-icon": "#e0e7ff", "--rail-active": "#6366f1" },
      light: { "--bg-main": "#F6F7FC", "--bg-card": "#FFFFFF", "--border-light": "#DDE1F4", "--text-main": "#1E1B4B" },
      dark:  { "--bg-main": "#0B0A1F", "--bg-card": "#17153B", "--border-light": "#2C2863", "--text-main": "#EEF0FF" },
    },
    "Carbon": {
      rail:  { "--rail-top": "#1F242D", "--rail-bot": "#0D1017", "--rail-icon": "#e5e7eb", "--rail-active": "#f59e0b" },
      light: { "--bg-main": "#F8F9FA", "--bg-card": "#FFFFFF", "--border-light": "#DEE2E6", "--text-main": "#1F242D" },
      dark:  { "--bg-main": "#0D1017", "--bg-card": "#181C24", "--border-light": "#2A303C", "--text-main": "#F1F5F9" },
    },
    "Teal Ocean": {
      rail:  { "--rail-top": "#0D3B4C", "--rail-bot": "#051E28", "--rail-icon": "#cffafe", "--rail-active": "#06b6d4" },
      light: { "--bg-main": "#F2FAFC", "--bg-card": "#FFFFFF", "--border-light": "#CBE8F0", "--text-main": "#083344" },
      dark:  { "--bg-main": "#041821", "--bg-card": "#0A2A38", "--border-light": "#16465B", "--text-main": "#ECFEFF" },
    },
    "Crimson": {
      rail:  { "--rail-top": "#3B0F1A", "--rail-bot": "#1D060C", "--rail-icon": "#ffe4e6", "--rail-active": "#e11d48" },
      light: { "--bg-main": "#FDF6F7", "--bg-card": "#FFFFFF", "--border-light": "#F3D5DC", "--text-main": "#3B0F1A" },
      dark:  { "--bg-main": "#19060B", "--bg-card": "#2B0D15", "--border-light": "#4C1A27", "--text-main": "#FFF1F2" },
    },
  };

  function applyVars(vars) {
    const r = document.documentElement;
    for (const [k, v] of Object.entries(vars || {})) {
      if (k === "--rail-bg") {
        r.style.setProperty("--rail-bg", v);
        localStorage.setItem("gv_rail_gradient", v.includes("gradient") ? "1" : "0");
      } else if (k.startsWith("--") && v) {
        r.style.setProperty(k, v);
      }
    }
  }

  function isGrad() { return localStorage.getItem("gv_rail_gradient") !== "0"; }

  function curVars() {
    const cs = getComputedStyle(document.documentElement);
    const out = {};
    for (const [k] of TOKENS) out[k] = cs.getPropertyValue(k).trim();
    out["--rail-bg"] = isGrad() ? `linear-gradient(180deg, ${out["--rail-top"]}, ${out["--rail-bot"]})` : out["--rail-top"];
    return out;
  }

  window.gvApplyGrad = (on) => {
    document.documentElement.style.setProperty("--rail-bg", on ? "linear-gradient(180deg, var(--rail-top), var(--rail-bot))" : "var(--rail-top)");
    localStorage.setItem("gv_rail_gradient", on ? "1" : "0");
  };
  window.gvSetToken = (k, v) => {
    document.documentElement.style.setProperty(k, v);
    const s = JSON.parse(localStorage.getItem("gv_theme") || "{}");
    s[k] = v;
    localStorage.setItem("gv_theme", JSON.stringify(s));
    renderThemeStudio();
  };
  window.gvApplyPreset = (name) => {
    const p = PRESETS[name];
    if (!p) return;
    const mode = document.documentElement.getAttribute("data-bs-theme") === "dark" ? "dark" : "light";
    applyVars({ ...p.rail, ...p[mode] });
    localStorage.setItem("gv_preset", name);
    localStorage.removeItem("gv_theme");
    renderThemeStudio();
  };
  window.gvResetTheme = () => {
    for (const [k] of TOKENS) document.documentElement.style.removeProperty(k);
    document.documentElement.style.removeProperty("--rail-bg");
    localStorage.removeItem("gv_theme");
    localStorage.removeItem("gv_preset");
    localStorage.removeItem("gv_rail_gradient");
    renderThemeStudio();
  };
  window.gvExportTheme = () => {
    const blob = new Blob([JSON.stringify(curVars(), null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "geoview_theme.json";
    a.click();
  };
  window.gvImportTheme = (inp) => {
    const f = inp.files && inp.files[0];
    if (!f) return;
    const r = new FileReader();
    r.onload = () => {
      try {
        const v = JSON.parse(r.result);
        applyVars(v);
        localStorage.setItem("gv_theme", JSON.stringify(v));
        renderThemeStudio();
      } catch (e) { alert("Invalid JSON: " + e.message); }
    };
    r.readAsText(f);
  };
  window.gvCopyCss = () => {
    const css = ":root {\n" + Object.entries(curVars()).map(([k, v]) => `  ${k}: ${v};`).join("\n") + "\n}";
    navigator.clipboard.writeText(css).then(() => alert("CSS copied to clipboard!"));
  };

  function renderThemeStudio() {
    const cur = curVars();
    const pBtns = Object.keys(PRESETS).map(p => `<button class="btn btn-sm btn-outline-primary" onclick="gvApplyPreset('${p}')">${p}</button>`).join("");
    const pickers = TOKENS.map(([k, label]) => `
      <div class="col-md-6">
        <label class="form-label small mb-1">${label} <code>${k}</code></label>
        <div class="input-group input-group-sm">
          <input type="color" class="form-control form-control-color" value="${cur[k].startsWith('#') ? cur[k] : '#0E2942'}" onchange="gvSetToken('${k}', this.value)" />
          <input type="text" class="form-control" value="${cur[k]}" onchange="gvSetToken('${k}', this.value)" />
        </div>
      </div>`).join("");

    document.getElementById("theme-studio-body").innerHTML = `
      <div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-3">
        <div class="d-flex gap-2 flex-wrap">
          <button class="btn btn-sm btn-primary" onclick="gvExportTheme()"><i class="bi bi-download me-1"></i>Export JSON</button>
          <label class="btn btn-sm btn-outline-secondary mb-0"><i class="bi bi-upload me-1"></i>Import JSON<input type="file" accept=".json" class="d-none" onchange="gvImportTheme(this)" /></label>
          <button class="btn btn-sm btn-outline-secondary" onclick="gvCopyCss()"><i class="bi bi-clipboard me-1"></i>Copy CSS</button>
          <button class="btn btn-sm btn-outline-danger" onclick="gvResetTheme()"><i class="bi bi-arrow-counterclockwise me-1"></i>Reset</button>
        </div>
        <div class="form-check form-switch mb-0">
          <input class="form-check-input" type="checkbox" id="gv-sw-grad" ${isGrad() ? "checked" : ""} onchange="gvApplyGrad(this.checked)" />
          <label class="form-check-label small" for="gv-sw-grad">Sidebar Gradient</label>
        </div>
      </div>
      <div class="mb-3"><span class="small text-muted me-2">Presets:</span><div class="d-inline-flex gap-1 flex-wrap">${pBtns}</div></div>
      <div class="row g-2">${pickers}</div>
      <div class="small text-muted mt-3">Load anytime via: <code>geoview.py --theme geoview_theme.json</code></div>`;
  }

  // Geometry JSON Browser
  let geoParent = null;
  async function browseGeo(path = null) {
    const q = path ? `?path=${encodeURIComponent(path)}` : "";
    const res = await fetch(`/api/geometry/browse${q}`, { cache: "no-store" });
    if (!res.ok) return alert(await res.text());
    const d = await res.json();
    geoParent = d.parent;
    document.getElementById("geo-path-input").value = d.current;
    document.getElementById("geo-btn-up").disabled = !d.parent;
    document.getElementById("geo-shortcuts").innerHTML = (d.shortcuts || []).map(s =>
      `<button class="btn btn-sm btn-outline-info py-0 px-2" onclick="window._gvBrowse('${s.path.replace(/'/g, "\\'")}')"><i class="bi bi-lightning-charge me-1"></i>${s.name}</button>`
    ).join("");
    let html = "";
    for (const dir of d.dirs) {
      html += `<div class="d-flex align-items-center justify-content-between px-2 py-1 border-bottom" style="cursor:pointer" onclick="window._gvBrowse('${dir.path.replace(/'/g, "\\'")}')">
        <span><i class="bi bi-folder-fill text-warning me-2"></i>${dir.name}</span><i class="bi bi-chevron-right small text-muted"></i>
      </div>`;
    }
    for (const f of d.files) {
      html += `<div class="d-flex align-items-center justify-content-between px-2 py-1 border-bottom">
        <span><i class="bi bi-filetype-json text-success me-2"></i><strong>${f.name}</strong> <span class="small text-muted">(${(f.size / 1024).toFixed(1)} KB)</span></span>
        <button class="btn btn-sm btn-primary py-0 px-2" onclick="window._gvLoadGeo('${f.path.replace(/'/g, "\\'")}')">Load</button>
      </div>`;
    }
    document.getElementById("geo-list").innerHTML = html || '<div class="p-2 small text-muted">No directories or .json files found.</div>';
  }

  window._gvBrowse = browseGeo;
  window._gvLoadGeo = async (path) => {
    const res = await fetch("/api/geometry/load", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path }),
    });
    if (!res.ok) return alert(await res.text());
    window.location.reload();
  };

  document.getElementById("rail-geo-browser").onclick = () => {
    document.getElementById("modal-geo-browser").classList.remove("d-none");
    browseGeo();
  };
  document.getElementById("btn-close-geo-browser").onclick = () => document.getElementById("modal-geo-browser").classList.add("d-none");
  document.getElementById("geo-btn-up").onclick = () => { if (geoParent) browseGeo(geoParent); };
  document.getElementById("geo-btn-go").onclick = () => browseGeo(document.getElementById("geo-path-input").value);

  document.getElementById("rail-theme-studio").onclick = () => {
    renderThemeStudio();
    document.getElementById("modal-theme-studio").classList.remove("d-none");
  };
  document.getElementById("btn-close-theme-studio").onclick = () => document.getElementById("modal-theme-studio").classList.add("d-none");

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      document.getElementById("modal-geo-browser").classList.add("d-none");
      document.getElementById("modal-theme-studio").classList.add("d-none");
    }
  });

  // Init from /api/ui-config
  fetch("/api/ui-config", { cache: "no-store" })
    .then(r => r.json())
    .then(cfg => {
      if (cfg.dev_theme) document.getElementById("rail-theme-studio").classList.remove("d-none");
      if (cfg.theme_overrides && Object.keys(cfg.theme_overrides).length) {
        applyVars(cfg.theme_overrides);
      } else {
        const saved = JSON.parse(localStorage.getItem("gv_theme") || "{}");
        if (Object.keys(saved).length) applyVars(saved);
      }
      if (!cfg.has_geometry) {
        document.getElementById("modal-geo-browser").classList.remove("d-none");
        browseGeo();
      }
    })
    .catch(() => {});
})();
