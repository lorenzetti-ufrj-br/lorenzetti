const SVG_NS = "http://www.w3.org/2000/svg";

function svgEl(tag, attrs = {}, text = "") {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  if (text) el.textContent = text;
  return el;
}

function infernoHex(t) {
  const c = Math.max(0, Math.min(1, t));
  let r, g, b;
  if (c < 0.33) {
    const u = c / 0.33;
    r = 0.15 + 0.55 * u; g = 0.05 + 0.1 * u; b = 0.35 + 0.25 * u;
  } else if (c < 0.66) {
    const u = (c - 0.33) / 0.33;
    r = 0.7 + 0.28 * u; g = 0.15 + 0.45 * u; b = 0.6 - 0.5 * u;
  } else {
    const u = (c - 0.66) / 0.34;
    r = 0.98; g = 0.6 + 0.38 * u; b = 0.1 + 0.75 * u;
  }
  const h = (x) => Math.round(Math.max(0, Math.min(255, x * 255))).toString(16).padStart(2, "0");
  return `#${h(r)}${h(g)}${h(b)}`;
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

const LATEX_SYMBOLS = {
  "\\eta": "η", "\\phi": "φ", "\\theta": "θ", "\\Delta": "Δ", "\\delta": "δ",
  "\\pi": "π", "\\mu": "μ", "\\sigma": "σ", "\\alpha": "α", "\\beta": "β",
  "\\gamma": "γ", "\\lambda": "λ", "\\omega": "ω", "\\Omega": "Ω", "\\Sigma": "Σ",
  "\\pm": "±", "\\le": "≤", "\\leq": "≤", "\\ge": "≥", "\\geq": "≥",
  "\\times": "×", "\\cdot": "·", "\\approx": "≈", "\\neq": "≠", "\\infty": "∞",
  "\\to": "→", "\\rightarrow": "→", "\\max": "max", "\\min": "min",
};

const MATHCAL_MAP = {
  A: "𝒜", B: "ℬ", C: "𝒞", D: "𝒟", E: "ℰ", F: "ℱ", G: "𝒢", H: "ℋ", I: "ℐ",
  J: "𝒥", K: "𝒦", L: "ℒ", M: "ℳ", N: "𝒩", O: "𝒪", P: "𝒫", Q: "𝒬", R: "ℛ",
  S: "𝒮", T: "𝒯", U: "𝒰", V: "𝒱", W: "𝒲", X: "𝒳", Y: "𝒴", Z: "𝒵",
};

const MATHBB_MAP = {
  A: "𝔸", B: "𝔹", C: "ℂ", D: "𝔻", E: "𝔼", F: "𝔽", G: "𝔾", H: "ℍ", I: "𝕀",
  J: "𝕁", K: "𝕂", L: "𝕃", M: "𝕄", N: "ℕ", O: "𝕆", P: "ℙ", Q: "ℚ", R: "ℝ",
  S: "𝕊", T: "𝕋", U: "𝕌", V: "𝕍", W: "𝕎", X: "𝕏", Y: "𝕐", Z: "ℤ",
};

function populateSvgLatexText(textEl, raw, fontSize) {
  textEl.textContent = "";
  const rawStr = String(raw || "");
  if (rawStr.includes("$") || rawStr.includes("\\mathcal") || rawStr.includes("\\mathbb")) {
    textEl.setAttribute("font-family", '"KaTeX_Main", "Times New Roman", Georgia, serif');
  }
  let s = rawStr.replace(/\$/g, "");
  s = s.replace(/\\mathbb\{([^}]*)\}/g, (_, inner) =>
    [...inner].map((ch) => MATHBB_MAP[ch] || ch).join("")
  );
  s = s.replace(/\\(?:mathrm|text|mathbf|mathit|operatorname)\{([^}]*)\}/g, "$1");
  for (const [cmd, sym] of Object.entries(LATEX_SYMBOLS)) {
    s = s.split(cmd).join(sym);
  }
  // Tokenize \mathcal{...}, subscripts _{...}/_x, and superscripts ^{...}/^x
  const re = /(\\mathcal\{[^}]+\}|_\{[^}]+\}|_[A-Za-z0-9]|\^\{[^}]+\}|\^[A-Za-z0-9])/g;
  let lastIdx = 0;
  let m;
  while ((m = re.exec(s)) !== null) {
    if (m.index > lastIdx) {
      textEl.appendChild(svgEl("tspan", {}, s.slice(lastIdx, m.index)));
    }
    const tok = m[0];
    if (tok.startsWith("\\mathcal{")) {
      const inner = tok.slice(9, -1);
      textEl.appendChild(svgEl("tspan", { "font-family": '"KaTeX_Caligraphic", serif' }, inner));
    } else {
      const isSub = tok.startsWith("_");
      const inner = tok.startsWith("_{") || tok.startsWith("^{") ? tok.slice(2, -1) : tok.slice(1);
      textEl.appendChild(svgEl("tspan", {
        "font-size": Math.max(7, Math.round(fontSize * 0.72)),
        dy: isSub ? fontSize * 0.25 : -fontSize * 0.35,
      }, inner));
      textEl.appendChild(svgEl("tspan", { dy: isSub ? -fontSize * 0.25 : fontSize * 0.35 }, "\u200B"));
    }
    lastIdx = re.lastIndex;
  }
  if (lastIdx < s.length) {
    textEl.appendChild(svgEl("tspan", {}, s.slice(lastIdx)));
  }
}

