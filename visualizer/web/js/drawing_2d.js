/**
 * drawing_2d.js - Interactive SVG 2D Technical Drawing Editor (R-Z and X-Y)
 * with drag-and-drop labels & dimensions, leader lines, inline editing, and arrow-key pan/nudge.
 */
class Drawing2DEditor {
  constructor(svgId, colorManager, onChange) {
    this.svg = document.getElementById(svgId);
    this.colorManager = colorManager;
    this.onChange = onChange || (() => {});
    this.geometryData = null;
    this.config = null;
    this.eventData = null;
    this.selectedId = null;
    this.dragTarget = null;
    this.panState = null;
    this.viewBox = { x: -7500, y: -6000, w: 15000, h: 12000 };

    this._bindEvents();
  }

  setData(geometryData, drawingConfig) {
    this.geometryData = geometryData;
    this.config = drawingConfig;
    this._resetViewBox();
    this.render();
  }

  _resetViewBox() {
    if (!this.config) return;
    if (this.config.view === "xy") {
      this.viewBox = { x: -6200, y: -6200, w: 12400, h: 12400 };
    } else {
      this.viewBox = { x: -8000, y: -6200, w: 16000, h: 8200 };
    }
  }

  _svgPoint(evt) {
    const pt = this.svg.createSVGPoint();
    pt.x = evt.clientX;
    pt.y = evt.clientY;
    const ctm = this.svg.getScreenCTM().inverse();
    const res = pt.matrixTransform(ctm);
    return { x: res.x, y: -res.y }; // Invert Y so +R / +Y points up
  }

  _bindEvents() {
    this.svg.addEventListener("wheel", (e) => {
      e.preventDefault();
      const factor = e.deltaY > 0 ? 1.1 : 0.9;
      const cx = this.viewBox.x + this.viewBox.w / 2;
      const cy = this.viewBox.y + this.viewBox.h / 2;
      this.viewBox.w *= factor;
      this.viewBox.h *= factor;
      this.viewBox.x = cx - this.viewBox.w / 2;
      this.viewBox.y = cy - this.viewBox.h / 2;
      this._applyViewBox();
    });

    this.svg.addEventListener("mousedown", (e) => {
      const target = e.target.closest("[data-drag-id]");
      if (target) {
        this.selectedId = target.dataset.dragId;
        this.dragTarget = { kind: target.dataset.dragKind, id: this.selectedId };
        this.render();
        return;
      }
      this.selectedId = null;
      this.panState = { x: e.clientX, y: e.clientY, vx: this.viewBox.x, vy: this.viewBox.y };
    });

    window.addEventListener("mousemove", (e) => {
      if (this.dragTarget && this.config) {
        const p = this._svgPoint(e);
        if (this.dragTarget.kind === "label") {
          const item = this.config.labels.find((l) => l.id === this.dragTarget.id);
          if (item) {
            item.x = Math.round(p.x);
            item.y = Math.round(p.y);
            this.render();
          }
        } else if (this.dragTarget.kind === "dim") {
          const item = this.config.dimensions.find((d) => d.id === this.dragTarget.id);
          if (item) {
            item.text_x = Math.round(p.x);
            item.text_y = Math.round(p.y);
            this.render();
          }
        }
        return;
      }
      if (this.panState) {
        const rect = this.svg.getBoundingClientRect();
        const dx = ((e.clientX - this.panState.x) / rect.width) * this.viewBox.w;
        const dy = ((e.clientY - this.panState.y) / rect.height) * this.viewBox.h;
        this.viewBox.x = this.panState.vx - dx;
        this.viewBox.y = this.panState.vy - dy;
        this._applyViewBox();
      }
    });

    window.addEventListener("mouseup", () => {
      if (this.dragTarget) {
        this.dragTarget = null;
        this.onChange();
      }
      this.panState = null;
    });

    this.svg.addEventListener("dblclick", (e) => {
      const target = e.target.closest("[data-drag-kind='label']");
      if (!target || !this.config) return;
      const item = this.config.labels.find((l) => l.id === target.dataset.dragId);
      if (item && this.onEditLabel) {
        this.onEditLabel(item, e.clientX, e.clientY);
      }
    });
  }

