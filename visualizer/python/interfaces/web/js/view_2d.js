const SVG_NS = "http://www.w3.org/2000/svg";

function svgEl(tag, attrs = {}, text = "") {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  if (text) el.textContent = text;
  return el;
}

function resolveSvgFill(defs, volName, color, theme) {
  const pat = (theme.volume_patterns || {})[volName] || "solid";
  if (pat === "solid") return color;
  const safeId = `pat_${volName.replace(/[^a-zA-Z0-9]/g, "_")}_${pat}`;
  if (pat === "gradient") {
    const grad = svgEl("linearGradient", { id: safeId, x1: "0%", y1: "0%", x2: "100%", y2: "100%" });
    grad.appendChild(svgEl("stop", { offset: "0%", "stop-color": color, "stop-opacity": "0.95" }));
    grad.appendChild(svgEl("stop", { offset: "100%", "stop-color": "#0E2942", "stop-opacity": "0.85" }));
    defs.appendChild(grad);
    return `url(#${safeId})`;
  }
  const p = svgEl("pattern", { id: safeId, width: 8, height: 8, patternUnits: "userSpaceOnUse" });
  p.appendChild(svgEl("rect", { width: 8, height: 8, fill: color }));
  if (pat === "hatch_diag" || pat === "hatch_cross") {
    p.appendChild(svgEl("path", { d: "M-2,2 l4,-4 M0,8 l8,-8 M6,10 l4,-4", stroke: "#0E2942", "stroke-width": 1.2, opacity: 0.6 }));
  }
  if (pat === "hatch_cross") {
    p.appendChild(svgEl("path", { d: "M-2,6 l4,4 M0,0 l8,8 M6,-2 l4,4", stroke: "#0E2942", "stroke-width": 1.2, opacity: 0.6 }));
  }
  if (pat === "hatch_dots") {
    p.appendChild(svgEl("circle", { cx: 4, cy: 4, r: 1.4, fill: "#0E2942", opacity: 0.6 }));
  }
  defs.appendChild(p);
  return `url(#${safeId})`;
}

/**
 * Interactive 2D R-Z Longitudinal SVG Renderer with draggable/editable labels.
 */
