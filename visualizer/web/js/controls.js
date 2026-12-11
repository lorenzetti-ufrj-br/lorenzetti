/**
 * controls.js - Main UI orchestrator connecting FastAPI, ColorManager, Visualizer3D, and Drawing2DEditor.
 */
(async function initGeoView() {
  const statusFile = document.getElementById("status-file");
  let geometryData;
  try {
    const res = await fetch("/api/geometry");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    geometryData = await res.json();
  } catch (err) {
    statusFile.textContent = `Erro ao carregar /api/geometry: ${err.message}`;
    return;
  }

  const meta = geometryData.metadata || {};
  statusFile.textContent = `${meta.detector || "Detector"} v${meta.version || "1.0"} | ${geometryData.volumes.length} volumes`;

  const colorManager = new ColorManager(geometryData.presets);
  let vis3d = null;
  try {
    if (typeof THREE !== "undefined" && typeof THREE.OrbitControls === "function") {
      vis3d = new Visualizer3D("canvas-3d", colorManager);
      vis3d.loadGeometry(geometryData);
      new GridInspector(vis3d);
    } else {
      document.getElementById("canvas-3d").innerHTML =
        '<div style="padding:24px;color:#94a3b8">3D WebGL indisponível (Three.js/OrbitControls não carregado). Use as abas 2D R-Z ou 2D X-Y.</div>';
    }
  } catch (err) {
    console.error("Visualizer3D init error:", err);
  }

  const editor2d = new Drawing2DEditor("svg-2d", colorManager, () => renderAnnotationList());
  let activeView = "3d";
  let drawingConfigs = { rz: null, xy: null };

  async function ensure2DConfig(view, zSlice = 0) {
    const r = await fetch(`/api/scene/2d?view=${view}&z_slice_mm=${zSlice}`);
    drawingConfigs[view] = await r.json();
    return drawingConfigs[view];
  }

  function syncAllViews() {
    if (vis3d) vis3d.refreshStyles();
    if (activeView !== "3d") editor2d.render();
  }

  function buildModuleTree() {
    const container = document.getElementById("module-tree");
    container.innerHTML = "";
    for (const [grp, volNames] of Object.entries(geometryData.groups || {})) {
      const block = document.createElement("div");
      block.className = "group-block";

      const header = document.createElement("div");
      header.className = "group-header";

      const grpChk = document.createElement("input");
      grpChk.type = "checkbox";
      grpChk.checked = true;

      const grpColor = document.createElement("input");
      grpColor.type = "color";
      grpColor.value = colorManager.getColor(volNames[0], grp);

      const title = document.createElement("span");
      title.textContent = `${grp} (${volNames.length})`;

      header.append(grpChk, grpColor, title);
      block.appendChild(header);

      const items = document.createElement("div");
      items.className = "group-items";

      grpChk.addEventListener("change", () => {
        volNames.forEach((vn) => colorManager.setVisible(vn, grpChk.checked));
        items.querySelectorAll("input[type='checkbox']").forEach((c) => (c.checked = grpChk.checked));
        syncAllViews();
      });

      grpColor.addEventListener("input", () => {
        colorManager.setGroupColor(grp, grpColor.value);
        volNames.forEach((vn) => delete colorManager.theme.volumes[vn]);
        items.querySelectorAll("input[type='color']").forEach((c) => (c.value = grpColor.value));
        syncAllViews();
      });

      for (const vn of volNames) {
        const row = document.createElement("div");
        row.className = "vol-row";
        const left = document.createElement("label");
        const vChk = document.createElement("input");
        vChk.type = "checkbox";
        vChk.checked = colorManager.isVisible(vn);
        vChk.addEventListener("change", () => {
          colorManager.setVisible(vn, vChk.checked);
          syncAllViews();
        });
        left.append(vChk, document.createTextNode(" " + vn));

        const vCol = document.createElement("input");
        vCol.type = "color";
        vCol.value = colorManager.getColor(vn, grp);
        vCol.addEventListener("input", () => {
          colorManager.setVolumeColor(vn, vCol.value);
          syncAllViews();
        });

        row.append(left, vCol);
        items.appendChild(row);
      }

      block.appendChild(items);
      container.appendChild(block);
    }
  }

  function renderAnnotationList() {
    const list = document.getElementById("annotation-list");
    list.innerHTML = "";
    const cfg = drawingConfigs[activeView];
    if (!cfg) return;
    for (const lbl of cfg.labels) {
      const row = document.createElement("div");
      row.className = "annot-row";
      const chk = document.createElement("input");
      chk.type = "checkbox";
      chk.checked = lbl.visible;
      chk.addEventListener("change", () => {
        lbl.visible = chk.checked;
        editor2d.render();
      });
      const txt = document.createElement("span");
      txt.textContent = lbl.text;
      const del = document.createElement("button");
      del.className = "icon-btn";
      del.textContent = "×";
      del.addEventListener("click", () => {
        cfg.labels = cfg.labels.filter((l) => l.id !== lbl.id);
        editor2d.render();
        renderAnnotationList();
      });
      row.append(chk, txt, del);
      list.appendChild(row);
    }
  }

  // Inline label popover
  const popover = document.getElementById("label-popover");
  let editingLabel = null;
  editor2d.onEditLabel = (item, cx, cy) => {
    editingLabel = item;
    document.getElementById("pop-text").value = item.text;
    document.getElementById("pop-size").value = item.fontsize;
    document.getElementById("pop-bold").checked = item.bold;
    document.getElementById("pop-leader").checked = item.show_leader;
    document.getElementById("pop-color").value = item.color;
    popover.style.left = `${Math.min(cx, window.innerWidth - 260)}px`;
    popover.style.top = `${Math.min(cy, window.innerHeight - 160)}px`;
    popover.classList.remove("hidden");
  };
  document.getElementById("pop-apply").addEventListener("click", () => {
    if (!editingLabel) return;
    editingLabel.text = document.getElementById("pop-text").value;
    editingLabel.fontsize = parseFloat(document.getElementById("pop-size").value) || 9.5;
    editingLabel.bold = document.getElementById("pop-bold").checked;
    editingLabel.show_leader = document.getElementById("pop-leader").checked;
    editingLabel.color = document.getElementById("pop-color").value;
    popover.classList.add("hidden");
    editor2d.render();
    renderAnnotationList();
  });
  document.getElementById("pop-delete").addEventListener("click", () => {
    if (!editingLabel || !drawingConfigs[activeView]) return;
    drawingConfigs[activeView].labels = drawingConfigs[activeView].labels.filter((l) => l.id !== editingLabel.id);
    popover.classList.add("hidden");
    editor2d.render();
    renderAnnotationList();
  });
  document.getElementById("pop-close").addEventListener("click", () => popover.classList.add("hidden"));

  // View switching
  document.querySelectorAll(".view-tab").forEach((btn) => {
    btn.addEventListener("click", async () => {
      document.querySelectorAll(".view-tab").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      activeView = btn.dataset.view;

      document.getElementById("canvas-3d").classList.toggle("hidden", activeView !== "3d");
      document.getElementById("canvas-2d").classList.toggle("hidden", activeView === "3d");
      document.getElementById("toolbar-3d").classList.toggle("hidden", activeView !== "3d");
      document.getElementById("toolbar-rz").classList.toggle("hidden", activeView !== "rz");
      document.getElementById("toolbar-xy").classList.toggle("hidden", activeView !== "xy");

      if (activeView === "3d") {
        vis3d.resize();
      } else {
        if (!drawingConfigs[activeView]) {
          await ensure2DConfig(activeView, parseFloat(document.getElementById("slider-zslice").value) || 0);
        }
        editor2d.setData(geometryData, drawingConfigs[activeView]);
        renderAnnotationList();
      }
    });
  });

  // Sidebar tabs & toggle
  document.getElementById("btn-toggle-sidebar").addEventListener("click", () => {
    document.getElementById("sidebar").classList.toggle("collapsed");
    setTimeout(() => vis3d.resize(), 50);
  });
  document.querySelectorAll(".sidebar-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".sidebar-tab").forEach((t) => t.classList.remove("active"));
      document.querySelectorAll(".sidebar-panel").forEach((p) => p.classList.remove("active"));
      tab.classList.add("active");
      document.getElementById(tab.dataset.panel).classList.add("active");
    });
  });

  // Presets & visibility buttons
  document.getElementById("select-preset").addEventListener("change", (e) => {
    colorManager.setPreset(e.target.value);
    buildModuleTree();
    syncAllViews();
  });
  document.getElementById("btn-show-all").addEventListener("click", () => {
    geometryData.volumes.forEach((v) => colorManager.setVisible(v.name, true));
    buildModuleTree();
    syncAllViews();
  });
  document.getElementById("btn-hide-all").addEventListener("click", () => {
    geometryData.volumes.forEach((v) => colorManager.setVisible(v.name, false));
    buildModuleTree();
    syncAllViews();
  });

  // 3D controls
  document.getElementById("slider-wedge").addEventListener("input", (e) => {
    vis3d.wedgeAngle = parseFloat(e.target.value);
    document.getElementById("val-wedge").textContent = `${vis3d.wedgeAngle}°`;
    vis3d.rebuildMeshes();
  });
  document.getElementById("slider-opacity").addEventListener("input", (e) => {
    vis3d.globalOpacity = parseFloat(e.target.value) / 100.0;
    document.getElementById("val-opacity").textContent = `${e.target.value}%`;
    vis3d.refreshStyles();
  });
  document.getElementById("chk-axial").addEventListener("change", (e) => {
    vis3d.axialCut = e.target.checked;
    vis3d.rebuildMeshes();
  });
  document.getElementById("chk-axes").addEventListener("change", (e) => {
    vis3d.axesHelper.visible = e.target.checked;
  });
  document.querySelectorAll(".cam-btn").forEach((b) => {
    b.addEventListener("click", () => vis3d.setCameraPreset(b.dataset.cam));
  });

  // 2D & 3D cell grid toggle
  document.getElementById("chk-cells").addEventListener("change", (e) => {
    if (drawingConfigs.rz) drawingConfigs.rz.show_cells = e.target.checked;
    if (drawingConfigs.xy) drawingConfigs.xy.show_cells = e.target.checked;
    if (vis3d) vis3d.setShowCells(e.target.checked);
    if (activeView !== "3d") editor2d.render();
  });

  // Event Display loading (if server was started with -e/--event-file)
  let currentEventIdx = 0;
  let eventInfo = { loaded: false, n_events: 0 };
  async function loadEvent(idx) {
    const minE = parseFloat(document.getElementById("input-min-e").value) || 50;
    const r = await fetch(`/api/event?idx=${idx}&min_e=${minE}`);
    const ev = await r.json();
    currentEventIdx = ev.event || 0;
    document.getElementById("val-evt-idx").textContent = `Evento ${currentEventIdx} / ${Math.max(0, (ev.n_events || 1) - 1)} (${ev.cells.length} células)`;
    editor2d.setEventData(ev);
    if (vis3d) vis3d.setEventData(ev, minE);
  }
  try {
    const er = await fetch("/api/event/info");
    eventInfo = await er.json();
    if (eventInfo.loaded) {
      document.getElementById("event-box").classList.remove("hidden");
      document.getElementById("event-file-label").textContent = `Event Display (${eventInfo.tier}: ${eventInfo.filename})`;
      await loadEvent(0);
    }
  } catch (_) {}

  document.getElementById("btn-prev-evt").addEventListener("click", () => {
    if (eventInfo.loaded && currentEventIdx > 0) loadEvent(currentEventIdx - 1);
  });
  document.getElementById("btn-next-evt").addEventListener("click", () => {
    if (eventInfo.loaded && currentEventIdx + 1 < eventInfo.n_events) loadEvent(currentEventIdx + 1);
  });
  document.getElementById("input-min-e").addEventListener("change", () => {
    if (eventInfo.loaded) loadEvent(currentEventIdx);
  });

  document.getElementById("select-symmetry").addEventListener("change", (e) => {
    if (drawingConfigs.rz) {
      drawingConfigs.rz.symmetry = e.target.value;
      editor2d.render();
    }
  });
  document.getElementById("slider-zslice").addEventListener("input", async (e) => {
    const z = parseFloat(e.target.value);
    document.getElementById("val-zslice").textContent = `${z} mm`;
    if (activeView === "xy") {
      await ensure2DConfig("xy", z);
      editor2d.setData(geometryData, drawingConfigs.xy);
      renderAnnotationList();
    }
  });
  document.querySelectorAll(".z-preset").forEach((b) => {
    b.addEventListener("click", async () => {
      const z = parseFloat(b.dataset.z);
      document.getElementById("slider-zslice").value = z;
      document.getElementById("val-zslice").textContent = `${z} mm`;
      await ensure2DConfig("xy", z);
      editor2d.setData(geometryData, drawingConfigs.xy);
      renderAnnotationList();
    });
  });
  document.getElementById("btn-add-label").addEventListener("click", () => {
    const cfg = drawingConfigs[activeView];
    if (!cfg) return;
    cfg.labels.push({
      id: `lbl_custom_${Date.now()}`,
      text: "Nova Anotação",
      anchor_x: 0,
      anchor_y: 2000,
      x: 500,
      y: 3500,
      fontsize: 10,
      color: "#111827",
      bold: false,
      rotation: 0,
      show_leader: true,
      visible: true,
    });
    editor2d.render();
    renderAnnotationList();
  });
  document.getElementById("btn-add-dim").addEventListener("click", () => {
    const cfg = drawingConfigs[activeView];
    if (!cfg) return;
    cfg.dimensions.push({
      id: `dim_custom_${Date.now()}`,
      kind: "free",
      x1: -2000,
      y1: 4200,
      x2: 2000,
      y2: 4200,
      text: "4000 mm",
      text_x: 0,
      text_y: 4450,
      fontsize: 9,
      color: "#1f2937",
      visible: true,
    });
    editor2d.render();
  });
  document.getElementById("btn-reset-2d").addEventListener("click", async () => {
    if (activeView === "3d") return;
    await ensure2DConfig(activeView, parseFloat(document.getElementById("slider-zslice").value) || 0);
    editor2d.setData(geometryData, drawingConfigs[activeView]);
    renderAnnotationList();
  });

  // Keyboard navigation (Arrow keys: pan/nudge, Shift+Arrows: orbit 3D, +/-: zoom, R: reset, Del: delete label)
  window.addEventListener("keydown", (e) => {
    if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) return;
    if (e.key === "ArrowLeft" || e.key === "ArrowRight" || e.key === "ArrowUp" || e.key === "ArrowDown") {
      e.preventDefault();
      const dx = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      const dy = e.key === "ArrowUp" ? 1 : e.key === "ArrowDown" ? -1 : 0;
      if (activeView === "3d") {
        if (e.shiftKey) vis3d.orbitByArrows(dx, -dy);
        else vis3d.panByArrows(dx, dy);
      } else {
        editor2d.panOrNudge(dx, dy);
      }
    } else if (activeView === "3d" && (e.key === "+" || e.key === "=")) {
      vis3d.zoomByFactor(0.9);
    } else if (activeView === "3d" && e.key === "-") {
      vis3d.zoomByFactor(1.1);
    } else if (activeView === "3d" && (e.key === "r" || e.key === "R")) {
      vis3d.setCameraPreset("iso");
    } else if (activeView !== "3d" && (e.key === "Delete" || e.key === "Backspace")) {
      editor2d.deleteSelected();
    }
  });

  // Build current DrawingConfig payload for export or save
  function buildExportPayload(format = "pdf", bg = "white", figsize = [14, 8]) {
    const base =
      activeView === "3d"
        ? { view: "3d", camera_3d: vis3d.getCameraState(), labels: [], dimensions: [] }
        : { ...(drawingConfigs[activeView] || { view: activeView }) };
    return {
      ...base,
      view: activeView,
      output_format: format,
      background: bg,
      figsize,
      show_cells: document.getElementById("chk-cells").checked,
      show_eta_rays: document.getElementById("chk-eta-rays").checked,
      show_legend: document.getElementById("chk-legend").checked,
      show_magfield: document.getElementById("chk-magfield").checked,
      event_index: eventInfo.loaded ? currentEventIdx : null,
      min_energy_mev: parseFloat(document.getElementById("input-min-e").value) || 50,
      colors: colorManager.theme,
      hidden_volumes: Array.from(colorManager.hiddenVolumes),
    };
  }

  // Save / Load layout JSON
  document.getElementById("btn-save-layout").addEventListener("click", () => {
    const blob = new Blob([JSON.stringify(buildExportPayload(), null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `geoview_layout_${activeView}.json`;
    a.click();
  });
  document.getElementById("input-load-layout").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const cfg = JSON.parse(await file.text());
    if (cfg.colors) colorManager.theme = cfg.colors;
    colorManager.hiddenVolumes = new Set(cfg.hidden_volumes || []);
    if (cfg.view === "rz" || cfg.view === "xy") {
      drawingConfigs[cfg.view] = cfg;
      editor2d.setData(geometryData, cfg);
    }
    buildModuleTree();
    syncAllViews();
    renderAnnotationList();
  });

  // Export PDF Modal
  const exportModal = document.getElementById("export-modal");
  document.getElementById("btn-open-export").addEventListener("click", () => exportModal.classList.remove("hidden"));
  document.getElementById("btn-cancel-export").addEventListener("click", () => exportModal.classList.add("hidden"));
  document.getElementById("btn-confirm-export").addEventListener("click", async () => {
    const fmt = document.getElementById("export-format").value;
    const bg = document.getElementById("export-bg").value;
    const size = document.getElementById("export-size").value.split(",").map(Number);
    const payload = buildExportPayload(fmt, bg, size);

    const resp = await fetch("/api/export_pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const blob = await resp.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${(meta.detector || "detector").toLowerCase()}_${activeView}.${fmt}`;
    a.click();
    exportModal.classList.add("hidden");
  });

  buildModuleTree();
})();