function attachLabelsToWorld(svg, worldG, W, ox, oy, scale, labels, onRerender) {
  const tx = (x) => ox + x * scale;
  const ty = (y) => oy - y * scale;

  const toWorldCoords = (clientX, clientY) => {
    const wg = svg.querySelector("g.pz-world") || svg;
    const ctm = wg.getScreenCTM();
    if (ctm) {
      const pt = svg.createSVGPoint();
      pt.x = clientX;
      pt.y = clientY;
      return pt.matrixTransform(ctm.inverse());
    }
    return { x: 0, y: 0 };
  };

  const prevSelectedId = svg._rzState ? svg._rzState.selectedId : null;
  const selRect = svgEl("rect", { class: "label-sel-box", rx: 3, ry: 3, visibility: "hidden" });
  worldG.appendChild(selRect);

  svg._rzState = {
    labels,
    ox,
    oy,
    scale,
    selectedId: labels.some((l) => l.id === prevSelectedId) ? prevSelectedId : null,
    dragging: null,
    nodes: new Map(),
    selRect,
  };

  const updateSelectionHighlight = () => {
    const st = svg._rzState;
    if (!st || !st.selRect) return;
    const info = st.selectedId ? st.nodes.get(st.selectedId) : null;
    if (!info) {
      st.selRect.setAttribute("visibility", "hidden");
      return;
    }
    try {
      const bb = info.node.getBBox();
      const padBox = 4;
      st.selRect.setAttribute("x", bb.x - padBox);
      st.selRect.setAttribute("y", bb.y - padBox);
      st.selRect.setAttribute("width", bb.width + padBox * 2);
      st.selRect.setAttribute("height", bb.height + padBox * 2);
      st.selRect.setAttribute("visibility", "visible");
    } catch {
      st.selRect.setAttribute("visibility", "hidden");
    }
  };

  if (!svg._rzListenersBound) {
    svg._rzListenersBound = true;
    window.addEventListener("mousemove", (e) => {
      const st = svg._rzState;
      if (!st || !st.dragging) return;
      const p = toWorldCoords(e.clientX, e.clientY);
      const { lbl, node, offsetX, offsetY } = st.dragging;
      const sx = p.x - offsetX;
      const sy = p.y - offsetY;
      lbl.x = (sx - st.ox) / st.scale;
      lbl.y = (st.oy - sy) / st.scale;
      node.setAttribute("x", sx);
      node.setAttribute("y", sy);
      updateSelectionHighlight();
    });
    window.addEventListener("mouseup", () => {
      if (svg._rzState) svg._rzState.dragging = null;
    });
    window.addEventListener("keydown", (e) => {
      if (svg.offsetParent === null) return;
      const tag = document.activeElement?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      const st = svg._rzState;
      if (!st || !st.selectedId) return;

      if (e.key === "Escape") {
        st.selectedId = null;
        if (st.selRect) st.selRect.setAttribute("visibility", "hidden");
        return;
      }
      if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key)) return;

      const info = st.nodes.get(st.selectedId);
      if (!info) return;
      e.preventDefault();
      e.stopImmediatePropagation();

      const k = svg._pz?.k || 1;
      const stepWorld = (W / (st.scale * k)) * (e.shiftKey ? 0.004 : 0.02);
      if (e.key === "ArrowRight") info.lbl.x += stepWorld;
      else if (e.key === "ArrowLeft") info.lbl.x -= stepWorld;
      else if (e.key === "ArrowUp") info.lbl.y += stepWorld;
      else if (e.key === "ArrowDown") info.lbl.y -= stepWorld;

      const sx = st.ox + info.lbl.x * st.scale;
      const sy = st.oy - info.lbl.y * st.scale;
      info.node.setAttribute("x", sx);
      info.node.setAttribute("y", sy);
      updateSelectionHighlight();
    }, true);
  }

  for (const lbl of labels) {
    const color = lbl.color || "#0E2942";
    const fontSize = Number(lbl.font_size || 13);
    const bold = lbl.bold !== false;
    const italic = !!lbl.italic;

    const node = svgEl("text", {
      x: tx(lbl.x),
      y: ty(lbl.y),
      fill: color,
      "font-size": fontSize,
      "font-weight": bold ? "700" : "400",
      "font-style": italic ? "italic" : "normal",
      class: "draggable-label",
    });
    populateSvgLatexText(node, lbl.text, fontSize);

    svg._rzState.nodes.set(lbl.id, { lbl, node, fontSize });

    node.addEventListener("mousedown", (e) => {
      e.stopPropagation();
      e.preventDefault();
      const p = toWorldCoords(e.clientX, e.clientY);
      const curSx = tx(lbl.x);
      const curSy = ty(lbl.y);
      svg._rzState.selectedId = lbl.id;
      svg._rzState.dragging = {
        lbl,
        node,
        offsetX: p.x - curSx,
        offsetY: p.y - curSy,
      };
      updateSelectionHighlight();
    });
    node.addEventListener("dblclick", (e) => {
      e.stopPropagation();
      const next = prompt("Edit label (supports LaTeX with $...$):", lbl.text);
      if (next !== null) {
        lbl.text = next;
        onRerender();
      }
    });
    worldG.appendChild(node);
  }
  updateSelectionHighlight();
}

