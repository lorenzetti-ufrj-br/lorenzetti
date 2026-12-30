const state = {
  overview: null,
  selectedCampaign: null,
  activeTab: "overview",
  jobFilter: "",
  timer: null,
};

async function api(path, opts = {}) {
  const res = await fetch(path, opts);
  if (!res.ok) throw new Error(await res.text());
  const ct = res.headers.get("content-type") || "";
  return ct.includes("application/json") ? res.json() : res.text();
}

function badgeClass(s) {
  const v = (s || "").toUpperCase();
  if (v === "DONE" || v === "SKIPPED") return "badge-done";
  if (v === "RUNNING") return "badge-run";
  if (v === "PENDING") return "badge-pend";
  if (v === "FAILED") return "badge-fail";
  return "";
}

function progressBar(c) {
  const t = Math.max(1, c.total_jobs);
  return `<div class="bar">
    <div class="bar-done" style="width:${(100 * c.done / t).toFixed(1)}%"></div>
    <div class="bar-run"  style="width:${(100 * c.running / t).toFixed(1)}%"></div>
    <div class="bar-fail" style="width:${(100 * c.failed / t).toFixed(1)}%"></div>
  </div>`;
}

function renderSidebar() {
  const nav = document.getElementById("campaign-nav");
  const ov = state.overview;
  document.getElementById("root-dir-label").textContent = ov.root_dir;
  document.getElementById("readonly-badge").classList.toggle("hidden", !ov.read_only);

  let html = `<button class="nav-item ${!state.selectedCampaign ? "active" : ""}" onclick="selectCampaign(null)">
    <span>All Campaigns</span><span class="small">${ov.total_campaigns}</span>
  </button>`;
  for (const c of ov.campaigns) {
    html += `<button class="nav-item ${state.selectedCampaign === c.name ? "active" : ""}" onclick="selectCampaign('${c.name}')">
      <span>${c.name}</span><span class="small">${c.progress_pct}%</span>
    </button>`;
  }
  nav.innerHTML = html;
}