export function renderRZ(svg, geometry, theme, opts, labels, resolveColor) {
  svg.innerHTML = "";
  const defs = svgEl("defs");
  svg.appendChild(defs);
  const W = 1000, H = 580, pad = 55;
  const vols = geometry.volumes || [];
  const rmaxAll = Math.max(1000, ...vols.map((v) => v.rmax));
  const zmaxAll = Math.max(1000, ...vols.map((v) => Math.max(Math.abs(v.zmin), Math.abs(v.zmax))));

  const zLo = opts.symmetry === "quadrant" ? 0 : -zmaxAll * 1.08;
  const zHi = zmaxAll * 1.12;
  const rLo = opts.symmetry === "full" ? -rmaxAll * 1.12 : 0;
  const rHi = rmaxAll * 1.12;

  const scale = Math.min((W - 2 * pad) / (zHi - zLo), (H - 2 * pad) / (rHi - rLo));
  const ox = pad + (W - 2 * pad - (zHi - zLo) * scale) / 2 - zLo * scale;
  const oy = H - pad - (H - 2 * pad - (rHi - rLo) * scale) / 2 + rLo * scale;
  const tx = (z) => ox + z * scale;
  const ty = (r) => oy - r * scale;
  svg._worldTransform = { ox, oy, scale };

  // Axes
  svg.appendChild(svgEl("line", { x1: pad, y1: ty(0), x2: W - pad, y2: ty(0), stroke: "#94a3b8", "stroke-dasharray": "4,4" }));
  svg.appendChild(svgEl("line", { x1: tx(0), y1: pad, x2: tx(0), y2: H - pad, stroke: "#94a3b8", "stroke-dasharray": "4,4" }));

  // Volumes
  for (const v of vols) {
    if (v.is_solenoid && !opts.showSolenoid) continue;
    const color = resolveColor(v, theme);
    if (!color || v.rmax <= v.rmin || v.zmax <= v.zmin) continue;
    const z0 = opts.symmetry === "quadrant" ? Math.max(0, v.zmin) : v.zmin;
    if (v.zmax <= z0) continue;

    const signs = opts.symmetry === "full" ? [1, -1] : [1];
    for (const s of signs) {
      const yTop = s > 0 ? ty(v.rmax) : ty(-v.rmin);
      const hRect = (v.rmax - v.rmin) * scale;
      const fill = resolveSvgFill(defs, v.name, color, theme);
      const rect = svgEl("rect", {
        x: tx(z0),
        y: yTop,
        width: (v.zmax - z0) * scale,
        height: hRect,
        fill,
        "fill-opacity": 0.78,
        stroke: "#0E2942",
        "stroke-width": 0.8,
      });
      rect.appendChild(svgEl("title", {}, `${v.name} (${v.group}) | R: ${v.rmin}–${v.rmax} mm | Z: ${v.zmin}–${v.zmax} mm`));
      svg.appendChild(rect);
    }
  }

  // Eta rays
  if (opts.showEta) {
    for (const eta of [0.5, 1.0, 1.5, 2.0, 2.5, 3.2]) {
      const theta = 2 * Math.atan(Math.exp(-eta));
      const rEnd = Math.min(rmaxAll * 1.05, zmaxAll * Math.tan(theta));
      const zEnd = rEnd / Math.tan(theta);
      for (const sz of opts.symmetry === "quadrant" ? [1] : [1, -1]) {
        svg.appendChild(svgEl("line", {
          x1: tx(0), y1: ty(0), x2: tx(sz * zEnd), y2: ty(rEnd),
          stroke: "#64748b", "stroke-width": 0.8, "stroke-dasharray": "3,3", opacity: 0.55,
        }));
      }
    }
  }

  // Dimensions
  if (opts.showDims) {
    svg.appendChild(svgEl("text", { x: tx(zmaxAll * 1.02), y: ty(rmaxAll * 0.5), fill: "currentColor", "font-size": 12 }, `R_max = ${rmaxAll.toFixed(0)} mm`));
    svg.appendChild(svgEl("text", { x: tx(opts.symmetry === "quadrant" ? zmaxAll * 0.5 : 0), y: ty(rmaxAll * 1.06), fill: "currentColor", "font-size": 12, "text-anchor": "middle" }, `L_Z = ${(2 * zmaxAll).toFixed(0)} mm`));
  }

  // Draggable / editable labels
  for (const lbl of labels) {
    const txt = svgEl("text", {
      x: tx(lbl.x), y: ty(lbl.y), fill: "currentColor", "font-size": 13, class: "draggable-label",
    }, lbl.text);

    let dragging = false;
    txt.addEventListener("mousedown", (e) => { dragging = true; e.preventDefault(); });
    window.addEventListener("mousemove", (e) => {
      if (!dragging) return;
      const pt = svg.getBoundingClientRect();
      const sx = ((e.clientX - pt.left) / pt.width) * W;
      const sy = ((e.clientY - pt.top) / pt.height) * H;
      lbl.x = (sx - ox) / scale;
      lbl.y = (oy - sy) / scale;
      txt.setAttribute("x", sx);
      txt.setAttribute("y", sy);
    });
    window.addEventListener("mouseup", () => { dragging = false; });
    txt.addEventListener("dblclick", () => {
      const next = prompt("Editar texto:", lbl.text);
      if (next !== null) { lbl.text = next; txt.textContent = next; }
    });
    svg.appendChild(txt);
  }
}

/**
 * Interactive 2D X-Y Transverse SVG Renderer at longitudinal slice Z.
 */
export function renderXY(svg, geometry, theme, opts, resolveColor) {
  svg.innerHTML = "";
  const defs = svgEl("defs");
  svg.appendChild(defs);
  const W = 800, H = 580, pad = 45;
  const vols = (geometry.volumes || []).filter((v) => v.zmin <= opts.zSlice && opts.zSlice <= v.zmax);
  const rmaxAll = Math.max(1000, ...(geometry.volumes || []).map((v) => v.rmax));
  const scale = Math.min(W - 2 * pad, H - 2 * pad) / (2 * rmaxAll * 1.08);
  const cx = W / 2, cy = H / 2;
  svg._worldTransform = { ox: cx, oy: cy, scale };

  for (const v of vols) {
    const color = resolveColor(v, theme);
    if (!color || v.rmax <= v.rmin) continue;
    const rOuter = v.rmax * scale;
    const rInner = v.rmin * scale;
    const d = [
      `M ${cx + rOuter} ${cy}`,
      `A ${rOuter} ${rOuter} 0 1 0 ${cx - rOuter} ${cy}`,
      `A ${rOuter} ${rOuter} 0 1 0 ${cx + rOuter} ${cy}`,
      rInner > 0.5 ? `M ${cx + rInner} ${cy} A ${rInner} ${rInner} 0 1 1 ${cx - rInner} ${cy} A ${rInner} ${rInner} 0 1 1 ${cx + rInner} ${cy}` : "",
    ].join(" ");
    const fill = resolveSvgFill(defs, v.name, color, theme);
    const path = svgEl("path", { d, fill, "fill-rule": "evenodd", "fill-opacity": 0.78, stroke: "#0E2942", "stroke-width": 0.8 });
    path.appendChild(svgEl("title", {}, `${v.name} (${v.group}) | R: ${v.rmin}–${v.rmax} mm`));
    svg.appendChild(path);
  }

  if (opts.showPhi) {
    for (let k = 0; k < 16; k++) {
      const a = (2 * Math.PI * k) / 16;
      svg.appendChild(svgEl("line", {
        x1: cx, y1: cy,
        x2: cx + rmaxAll * 1.04 * scale * Math.cos(a),
        y2: cy - rmaxAll * 1.04 * scale * Math.sin(a),
        stroke: "#64748b", "stroke-width": 0.7, "stroke-dasharray": "3,3", opacity: 0.4,
      }));
    }
  }
  return vols;
}