  panOrNudge(dx, dy) {
    if (this.selectedId && this.config) {
      const step = 60;
      const lbl = this.config.labels.find((l) => l.id === this.selectedId);
      if (lbl) {
        lbl.x += dx * step;
        lbl.y += dy * step;
        this.render();
        return;
      }
    }
    this.viewBox.x += dx * this.viewBox.w * 0.06;
    this.viewBox.y -= dy * this.viewBox.h * 0.06;
    this._applyViewBox();
  }

  deleteSelected() {
    if (!this.selectedId || !this.config) return;
    this.config.labels = this.config.labels.filter((l) => l.id !== this.selectedId);
    this.config.dimensions = this.config.dimensions.filter((d) => d.id !== this.selectedId);
    this.selectedId = null;
    this.render();
    this.onChange();
  }

  _applyViewBox() {
    this.svg.setAttribute("viewBox", `${this.viewBox.x} ${this.viewBox.y} ${this.viewBox.w} ${this.viewBox.h}`);
  }

  _el(tag, attrs = {}) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
    return el;
  }

  setEventData(eventData) {
    this.eventData = eventData;
    this.render();
  }

  _thermalColor(norm) {
    const t = Math.max(0, Math.min(1, norm));
    const r = Math.round(255 * Math.min(1, t * 1.8));
    const g = Math.round(255 * Math.max(0, Math.min(1, (t - 0.35) * 1.6)));
    const b = Math.round(255 * Math.max(0, (0.5 - t) * 1.2));
    return `rgb(${r},${g},${b})`;
  }

  render() {
    if (!this.geometryData || !this.config) return;
    this.svg.innerHTML = "";
    this._applyViewBox();

    const g = this._el("g");
    const isXY = this.config.view === "xy";

    for (const vol of this.geometryData.volumes) {
      if (!this.colorManager.isVisible(vol.name)) continue;
      const b = vol.bounds;
      const color = this.colorManager.getColor(vol.name, vol.group);

      if (isXY) {
        if (this.config.z_slice_mm < b.zmin || this.config.z_slice_mm > b.zmax) continue;
        const rMid = 0.5 * (b.rmin + b.rmax);
        const sw = Math.max(10, b.rmax - b.rmin);
        g.appendChild(
          this._el("circle", {
            cx: 0,
            cy: 0,
            r: rMid,
            fill: "none",
            stroke: color,
            "stroke-width": sw,
            "stroke-opacity": 0.85,
          })
        );
        if (this.config.show_cells && vol.readout && vol.readout.delta_phi > 0) {
          const nPhi = Math.min(128, Math.max(8, Math.round((2 * Math.PI) / vol.readout.delta_phi)));
          for (let k = 0; k < nPhi; k++) {
            const a = (k * 2 * Math.PI) / nPhi;
            g.appendChild(
              this._el("line", {
                x1: b.rmin * Math.cos(a),
                y1: -b.rmin * Math.sin(a),
                x2: b.rmax * Math.cos(a),
                y2: -b.rmax * Math.sin(a),
                stroke: "#111827",
                "stroke-width": 8,
                "stroke-opacity": 0.35,
              })
            );
          }
        }
      } else {
        const signs = this.config.symmetry === "full" ? [1, -1] : [1];
        for (const sgn of signs) {
          const yTop = sgn > 0 ? -b.rmax : b.rmin;
          g.appendChild(
            this._el("rect", {
              x: b.zmin,
              y: yTop,
              width: b.zmax - b.zmin,
              height: b.rmax - b.rmin,
              fill: color,
              "fill-opacity": 0.85,
              stroke: "#1f2937",
              "stroke-width": 14,
            })
          );
          if (this.config.show_cells && vol.readout && vol.readout.delta_eta > 0 && b.rmin > 0) {
            const isVert = vol.plates === "Vertical";
            if (isVert) {
              const absZ0 = Math.abs(b.zmin);
              const absZ1 = Math.abs(b.zmax);
              const zMid = 0.5 * (absZ0 + absZ1);
              const etaLo = Math.asinh(zMid / b.rmax);
              const etaHi = Math.asinh(zMid / b.rmin);
              const step = Math.max(vol.readout.delta_eta, (etaHi - etaLo) / 14);
              for (let eta = Math.ceil(etaLo / step) * step; eta <= etaHi; eta += step) {
                const r0 = Math.min(b.rmax, Math.max(b.rmin, absZ0 / Math.sinh(eta)));
                const r1 = Math.min(b.rmax, Math.max(b.rmin, absZ1 / Math.sinh(eta)));
                g.appendChild(
                  this._el("line", {
                    x1: b.zmin,
                    y1: -sgn * r0,
                    x2: b.zmax,
                    y2: -sgn * r1,
                    stroke: "#111827",
                    "stroke-width": 10,
                    "stroke-opacity": 0.4,
                  })
                );
              }
            } else {
              const etaMin = Math.asinh(b.zmin / b.rmin);
              const etaMax = Math.asinh(b.zmax / b.rmin);
              const step = Math.max(vol.readout.delta_eta, (etaMax - etaMin) / 60);
              for (let eta = Math.ceil(etaMin / step) * step; eta <= etaMax; eta += step) {
                const za = b.rmin * Math.sinh(eta);
                const zb = b.rmax * Math.sinh(eta);
                if (za >= b.zmin && za <= b.zmax && zb >= b.zmin && zb <= b.zmax) {
                  g.appendChild(
                    this._el("line", {
                      x1: za,
                      y1: -sgn * b.rmin,
                      x2: zb,
                      y2: -sgn * b.rmax,
                      stroke: "#111827",
                      "stroke-width": 10,
                      "stroke-opacity": 0.45,
                    })
                  );
                }
              }
            }
          }
        }
      }
    }

    // Event Display cells overlay (supports both Barrel/Horizontal and Endcap/Vertical volumes)
    if (this.eventData && this.eventData.cells && this.eventData.cells.length > 0) {
      const sampVols = new Map();
      for (const vol of this.geometryData.volumes) {
        if (vol.readout && vol.readout.sampling !== undefined) {
          const sid = Number(vol.readout.sampling);
          if (!sampVols.has(sid)) sampVols.set(sid, []);
          sampVols.get(sid).push(vol);
        }
      }
      const pickVol = (sid, eta) => {
        const list = sampVols.get(sid);
        if (!list || !list.length) return null;
        if (list.length === 1) return list[0];
        return list.find((v) => (eta >= 0 ? v.bounds.zmax > 0 : v.bounds.zmin < 0)) || list[0];
      };
      const eMin = Math.max(1, this.config.min_energy_mev || 50);
      const eMax = Math.max(eMin * 2, this.eventData.max_e || eMin * 2);
      for (const c of this.eventData.cells) {
        const vol = pickVol(Number(c.sampling), c.eta);
        if (!vol) continue;
        const sb = vol.bounds;
        const norm = (Math.log10(Math.max(c.e, eMin)) - Math.log10(eMin)) / Math.max(1e-6, Math.log10(eMax) - Math.log10(eMin));
        const fillCol = this._thermalColor(norm);
        const isVertical = vol.plates === "Vertical" && Math.abs(c.eta) > 0.2;
        if (isXY) {
          if (this.config.z_slice_mm < sb.zmin || this.config.z_slice_mm > sb.zmax) continue;
          let r0 = sb.rmin;
          let r1 = sb.rmax;
          if (isVertical) {
            const absZ = Math.max(1, Math.abs(this.config.z_slice_mm));
            const absEta = Math.abs(c.eta);
            r0 = Math.min(sb.rmax, Math.max(sb.rmin, absZ / Math.sinh(Math.max(0.1, absEta + 0.5 * c.deta))));
            r1 = Math.min(sb.rmax, Math.max(sb.rmin, absZ / Math.sinh(Math.max(0.1, absEta - 0.5 * c.deta))));
            if (r1 - r0 < 1) continue;
          }
          const p0 = c.phi - 0.5 * Math.max(0.02, c.dphi);
          const p1 = c.phi + 0.5 * Math.max(0.02, c.dphi);
          const x0i = r0 * Math.cos(p0), y0i = -r0 * Math.sin(p0);
          const x1i = r0 * Math.cos(p1), y1i = -r0 * Math.sin(p1);
          const x0o = r1 * Math.cos(p0), y0o = -r1 * Math.sin(p0);
          const x1o = r1 * Math.cos(p1), y1o = -r1 * Math.sin(p1);
          const dPath = `M ${x0i} ${y0i} L ${x0o} ${y0o} A ${r1} ${r1} 0 0 0 ${x1o} ${y1o} L ${x1i} ${y1i} A ${r0} ${r0} 0 0 1 ${x0i} ${y0i} Z`;
          g.appendChild(this._el("path", { d: dPath, fill: fillCol, "fill-opacity": 0.95, stroke: "#000000", "stroke-width": 8 }));
        } else if (isVertical) {
          const absEta = Math.abs(c.eta);
          const z0 = sb.zmin;
          const z1 = sb.zmax;
          const rawR0a = Math.abs(z0) / Math.sinh(Math.max(0.1, absEta + 0.5 * c.deta));
          const rawR0b = Math.abs(z0) / Math.sinh(Math.max(0.1, absEta - 0.5 * c.deta));
          const rawR1a = Math.abs(z1) / Math.sinh(Math.max(0.1, absEta + 0.5 * c.deta));
          const rawR1b = Math.abs(z1) / Math.sinh(Math.max(0.1, absEta - 0.5 * c.deta));
          if (Math.max(rawR0b, rawR1b) < sb.rmin || Math.min(rawR0a, rawR1a) > sb.rmax) continue;
          const clampR = (r) => Math.min(sb.rmax, Math.max(sb.rmin, r));
          const r0a = clampR(rawR0a), r0b = clampR(rawR0b), r1a = clampR(rawR1a), r1b = clampR(rawR1b);
          g.appendChild(
            this._el("polygon", {
              points: `${z0},${-r0a} ${z1},${-r1a} ${z1},${-r1b} ${z0},${-r0b}`,
              fill: fillCol,
              "fill-opacity": 1.0,
              stroke: "#000000",
              "stroke-width": 10,
            })
          );
        } else {
          const rawZ0 = sb.rmin * Math.sinh(c.eta - 0.5 * c.deta);
          const rawZ1 = sb.rmax * Math.sinh(c.eta - 0.5 * c.deta);
          const rawZ2 = sb.rmax * Math.sinh(c.eta + 0.5 * c.deta);
          const rawZ3 = sb.rmin * Math.sinh(c.eta + 0.5 * c.deta);
          if (Math.max(rawZ0, rawZ1, rawZ2, rawZ3) < sb.zmin || Math.min(rawZ0, rawZ1, rawZ2, rawZ3) > sb.zmax) continue;
          const clampZ = (z) => Math.min(sb.zmax, Math.max(sb.zmin, z));
          const z0 = clampZ(rawZ0), z1 = clampZ(rawZ1), z2 = clampZ(rawZ2), z3 = clampZ(rawZ3);
          g.appendChild(
            this._el("polygon", {
              points: `${z0},${-sb.rmin} ${z1},${-sb.rmax} ${z2},${-sb.rmax} ${z3},${-sb.rmin}`,
              fill: fillCol,
              "fill-opacity": 1.0,
              stroke: "#000000",
              "stroke-width": 10,
            })
          );
        }
      }

      // Draw Energy Colorbar (Z-bar) in the 2D SVG view
      const defs = this._el("defs");
      const grad = this._el("linearGradient", { id: "energy-cbar-grad", x1: "0%", y1: "100%", x2: "0%", y2: "0%" });
      for (let i = 0; i <= 10; i++) {
        const stop = this._el("stop", { offset: `${i * 10}%`, "stop-color": this._thermalColor(i / 10) });
        grad.appendChild(stop);
      }
      defs.appendChild(grad);
      this.svg.appendChild(defs);

      const barX = isXY ? 4900 : 6900;
      const barY = isXY ? -4200 : -4600;
      const barW = 260;
      const barH = 3200;
      g.appendChild(this._el("rect", { x: barX, y: barY, width: barW, height: barH, fill: "url(#energy-cbar-grad)", stroke: "#1f2937", "stroke-width": 16 }));
      const fmtE = (v) => (v >= 1000 ? `${(v / 1000).toFixed(1)} GeV` : `${v.toFixed(0)} MeV`);
      const ticks = [
        { y: barY + barH, label: fmtE(eMin) },
        { y: barY + barH / 2, label: fmtE(Math.sqrt(eMin * eMax)) },
        { y: barY, label: fmtE(eMax) },
      ];
      for (const tk of ticks) {
        const tEl = this._el("text", { x: barX + barW + 80, y: tk.y + 60, fill: "#111827", "font-size": 190 });
        tEl.textContent = tk.label;
        g.appendChild(tEl);
      }
      const titleEl = this._el("text", { x: barX + barW / 2, y: barY - 120, fill: "#111827", "font-size": 190, "font-weight": "bold", "text-anchor": "middle" });
      titleEl.textContent = "Energy";
      g.appendChild(titleEl);
    }

    // Beam axis in R-Z
    if (!isXY) {
      g.appendChild(this._el("line", { x1: -7500, y1: 0, x2: 7500, y2: 0, stroke: "#475569", "stroke-width": 16, "stroke-dasharray": "80,60" }));
    }

    // Draggable labels with leader lines
    for (const lbl of this.config.labels) {
      if (!lbl.visible) continue;
      const isSel = lbl.id === this.selectedId;
      if (lbl.show_leader) {
        g.appendChild(
          this._el("line", {
            x1: lbl.anchor_x,
            y1: -lbl.anchor_y,
            x2: lbl.x,
            y2: -lbl.y,
            stroke: isSel ? "#0ea5e9" : lbl.color,
            "stroke-width": 16,
          })
        );
      }
      const txt = this._el("text", {
        x: lbl.x,
        y: -lbl.y,
        fill: isSel ? "#0284c7" : lbl.color,
        "font-size": lbl.fontsize * 24,
        "font-weight": lbl.bold ? "bold" : "normal",
        "text-anchor": "middle",
        "data-drag-id": lbl.id,
        "data-drag-kind": "label",
        style: "cursor: move;",
      });
      txt.textContent = lbl.text;
      g.appendChild(txt);
    }

    // Draggable dimensions
    for (const dim of this.config.dimensions) {
      if (!dim.visible) continue;
      const isSel = dim.id === this.selectedId;
      g.appendChild(
        this._el("line", {
          x1: dim.x1,
          y1: -dim.y1,
          x2: dim.x2,
          y2: -dim.y2,
          stroke: isSel ? "#0ea5e9" : dim.color,
          "stroke-width": 18,
        })
      );
      const txt = this._el("text", {
        x: dim.text_x,
        y: -dim.text_y,
        fill: isSel ? "#0284c7" : dim.color,
        "font-size": dim.fontsize * 24,
        "text-anchor": "middle",
        "data-drag-id": dim.id,
        "data-drag-kind": "dim",
        style: "cursor: move;",
      });
      txt.textContent = dim.text;
      g.appendChild(txt);
    }

    this.svg.appendChild(g);
  }
}