/**
 * Interactive 2D R-Z Longitudinal SVG Renderer with draggable/editable labels.
 */
export function renderRZ(svg, geometry, theme, opts, labels, resolveColor, resolveOpacity = null, eventData = null) {
  svg.innerHTML = "";
  const defs = svgEl("defs");
  svg.appendChild(defs);
  const worldG = svgEl("g", { class: "pz-world" });
  if (svg._pz) {
    worldG.setAttribute("transform", `translate(${svg._pz.tx}, ${svg._pz.ty}) scale(${svg._pz.k})`);
  }
  svg.appendChild(worldG);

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
  worldG.appendChild(svgEl("line", { x1: pad, y1: ty(0), x2: W - pad, y2: ty(0), stroke: "#94a3b8", "stroke-dasharray": "4,4" }));
  worldG.appendChild(svgEl("line", { x1: tx(0), y1: pad, x2: tx(0), y2: H - pad, stroke: "#94a3b8", "stroke-dasharray": "4,4" }));

  // Volumes
  for (const v of vols) {
    if (v.is_solenoid && !opts.showSolenoid) continue;
    const color = resolveColor(v, theme);
    if (!color || v.rmax <= v.rmin || v.zmax <= v.zmin) continue;
    const z0 = opts.symmetry === "quadrant" ? Math.max(0, v.zmin) : v.zmin;
    if (v.zmax <= z0) continue;

    const signs = opts.symmetry === "full" ? [1, -1] : [1];
    const wRect = (v.zmax - z0) * scale;
    const hRect = (v.rmax - v.rmin) * scale;
    const strokeW = Math.max(0.15, Math.min(0.8, Math.min(wRect, hRect) * 0.25));
    const volOp = resolveOpacity ? resolveOpacity(v, theme, opts.opacity ?? 1.0) : (opts.opacity ?? 1.0);
    for (const s of signs) {
      const yTop = s > 0 ? ty(v.rmax) : ty(-v.rmin);
      const fill = resolveSvgFill(defs, v.name, color, theme);
      const rect = svgEl("rect", {
        x: tx(z0),
        y: yTop,
        width: wRect,
        height: hRect,
        fill,
        "fill-opacity": volOp.toFixed(3),
        stroke: "#0E2942",
        "stroke-opacity": Math.max(0.15, volOp).toFixed(3),
        "stroke-width": strokeW.toFixed(2),
      });
      rect.appendChild(svgEl("title", {}, `${v.name} (${v.group}) | R: ${v.rmin}–${v.rmax} mm | Z: ${v.zmin}–${v.zmax} mm`));
      worldG.appendChild(rect);
    }

    // Per-layer Cell Grid (exact projective Δη segmentation clipped to volume & segment |η| bounds)
    if (opts.showCellGrid) {
      const segs = (v.segments && v.segments.length > 0)
        ? v.segments
        : (v.deta && v.deta > 0 ? [{ eta_min: null, eta_max: null, deta: v.deta, dphi: v.dphi || 0.1 }] : []);
      if (segs.length > 0) {
        const etaCorners = [
          Math.asinh(z0 / Math.max(1, v.rmin)),
          Math.asinh(z0 / Math.max(1, v.rmax)),
          Math.asinh(v.zmax / Math.max(1, v.rmin)),
          Math.asinh(v.zmax / Math.max(1, v.rmax)),
        ];
        const volEtaLo = Math.max(-5.0, Math.min(...etaCorners));
        const volEtaHi = Math.min(5.0, Math.max(...etaCorners));
        const parts = [];

        const drawBand = (lo, hi, deta) => {
          if (hi <= lo || !deta || deta <= 0) return;
          const mult = deta < 0.025 ? Math.max(1, Math.round(0.025 / deta)) : 1;
          const step = deta * mult;
          const k0 = Math.ceil(lo / step);
          const k1 = Math.floor(hi / step);
          for (let k = k0; k <= k1; k++) {
            const sh = Math.sinh(k * step);
            let rA = v.rmin;
            let rB = v.rmax;
            if (Math.abs(sh) < 1e-6) {
              if (0 < z0 || 0 > v.zmax) continue;
            } else {
              const rz0 = z0 / sh;
              const rz1 = v.zmax / sh;
              rA = Math.max(v.rmin, Math.min(rz0, rz1));
              rB = Math.min(v.rmax, Math.max(rz0, rz1));
              if (rB <= rA + 1e-3) continue;
            }
            const zA = rA * sh;
            const zB = rB * sh;
            for (const s of signs) {
              parts.push(`M ${tx(zA).toFixed(1)} ${ty(s * rA).toFixed(1)} L ${tx(zB).toFixed(1)} ${ty(s * rB).toFixed(1)}`);
            }
          }
        };

        for (const seg of segs) {
          const sMin = seg.eta_min != null ? seg.eta_min : 0.0;
          const sMax = seg.eta_max != null ? seg.eta_max : 5.0;
          // Positive eta side
          if (volEtaHi > 0) drawBand(Math.max(volEtaLo, sMin), Math.min(volEtaHi, sMax), seg.deta);
          // Negative eta side
          if (volEtaLo < 0) drawBand(Math.max(volEtaLo, -sMax), Math.min(volEtaHi, -sMin), seg.deta);
        }

        if (parts.length > 0) {
          worldG.appendChild(svgEl("path", {
            d: parts.join(" "),
            stroke: "#0E2942",
            "stroke-width": 0.45,
            opacity: 0.45,
            fill: "none",
            "pointer-events": "none",
          }));
        }
      }
    }
  }

  // HIT / ESD energized cells in 2D R-Z (Inferno colormap, log10(E))
  if (eventData && eventData.cells && eventData.cells.length > 0) {
    const cells = [...eventData.cells].sort((a, b) => a.energy - b.energy);
    const maxLog = Math.max(1, ...cells.map((c) => Math.log10(Math.max(10, c.energy))));
    for (const c of cells) {
      if (!c.rmax || c.rmax <= c.rmin) continue;
      const dEta = Math.max(0.015, c.deta || 0.025);
      const eta0 = c.eta - 0.5 * dEta;
      const eta1 = c.eta + 0.5 * dEta;
      const sh0 = Math.sinh(eta0);
      const sh1 = Math.sinh(eta1);
      const clampZ = (z) => (c.zmax > c.zmin ? Math.max(c.zmin, Math.min(c.zmax, z)) : z);
      const z00 = clampZ(c.rmin * sh0), z01 = clampZ(c.rmin * sh1);
      const z11 = clampZ(c.rmax * sh1), z10 = clampZ(c.rmax * sh0);
      if (opts.symmetry === "quadrant" && Math.max(z00, z01, z11, z10) <= 0) continue;
      const s = (opts.symmetry === "full" && Math.sin(c.phi) < 0) ? -1 : 1;
      const pts = [
        `${tx(z00).toFixed(1)},${ty(s * c.rmin).toFixed(1)}`,
        `${tx(z01).toFixed(1)},${ty(s * c.rmin).toFixed(1)}`,
        `${tx(z11).toFixed(1)},${ty(s * c.rmax).toFixed(1)}`,
        `${tx(z10).toFixed(1)},${ty(s * c.rmax).toFixed(1)}`,
      ].join(" ");
      const t = Math.min(1, Math.log10(Math.max(10, c.energy)) / maxLog);
      const poly = svgEl("polygon", {
        points: pts,
        fill: infernoHex(t),
        "fill-opacity": 0.92,
        stroke: "#ffffff",
        "stroke-width": 0.25,
      });
      poly.appendChild(svgEl("title", {}, `${c.layer} | η=${c.eta.toFixed(3)}, φ=${c.phi.toFixed(3)} | E=${c.energy.toFixed(1)} MeV`));
      worldG.appendChild(poly);
    }
  }

  // Eta rays with tip labels
  if (opts.showEta) {
    for (const eta of [0.5, 1.0, 1.5, 2.0, 2.5, 3.2]) {
      const theta = 2 * Math.atan(Math.exp(-eta));
      const rEnd = Math.min(rmaxAll * 1.05, zmaxAll * Math.tan(theta));
      const zEnd = rEnd / Math.tan(theta);
      for (const sz of opts.symmetry === "quadrant" ? [1] : [1, -1]) {
        const x2 = tx(sz * zEnd);
        const y2 = ty(rEnd);
        worldG.appendChild(svgEl("line", {
          x1: tx(0), y1: ty(0), x2, y2,
          stroke: "#64748b", "stroke-width": 0.8, "stroke-dasharray": "3,3", opacity: 0.55,
        }));
        const lblText = `η=${sz > 0 ? "" : "-"}${eta.toFixed(1)}`;
        worldG.appendChild(svgEl("text", {
          x: x2 + (sz > 0 ? 4 : -4),
          y: y2 - 3,
          fill: "#475569",
          "font-size": 10,
          "font-weight": "600",
          "text-anchor": sz > 0 ? "start" : "end",
          "pointer-events": "none",
        }, lblText));
      }
    }
  }

  // Dimensions
  if (opts.showDims) {
    worldG.appendChild(svgEl("text", { x: tx(zmaxAll * 1.02), y: ty(rmaxAll * 0.5), fill: "currentColor", "font-size": 12 }, `R_max = ${rmaxAll.toFixed(0)} mm`));
    worldG.appendChild(svgEl("text", { x: tx(opts.symmetry === "quadrant" ? zmaxAll * 0.5 : 0), y: ty(rmaxAll * 1.06), fill: "currentColor", "font-size": 12, "text-anchor": "middle" }, `L_Z = ${(2 * zmaxAll).toFixed(0)} mm`));
  }

  attachLabelsToWorld(svg, worldG, W, ox, oy, scale, labels, () =>
    renderRZ(svg, geometry, theme, opts, labels, resolveColor, resolveOpacity, eventData)
  );
}