/**
 * Attaches mouse-wheel zoom (cursor-centered), background drag pan,
 * and keyboard arrow-key pan (Shift for fine step) to an SVG viewport.
 */
export function attachSvgPanZoom(svg, baseW, baseH) {
  const vb = { x: 0, y: 0, w: baseW, h: baseH };

  const apply = () => svg.setAttribute("viewBox", `${vb.x} ${vb.y} ${vb.w} ${vb.h}`);
  const reset = () => {
    vb.x = 0; vb.y = 0; vb.w = baseW; vb.h = baseH;
    apply();
  };

  // Mouse-wheel zoom centered on cursor
  svg.addEventListener("wheel", (e) => {
    e.preventDefault();
    const rect = svg.getBoundingClientRect();
    const mx = (e.clientX - rect.left) / rect.width;
    const my = (e.clientY - rect.top) / rect.height;
    const factor = e.deltaY > 0 ? 1.12 : 1 / 1.12;
    const newW = Math.max(baseW * 0.1, Math.min(baseW * 4, vb.w * factor));
    const newH = Math.max(baseH * 0.1, Math.min(baseH * 4, vb.h * factor));
    vb.x += (vb.w - newW) * mx;
    vb.y += (vb.h - newH) * my;
    vb.w = newW;
    vb.h = newH;
    apply();
  }, { passive: false });

  // Background drag pan (ignores draggable labels)
  let panning = false;
  let lastX = 0, lastY = 0;
  svg.addEventListener("mousedown", (e) => {
    if (e.target.classList && e.target.classList.contains("draggable-label")) return;
    panning = true;
    lastX = e.clientX;
    lastY = e.clientY;
    svg.style.cursor = "grabbing";
  });
  window.addEventListener("mousemove", (e) => {
    if (!panning) return;
    const rect = svg.getBoundingClientRect();
    vb.x -= ((e.clientX - lastX) / rect.width) * vb.w;
    vb.y -= ((e.clientY - lastY) / rect.height) * vb.h;
    lastX = e.clientX;
    lastY = e.clientY;
    apply();
  });
  window.addEventListener("mouseup", () => {
    if (panning) { panning = false; svg.style.cursor = "grab"; }
  });

  // Keyboard arrow-key pan (Shift for 25% fine step)
  window.addEventListener("keydown", (e) => {
    if (svg.offsetParent === null) return;
    if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key)) return;
    e.preventDefault();
    const frac = e.shiftKey ? 0.02 : 0.08;
    if (e.key === "ArrowRight") vb.x += vb.w * frac;
    else if (e.key === "ArrowLeft") vb.x -= vb.w * frac;
    else if (e.key === "ArrowDown") vb.y += vb.h * frac;
    else if (e.key === "ArrowUp") vb.y -= vb.h * frac;
    apply();
  });

  svg.style.cursor = "grab";
  const getLimits = () => {
    const t = svg._worldTransform;
    if (!t) return null;
    const xmin = (vb.x - t.ox) / t.scale;
    const xmax = (vb.x + vb.w - t.ox) / t.scale;
    const ymax = (t.oy - vb.y) / t.scale;
    const ymin = (t.oy - (vb.y + vb.h)) / t.scale;
    return [xmin, xmax, ymin, ymax];
  };
  return { reset, getLimits };
}