function renderGlobal() {
  const ov = state.overview;
  document.getElementById("topbar-title").textContent = `All Campaigns (${ov.total_campaigns})`;
  const rows = ov.campaigns.map(c => `
    <tr class="clickable" onclick="selectCampaign('${c.name}')">
      <td><strong>${c.name}</strong> ${c.scout_status ? `<span class="badge badge-run">${c.scout_status}</span>` : ""}</td>
      <td>${c.queue}</td>
      <td>${c.done}</td>
      <td>${c.running}</td>
      <td>${c.failed}</td>
      <td>${c.remaining}</td>
      <td>${progressBar(c)}<span class="small muted">${c.progress_pct}%</span></td>
    </tr>`).join("");

  document.getElementById("content").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi"><div class="kpi-label">Total Jobs</div><div class="kpi-val">${ov.total_jobs}</div></div>
      <div class="kpi kpi-done"><div class="kpi-label">Finished</div><div class="kpi-val">${ov.done}</div></div>
      <div class="kpi kpi-run"><div class="kpi-label">Running</div><div class="kpi-val">${ov.running}</div></div>
      <div class="kpi kpi-pend"><div class="kpi-label">Pending</div><div class="kpi-val">${ov.pending}</div></div>
      <div class="kpi kpi-fail"><div class="kpi-label">Failed</div><div class="kpi-val">${ov.failed}</div></div>
      <div class="kpi"><div class="kpi-label">Remaining</div><div class="kpi-val">${ov.remaining}</div></div>
    </div>
    <div class="card">
      <div class="card-header"><strong>Campaigns</strong></div>
      <table>
        <thead><tr><th>Campaign</th><th>Queue</th><th>Done</th><th>Run</th><th>Failed</th><th>Remaining</th><th>Progress</th></tr></thead>
        <tbody>${rows || '<tr><td colspan="7" class="muted">No campaigns found.</td></tr>'}</tbody>
      </table>
    </div>`;
}

async function renderCampaign() {
  const name = state.selectedCampaign;
  const ro = state.overview.read_only;
  const c = await api(`/api/campaigns/${encodeURIComponent(name)}/summary`);
  document.getElementById("topbar-title").textContent = `${c.name} (${c.progress_pct}%)`;

  const actionBtns = ro ? "" : `
    <div style="display:flex;gap:8px;flex-wrap:wrap">
      <button class="btn btn-primary" onclick="doAction('${name}','retry',{})">↻ Retry Failed</button>
      <button class="btn btn-warn" onclick="doAction('${name}','hold',{})">⏸ Hold</button>
      <button class="btn btn-secondary" onclick="doAction('${name}','release',{})">▶ Release</button>
      <button class="btn btn-danger" onclick="confirmCancel('${name}')">✕ Cancel Campaign</button>
    </div>`;

  let tabBody = "";
  if (state.activeTab === "overview") {
    const srows = c.stages.map(s => `
      <tr><td><strong>${s.name}</strong></td><td>${s.done}</td><td>${s.running}</td><td>${s.failed}</td><td>${s.remaining}</td><td>${s.avg_duration_s ?? "-"} s</td></tr>`).join("");
    tabBody = `<table><thead><tr><th>Stage</th><th>Done</th><th>Running</th><th>Failed</th><th>Remaining</th><th>Avg Time</th></tr></thead><tbody>${srows}</tbody></table>`;
  } else if (state.activeTab === "jobs") {
    const q = state.jobFilter ? `?state=${state.jobFilter}` : "";
    const data = await api(`/api/campaigns/${encodeURIComponent(name)}/jobs${q}`);
    const jrows = data.items.map(j => `
      <tr class="clickable" onclick="openJob('${name}', ${j.task_id})">
        <td>task_${String(j.task_id).padStart(4, "0")}</td>
        <td><span class="badge ${badgeClass(j.state)}">${j.state}</span></td>
        <td>${j.current_stage || "-"}</td>
        <td>${j.hostname || "-"}</td>
        <td>${j.slurm_job_id || "-"}</td>
        <td class="small muted">${j.updated_at || "-"}</td>
      </tr>`).join("");
    tabBody = `
      <div style="margin-bottom:10px;display:flex;gap:8px">
        <select class="select" onchange="state.jobFilter=this.value;renderCampaign()">
          <option value="" ${!state.jobFilter ? "selected" : ""}>All States</option>
          <option value="DONE" ${state.jobFilter==="DONE"?"selected":""}>DONE</option>
          <option value="RUNNING" ${state.jobFilter==="RUNNING"?"selected":""}>RUNNING</option>
          <option value="PENDING" ${state.jobFilter==="PENDING"?"selected":""}>PENDING</option>
          <option value="FAILED" ${state.jobFilter==="FAILED"?"selected":""}>FAILED</option>
        </select>
        <span class="small muted">Showing ${data.items.length} / ${data.total}</span>
      </div>
      <table><thead><tr><th>Task</th><th>State</th><th>Current Stage</th><th>Host</th><th>SLURM ID</th><th>Updated</th></tr></thead><tbody>${jrows}</tbody></table>`;
  } else if (state.activeTab === "errors") {
    const errs = await api(`/api/campaigns/${encodeURIComponent(name)}/errors`);
    tabBody = errs.length === 0 ? `<div class="muted">No failed tasks.</div>` : errs.map(e => `
      <div class="card" style="margin-bottom:10px">
        <div><span class="badge badge-fail">${e.stage}</span> <strong>${e.reason}</strong> — ${e.count} tasks (${e.compressed_ids})</div>
        <div class="small muted" style="margin:4px 0">Hosts: ${e.hostnames.join(", ") || "-"} | Log: ${e.sample_log || "-"}</div>
        <pre class="log-box">${(e.sample_error_tail || "").replace(/</g, "&lt;")}</pre>
      </div>`).join("");
  } else if (state.activeTab === "config") {
    const cfg = await api(`/api/campaigns/${encodeURIComponent(name)}/config`);
    tabBody = `<pre class="log-box">${(cfg.raw_yaml || JSON.stringify(cfg.parsed, null, 2)).replace(/</g, "&lt;")}</pre>`;
  }

  document.getElementById("content").innerHTML = `
    <div class="card">
      <div class="card-header">
        <div><strong>${c.name}</strong> ${c.scout_status ? `<span class="badge badge-run">${c.scout_status}</span>` : ""} <span class="small muted">(${c.path})</span></div>
        ${actionBtns}
      </div>
      <div class="kpi-grid">
        <div class="kpi kpi-done"><div class="kpi-label">Finished</div><div class="kpi-val">${c.done}</div></div>
        <div class="kpi kpi-run"><div class="kpi-label">Running</div><div class="kpi-val">${c.running}</div></div>
        <div class="kpi kpi-pend"><div class="kpi-label">Pending</div><div class="kpi-val">${c.pending}</div></div>
        <div class="kpi kpi-fail"><div class="kpi-label">Failed</div><div class="kpi-val">${c.failed}</div></div>
        <div class="kpi"><div class="kpi-label">Remaining</div><div class="kpi-val">${c.remaining}</div></div>
      </div>
    </div>
    <div class="card">
      <div class="tabs">
        ${["overview", "jobs", "errors", "config"].map(t => `<button class="tab ${state.activeTab === t ? "active" : ""}" onclick="state.activeTab='${t}';renderCampaign()">${t.toUpperCase()}</button>`).join("")}
      </div>
      ${tabBody}
    </div>`;
}

async function openJob(name, taskId) {
  const j = await api(`/api/campaigns/${encodeURIComponent(name)}/jobs/${taskId}`);
  const ro = state.overview.read_only;
  const stageNames = Object.keys(j.stages);
  document.getElementById("modal-title").textContent = `Job task_${String(taskId).padStart(4, "0")} — ${j.state} (${j.hostname || "-"})`;

  const pills = stageNames.map(s => {
    const se = j.stages[s];
    return `<button class="tab" onclick="loadJobLog('${name}', ${taskId}, '${s}')">${s}: <span class="badge ${badgeClass(se.status)}">${se.status}</span> (${se.duration_s}s)</button>`;
  }).join("");

  const jobBtns = ro ? "" : `
    <div style="display:flex;gap:8px;margin-bottom:10px">
      <button class="btn btn-primary" onclick="doAction('${name}','retry',{jobs:'${taskId}'})">↻ Retry Job</button>
      <button class="btn btn-danger" onclick="doAction('${name}','cancel',{jobs:'${taskId}'})">✕ Cancel Job</button>
    </div>`;

  document.getElementById("modal-body").innerHTML = `${jobBtns}<div class="stage-pills">${pills || '<span class="muted">No stages recorded yet.</span>'}</div><pre id="job-log-box" class="log-box">Select a stage above to inspect its log.</pre>`;
  document.getElementById("job-modal").classList.remove("hidden");
  if (stageNames.length) loadJobLog(name, taskId, stageNames[stageNames.length - 1]);
}

async function loadJobLog(name, taskId, stage) {
  const txt = await api(`/api/campaigns/${encodeURIComponent(name)}/jobs/${taskId}/logs/${stage}`);
  document.getElementById("job-log-box").textContent = txt;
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

function selectCampaign(name) {
  state.selectedCampaign = name;
  state.activeTab = "overview";
  renderSidebar();
  if (name) renderCampaign(); else renderGlobal();
}

async function refresh() {
  state.overview = await api("/api/campaigns");
  if (state.overview.mode === "single" && !state.selectedCampaign && state.overview.campaigns.length === 1) {
    state.selectedCampaign = state.overview.campaigns[0].name;
  }
  renderSidebar();
  if (state.selectedCampaign) await renderCampaign(); else renderGlobal();
}

document.getElementById("btn-refresh").onclick = refresh;
document.getElementById("modal-close").onclick = () => document.getElementById("job-modal").classList.add("hidden");
document.getElementById("btn-theme").onclick = () => {
  const cur = document.documentElement.getAttribute("data-theme");
  document.documentElement.setAttribute("data-theme", cur === "dark" ? "light" : "dark");
};
document.getElementById("refresh-select").onchange = (e) => {
  clearInterval(state.timer);
  const ms = Number(e.target.value);
  if (ms > 0) state.timer = setInterval(refresh, ms);
};

refresh();
state.timer = setInterval(refresh, 10000);