/**
 * Interactive 2D X-Y Transverse SVG Renderer at longitudinal slice Z with draggable/editable labels.
 */
export function renderXY(svg, geometry, theme, opts, labels, resolveColor, resolveOpacity = null, eventData = null) {
  svg.innerHTML = "";
  const defs = svgEl("defs");
  svg.appendChild(defs);
  const worldG = svgEl("g", { class: "pz-world" });
  if (svg._pz) {
    worldG.setAttribute("transform", `translate(${svg._pz.tx}, ${svg._pz.ty}) scale(${svg._pz.k})`);
  }
  svg.appendChild(worldG);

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
    const volOp = resolveOpacity ? resolveOpacity(v, theme, opts.opacity ?? 1.0) : (opts.opacity ?? 1.0);
    const path = svgEl("path", {
      d,
      fill,
      "fill-rule": "evenodd",
      "fill-opacity": volOp.toFixed(3),
      stroke: "#0E2942",
      "stroke-opacity": Math.max(0.15, volOp).toFixed(3),
      "stroke-width": 0.8,
    });
    path.appendChild(svgEl("title", {}, `${v.name} (${v.group}) | R: ${v.rmin}–${v.rmax} mm`));
    worldG.appendChild(path);

    // Per-layer Cell Grid (Δφ segmentation per readout |η| segment at zSlice)
    if (opts.showCellGrid) {
      const segs = (v.segments && v.segments.length > 0)
        ? v.segments
        : (v.dphi && v.dphi > 0 ? [{ eta_min: null, eta_max: null, deta: v.deta || 0.1, dphi: v.dphi }] : []);
      const absZ = Math.abs(opts.zSlice);
      const parts = [];
      for (const seg of segs) {
        if (!seg.dphi || seg.dphi <= 0) continue;
        let rLo = v.rmin;
        let rHi = v.rmax;
        if (absZ > 1e-3) {
          if (seg.eta_max != null && seg.eta_max > 0) rLo = Math.max(rLo, absZ / Math.sinh(seg.eta_max));
          if (seg.eta_min != null && seg.eta_min > 0) rHi = Math.min(rHi, absZ / Math.sinh(seg.eta_min));
        }
        if (rHi <= rLo + 1e-2) continue;
        const nPhi = Math.max(4, Math.min(256, Math.round((2 * Math.PI) / seg.dphi)));
        const rInPx = rLo * scale;
        const rOutPx = rHi * scale;
        for (let k = 0; k < nPhi; k++) {
          const a = (2 * Math.PI * k) / nPhi;
          const c = Math.cos(a), s = Math.sin(a);
          parts.push(`M ${(cx + rInPx * c).toFixed(1)} ${(cy - rInPx * s).toFixed(1)} L ${(cx + rOutPx * c).toFixed(1)} ${(cy - rOutPx * s).toFixed(1)}`);
        }
      }
      if (parts.length > 0) {
        worldG.appendChild(svgEl("path", {
          d: parts.join(" "),
          stroke: "#0E2942",
          "stroke-width": 0.45,
          opacity: 0.45,
          fill: "none",
          "pointer-events": "none",
        }));
      }
    }
  }

  // HIT / ESD energized cells in 2D X-Y (annular sectors at zSlice, Inferno colormap)
  if (eventData && eventData.cells && eventData.cells.length > 0) {
    const cells = eventData.cells
      .filter((c) => c.rmax > c.rmin && (c.zmax <= c.zmin || (c.zmin <= opts.zSlice && opts.zSlice <= c.zmax)))
      .sort((a, b) => a.energy - b.energy);
    const maxLog = Math.max(1, ...cells.map((c) => Math.log10(Math.max(10, c.energy))));
    for (const c of cells) {
      const dPhi = Math.max(0.02, c.dphi || 0.05);
      const a0 = c.phi - 0.5 * dPhi;
      const a1 = c.phi + 0.5 * dPhi;
      const rIn = c.rmin * scale;
      const rOut = c.rmax * scale;
      const x0o = cx + rOut * Math.cos(a0), y0o = cy - rOut * Math.sin(a0);
      const x1o = cx + rOut * Math.cos(a1), y1o = cy - rOut * Math.sin(a1);
      const x1i = cx + rIn * Math.cos(a1), y1i = cy - rIn * Math.sin(a1);
      const x0i = cx + rIn * Math.cos(a0), y0i = cy - rIn * Math.sin(a0);
      const d = `M ${x0o.toFixed(1)} ${y0o.toFixed(1)} A ${rOut.toFixed(1)} ${rOut.toFixed(1)} 0 0 0 ${x1o.toFixed(1)} ${y1o.toFixed(1)} L ${x1i.toFixed(1)} ${y1i.toFixed(1)} A ${rIn.toFixed(1)} ${rIn.toFixed(1)} 0 0 1 ${x0i.toFixed(1)} ${y0i.toFixed(1)} Z`;
      const t = Math.min(1, Math.log10(Math.max(10, c.energy)) / maxLog);
      const sec = svgEl("path", {
        d,
        fill: infernoHex(t),
        "fill-opacity": 0.92,
        stroke: "#ffffff",
        "stroke-width": 0.25,
      });
      sec.appendChild(svgEl("title", {}, `${c.layer} | η=${c.eta.toFixed(3)}, φ=${c.phi.toFixed(3)} | E=${c.energy.toFixed(1)} MeV`));
      worldG.appendChild(sec);
    }
  }

  if (opts.showPhi) {
    for (let k = 0; k < 16; k++) {
      const a = (2 * Math.PI * k) / 16;
      worldG.appendChild(svgEl("line", {
        x1: cx, y1: cy,
        x2: cx + rmaxAll * 1.04 * scale * Math.cos(a),
        y2: cy - rmaxAll * 1.04 * scale * Math.sin(a),
        stroke: "#64748b", "stroke-width": 0.7, "stroke-dasharray": "3,3", opacity: 0.4,
      }));
    }
  }
  attachLabelsToWorld(svg, worldG, W, cx, cy, scale, labels || [], () =>
    renderXY(svg, geometry, theme, opts, labels, resolveColor, resolveOpacity, eventData)
  );
  return vols;
}

/**
 * Attaches mouse-wheel zoom (cursor-centered), background drag pan,
 * and keyboard arrow-key pan (Shift for fine step) using a unified <g class="pz-world"> transform
 * so detector geometry and LaTeX <foreignObject> labels always pan and scale together.
 */
export function attachSvgPanZoom(svg, baseW, baseH) {
  const pz = { tx: 0, ty: 0, k: 1 };
  svg._pz = pz;
  svg.setAttribute("viewBox", `0 0 ${baseW} ${baseH}`);

  const apply = () => {
    const wg = svg.querySelector("g.pz-world");
    if (wg) wg.setAttribute("transform", `translate(${pz.tx}, ${pz.ty}) scale(${pz.k})`);
  };
  const reset = () => {
    pz.tx = 0; pz.ty = 0; pz.k = 1;
    apply();
  };
  const zoomBy = (factor) => {
    const cx = baseW / 2;
    const cy = baseH / 2;
    const nextK = Math.max(0.25, Math.min(12, pz.k * factor));
    const ratio = nextK / pz.k;
    pz.tx = cx - (cx - pz.tx) * ratio;
    pz.ty = cy - (cy - pz.ty) * ratio;
    pz.k = nextK;
    apply();
  };

  const clientToSvg = (cx, cy) => {
    const ctm = svg.getScreenCTM();
    if (ctm) {
      const pt = svg.createSVGPoint();
      pt.x = cx;
      pt.y = cy;
      return pt.matrixTransform(ctm.inverse());
    }
    const rect = svg.getBoundingClientRect();
    return {
      x: ((cx - rect.left) / rect.width) * baseW,
      y: ((cy - rect.top) / rect.height) * baseH,
    };
  };

  // Mouse-wheel zoom centered on cursor
  svg.addEventListener("wheel", (e) => {
    e.preventDefault();
    const p = clientToSvg(e.clientX, e.clientY);
    const factor = e.deltaY > 0 ? 1 / 1.12 : 1.12;
    const nextK = Math.max(0.25, Math.min(12, pz.k * factor));
    const ratio = nextK / pz.k;
    pz.tx = p.x - (p.x - pz.tx) * ratio;
    pz.ty = p.y - (p.y - pz.ty) * ratio;
    pz.k = nextK;
    apply();
  }, { passive: false });

  // Background drag pan (ignores draggable labels and deselects active label)
  let panning = false;
  let lastSvg = { x: 0, y: 0 };
  svg.addEventListener("mousedown", (e) => {
    if (e.target.closest && e.target.closest(".draggable-label")) return;
    if (svg._rzState && svg._rzState.selectedId) {
      svg._rzState.selectedId = null;
      if (svg._rzState.selRect) svg._rzState.selRect.setAttribute("visibility", "hidden");
    }
    panning = true;
    lastSvg = clientToSvg(e.clientX, e.clientY);
    svg.style.cursor = "grabbing";
  });
  window.addEventListener("mousemove", (e) => {
    if (!panning) return;
    const cur = clientToSvg(e.clientX, e.clientY);
    pz.tx += cur.x - lastSvg.x;
    pz.ty += cur.y - lastSvg.y;
    lastSvg = cur;
    apply();
  });
  window.addEventListener("mouseup", () => {
    if (panning) { panning = false; svg.style.cursor = "grab"; }
  });

  // Keyboard arrow-key pan (Shift for 25% fine step; skipped when a label is selected or typing in an input)
  window.addEventListener("keydown", (e) => {
    if (svg.offsetParent === null) return;
    const tag = document.activeElement?.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    if (svg._rzState && svg._rzState.selectedId) return;
    if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key)) return;
    e.preventDefault();
    const frac = e.shiftKey ? 0.02 : 0.08;
    if (e.key === "ArrowRight") pz.tx -= baseW * frac;
    else if (e.key === "ArrowLeft") pz.tx += baseW * frac;
    else if (e.key === "ArrowDown") pz.ty -= baseH * frac;
    else if (e.key === "ArrowUp") pz.ty += baseH * frac;
    apply();
  });

  svg.style.cursor = "grab";
  const getLimits = () => {
    const t = svg._worldTransform;
    if (!t) return null;
    const x0 = (0 - pz.tx) / pz.k;
    const x1 = (baseW - pz.tx) / pz.k;
    const y0 = (0 - pz.ty) / pz.k;
    const y1 = (baseH - pz.ty) / pz.k;
    return [
      (x0 - t.ox) / t.scale,
      (x1 - t.ox) / t.scale,
      (t.oy - y1) / t.scale,
      (t.oy - y0) / t.scale,
    ];
  };
  const getLimitsForScreenRect = (screenRect) => {
    const t = svg._worldTransform;
    const wg = svg.querySelector("g.pz-world") || svg;
    const ctm = wg.getScreenCTM();
    if (!t || !ctm) return getLimits();
    const inv = ctm.inverse();
    const toWorld = (cx, cy) => {
      const pt = svg.createSVGPoint();
      pt.x = cx;
      pt.y = cy;
      return pt.matrixTransform(inv);
    };
    const p0 = toWorld(screenRect.left, screenRect.top);
    const p1 = toWorld(screenRect.right, screenRect.bottom);
    return [
      (p0.x - t.ox) / t.scale,
      (p1.x - t.ox) / t.scale,
      (t.oy - p1.y) / t.scale,
      (t.oy - p0.y) / t.scale,
    ];
  };
  return { reset, zoomBy, getLimits, getLimitsForScreenRect };
}
