import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

/** Maps normalized t in [0, 1] to an Inferno-like THREE.Color for HIT/ESD energy towers. */
function infernoColor(t) {
  const c = Math.max(0, Math.min(1, t));
  if (c < 0.33) {
    const u = c / 0.33;
    return new THREE.Color(0.15 + 0.55 * u, 0.05 + 0.1 * u, 0.35 + 0.25 * u);
  }
  if (c < 0.66) {
    const u = (c - 0.33) / 0.33;
    return new THREE.Color(0.7 + 0.28 * u, 0.15 + 0.45 * u, 0.6 - 0.5 * u);
  }
  const u = (c - 0.66) / 0.34;
  return new THREE.Color(0.98, 0.6 + 0.38 * u, 0.1 + 0.75 * u);
}

/** Builds a lightweight procedural CanvasTexture for hatched/gradient 3D materials. */
function makePatternTexture(baseColor, pattern) {
  if (!pattern || pattern === "solid") return null;
  const c = document.createElement("canvas");
  c.width = 64;
  c.height = 64;
  const ctx = c.getContext("2d");
  if (pattern === "gradient") {
    const g = ctx.createLinearGradient(0, 0, 64, 64);
    g.addColorStop(0, baseColor);
    g.addColorStop(1, "#0E2942");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 64, 64);
  } else {
    ctx.fillStyle = baseColor;
    ctx.fillRect(0, 0, 64, 64);
    ctx.strokeStyle = "rgba(14, 41, 66, 0.55)";
    ctx.fillStyle = "rgba(14, 41, 66, 0.55)";
    ctx.lineWidth = 4;
    if (pattern === "hatch_diag" || pattern === "hatch_cross") {
      for (let i = -64; i < 128; i += 16) {
        ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i + 64, 64); ctx.stroke();
      }
    }
    if (pattern === "hatch_cross") {
      for (let i = -64; i < 128; i += 16) {
        ctx.beginPath(); ctx.moveTo(i + 64, 0); ctx.lineTo(i, 64); ctx.stroke();
      }
    }
    if (pattern === "hatch_dots") {
      for (let x = 8; x < 64; x += 16) {
        for (let y = 8; y < 64; y += 16) {
          ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2); ctx.fill();
        }
      }
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(0.002, 0.002);
  return tex;
}

/**
 * Interactive Three.js 3D Detector Renderer.
 * Uses deterministic radial renderOrder + polygonOffset to eliminate transparency flickering
 * and Z-fighting, plus full (eta, phi) 3D grid and Inferno-colored HIT/ESD energy towers.
 */
export class View3D {
  constructor(containerEl, tooltipEl, resolveColorFn, resolveOpacityFn = null) {
    this.container = containerEl;
    this.tooltip = tooltipEl;
    this.resolveColor = resolveColorFn;
    this.resolveOpacity = resolveOpacityFn || ((_v, _theme, globalOpacity) => globalOpacity);
    this.scene = new THREE.Scene();
    this.group = new THREE.Group();
    this.scene.add(this.group);

    const w = containerEl.clientWidth || 900;
    const h = containerEl.clientHeight || 620;
    this.camera = new THREE.PerspectiveCamera(45, w / h, 50, 200000);
    this.camera.position.set(8500, 6500, 9500);

    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
    this.renderer.setSize(w, h);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.sortObjects = true;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.25;
    containerEl.appendChild(this.renderer.domElement);

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.08;

    // ATLAS VP1 Studio 3-Point Lighting + Camera-attached Headlight
    this.scene.add(new THREE.AmbientLight(0xffffff, 0.75));
    this.scene.add(new THREE.HemisphereLight(0xf8fafc, 0x334155, 0.85));

    const keyLight = new THREE.DirectionalLight(0xffffff, 0.85);
    keyLight.position.set(12000, 14000, 10000);
    this.scene.add(keyLight);

    const rimLight = new THREE.DirectionalLight(0xdbeafe, 0.55);
    rimLight.position.set(-14000, -8000, -12000);
    this.scene.add(rimLight);

    const headLight = new THREE.DirectionalLight(0xffffff, 0.65);
    headLight.position.set(0, 0, 1);
    this.camera.add(headLight);
    this.scene.add(this.camera);

    this.raycaster = new THREE.Raycaster();
    this.mouse = new THREE.Vector2();
    window.addEventListener("beforeunload", () => {
      try { this.renderer?.dispose(); } catch {}
    });
    this._bindEvents();
    this._animate();
  }

  _bindEvents() {
    window.addEventListener("resize", () => this.resize());
    this.renderer.domElement.addEventListener("mousemove", (e) => {
      const rect = this.renderer.domElement.getBoundingClientRect();
      this.mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      this.mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      this.raycaster.setFromCamera(this.mouse, this.camera);
      const meshes = this.group.children.filter((c) => c.userData && c.userData.vol);
      const hits = this.raycaster.intersectObjects(meshes, false);
      if (hits.length > 0) {
        const v = hits[0].object.userData.vol;
        this.tooltip.innerHTML = `<strong>${v.name}</strong> (${v.group})<br>R: ${v.rmin.toFixed(0)}–${v.rmax.toFixed(0)} mm<br>Z: ${v.zmin.toFixed(0)}–${v.zmax.toFixed(0)} mm`;
        this.tooltip.style.left = `${e.clientX - rect.left + 12}px`;
        this.tooltip.style.top = `${e.clientY - rect.top + 12}px`;
        this.tooltip.classList.remove("d-none");
      } else {
        this.tooltip.classList.add("d-none");
      }
    });

    window.addEventListener("keydown", (e) => {
      if (this.container.offsetParent === null) return;
      if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key)) return;
      e.preventDefault();

      // Screen-space pan: move both camera.position and controls.target along camera right/up
      const dist = this.camera.position.distanceTo(this.controls.target);
      const step = Math.max(120, dist * 0.04) * (e.shiftKey ? 0.25 : 1.0);
      const right = new THREE.Vector3().setFromMatrixColumn(this.camera.matrixWorld, 0);
      const up = new THREE.Vector3().setFromMatrixColumn(this.camera.matrixWorld, 1);
      const delta = new THREE.Vector3();

      if (e.key === "ArrowRight") delta.addScaledVector(right, step);
      else if (e.key === "ArrowLeft") delta.addScaledVector(right, -step);
      else if (e.key === "ArrowUp") delta.addScaledVector(up, step);
      else if (e.key === "ArrowDown") delta.addScaledVector(up, -step);

      this.camera.position.add(delta);
      this.controls.target.add(delta);
      this.controls.update();
    });
  }

  resize() {
    const w = this.container.clientWidth;
    const h = this.container.clientHeight;
    if (w > 0 && h > 0) {
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(w, h);
    }
  }

  alignHorizontal() {
    this.camera.up.set(0, 1, 0);
    this.camera.position.set(14000, 0, 0);
    this.controls.target.set(0, 0, 0);
    this.controls.update();
  }

  rotateAroundZ(deg) {
    this.group.rotation.z += THREE.MathUtils.degToRad(deg);
  }

  zoom(factor) {
    const offset = this.camera.position.clone().sub(this.controls.target);
    offset.multiplyScalar(factor);
    const dist = offset.length();
    if (dist < 200 || dist > 150000) return;
    this.camera.position.copy(this.controls.target).add(offset);
    this.controls.update();
  }

  resetCamera() {
    this.group.rotation.z = 0;
    this.camera.up.set(0, 1, 0);
    this.camera.position.set(8500, 6500, 9500);
    this.controls.target.set(0, 0, 0);
    this.controls.update();
  }

  /** Returns the current Three.js camera state for 100% vector 3D PDF/SVG export. */
  getCameraState() {
    return {
      eye: { x: this.camera.position.x, y: this.camera.position.y, z: this.camera.position.z },
      up: { x: this.camera.up.x, y: this.camera.up.y, z: this.camera.up.z },
      center: { x: this.controls.target.x, y: this.controls.target.y, z: this.controls.target.z },
      rotation_z_deg: THREE.MathUtils.radToDeg(this.group.rotation.z),
    };
  }

  /** Renders the current 3D camera view at target pixel resolution (DPI-aware, optional cropNorm) and returns a PNG data URL. */
  captureHighResDataUrl(widthPx = null, heightPx = null, transparentBg = false, cropNorm = null) {
    this.controls.update();
    const prevW = this.container.clientWidth || this.renderer.domElement.width;
    const prevH = this.container.clientHeight || this.renderer.domElement.height;
    const prevRatio = this.renderer.getPixelRatio();
    const prevAspect = this.camera.aspect;
    const prevBg = this.scene.background;

    const gl = this.renderer.getContext();
    const maxTex = Math.min(gl ? (gl.getParameter(gl.MAX_TEXTURE_SIZE) || 4096) : 4096, 8192);
    let targetW = widthPx ? Math.round(widthPx) : prevW;
    let targetH = heightPx ? Math.round(heightPx) : prevH;
    if (targetW > maxTex || targetH > maxTex) {
      const scale = Math.min(maxTex / targetW, maxTex / targetH);
      targetW = Math.max(1, Math.round(targetW * scale));
      targetH = Math.max(1, Math.round(targetH * scale));
    }

    if (!transparentBg) {
      const bgHex = getComputedStyle(document.documentElement).getPropertyValue("--bg-main").trim() || "#F7FAFC";
      this.scene.background = new THREE.Color(bgHex);
    } else {
      this.scene.background = null;
    }

    this.renderer.setPixelRatio(1);
    this.renderer.setSize(targetW, targetH, false);
    if (cropNorm && cropNorm.w > 0 && cropNorm.h > 0) {
      this.camera.aspect = prevW / prevH;
      this.camera.setViewOffset(
        prevW,
        prevH,
        cropNorm.x * prevW,
        cropNorm.y * prevH,
        cropNorm.w * prevW,
        cropNorm.h * prevH
      );
    } else {
      this.camera.aspect = targetW / targetH;
      this.camera.updateProjectionMatrix();
    }
    this.renderer.render(this.scene, this.camera);
    const dataUrl = this.renderer.domElement.toDataURL("image/png");

    if (cropNorm) this.camera.clearViewOffset();
    this.scene.background = prevBg;
    this.renderer.setPixelRatio(prevRatio);
    this.renderer.setSize(prevW, prevH, false);
    this.camera.aspect = prevAspect;
    this.camera.updateProjectionMatrix();
    this.renderer.render(this.scene, this.camera);
    return dataUrl;
  }

  _buildHollowCylinder(rmin, rmax, zmin, zmax, wedgeRad) {
    const segs = 40;
    const shape = new THREE.Shape();
    if (wedgeRad >= Math.PI * 1.999) {
      shape.absarc(0, 0, rmax, 0, Math.PI * 2, false);
      if (rmin > 1) {
        const hole = new THREE.Path();
        hole.absarc(0, 0, rmin, 0, Math.PI * 2, true);
        shape.holes.push(hole);
      }
    } else {
      shape.moveTo(rmin, 0);
      shape.lineTo(rmax, 0);
      shape.absarc(0, 0, rmax, 0, wedgeRad, false);
      shape.lineTo(rmin * Math.cos(wedgeRad), rmin * Math.sin(wedgeRad));
      if (rmin > 1) shape.absarc(0, 0, rmin, wedgeRad, 0, true);
      shape.closePath();
    }
    const geo = new THREE.ExtrudeGeometry(shape, {
      depth: Math.max(1, zmax - zmin),
      bevelEnabled: false,
      curveSegments: segs,
    });
    geo.translate(0, 0, zmin);
    return geo;
  }

  render(geometry, theme, opts, eventData = null) {
    while (this.group.children.length > 0) {
      const obj = this.group.children.pop();
      if (obj.geometry) obj.geometry.dispose();
      if (obj.material) obj.material.dispose();
    }

    const wedgeRad = THREE.MathUtils.degToRad(opts.wedgeDeg);
    const vols = [...(geometry.volumes || [])].sort((a, b) => a.rmax - b.rmax);
    let rmaxAll = 0;
    let zmaxAll = 0;
    const isDark = document.documentElement.getAttribute("data-bs-theme") === "dark";

    for (const v of vols) {
      if (v.is_solenoid && !opts.showSolenoid) continue;
      const color = this.resolveColor(v, theme);
      if (!color) continue;
      const zmin = opts.axialCut ? Math.max(0, v.zmin) : v.zmin;
      const zmax = v.zmax;
      if (zmax <= zmin || v.rmax <= v.rmin) continue;

      rmaxAll = Math.max(rmaxAll, v.rmax);
      zmaxAll = Math.max(zmaxAll, Math.abs(v.zmin), Math.abs(v.zmax));

      const geo = this._buildHollowCylinder(v.rmin, v.rmax, zmin, zmax, wedgeRad);
      const volOpacity = this.resolveOpacity(v, theme, opts.opacity);
      const isOpaque = volOpacity >= 0.99;
      const pat = (theme.volume_patterns || {})[v.name] || "solid";
      const tex = makePatternTexture(color, pat);
      const mat = new THREE.MeshStandardMaterial({
        color: tex ? "#ffffff" : color,
        map: tex,
        emissive: new THREE.Color(color),
        emissiveIntensity: 0.14,
        transparent: !isOpaque,
        opacity: volOpacity,
        roughness: 0.35,
        metalness: 0.05,
        side: THREE.FrontSide,
        depthWrite: isOpaque,
        polygonOffset: true,
        polygonOffsetFactor: 1,
        polygonOffsetUnits: 1,
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.renderOrder = Math.round(v.rmax);
      mesh.frustumCulled = false;
      mesh.userData.vol = v;
      this.group.add(mesh);

      // Subtle CAD edges on outer silhouette for crisp volume separation
      const edges = new THREE.LineSegments(
        new THREE.EdgesGeometry(geo, 32),
        new THREE.LineBasicMaterial({
          color: isDark ? 0x1e293b : 0x0e2942,
          transparent: true,
          opacity: Math.min(0.35, volOpacity * 0.45),
        })
      );
      edges.renderOrder = mesh.renderOrder + 1;
      edges.frustumCulled = false;
      this.group.add(edges);
    }

    // Beamline Z-axis indicator (ATLAS VP1 style)
    if (zmaxAll > 0) {
      const beamGeo = new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(0, 0, -zmaxAll * 1.15),
        new THREE.Vector3(0, 0, zmaxAll * 1.15),
      ]);
      const beamLine = new THREE.Line(
        beamGeo,
        new THREE.LineBasicMaterial({ color: isDark ? 0x38bdf8 : 0x0284c7, transparent: true, opacity: 0.7 })
      );
      beamLine.renderOrder = 9998;
      this.group.add(beamLine);
    }

    // Full (eta, phi) 3D cylindrical grid
    if (opts.showGrid && rmaxAll > 0) {
      const pts = [];
      const rGrid = rmaxAll * 1.01;
      const zLo = opts.axialCut ? 0 : -zmaxAll;
      // Azimuthal lines every 15 deg
      for (let deg = 0; deg <= opts.wedgeDeg; deg += 15) {
        const p = THREE.MathUtils.degToRad(deg);
        pts.push(new THREE.Vector3(rGrid * Math.cos(p), rGrid * Math.sin(p), zLo));
        pts.push(new THREE.Vector3(rGrid * Math.cos(p), rGrid * Math.sin(p), zmaxAll));
      }
      // Eta rings along Z
      const etas = opts.axialCut ? [0, 0.5, 1.0, 1.5, 2.0, 2.5] : [-2.5, -2.0, -1.5, -1.0, -0.5, 0, 0.5, 1.0, 1.5, 2.0, 2.5];
      const nSeg = 48;
      for (const eta of etas) {
        const zRing = rGrid * Math.sinh(eta);
        if (zRing < zLo || zRing > zmaxAll) continue;
        for (let k = 0; k < nSeg; k++) {
          const a0 = (wedgeRad * k) / nSeg;
          const a1 = (wedgeRad * (k + 1)) / nSeg;
          pts.push(new THREE.Vector3(rGrid * Math.cos(a0), rGrid * Math.sin(a0), zRing));
          pts.push(new THREE.Vector3(rGrid * Math.cos(a1), rGrid * Math.sin(a1), zRing));
        }
      }
      const lineGeo = new THREE.BufferGeometry().setFromPoints(pts);
      const lineMat = new THREE.LineBasicMaterial({
        color: isDark ? 0x38bdf8 : 0x0e2942,
        transparent: true,
        opacity: 0.65,
      });
      const gridLines = new THREE.LineSegments(lineGeo, lineMat);
      gridLines.renderOrder = 9999;
      gridLines.frustumCulled = false;
      this.group.add(gridLines);
    }

    // Per-layer 3D Cell Grid (Δη, Δφ segmentation on active volumes)
    if (opts.showCellGrid) {
      const cellPts = [];
      for (const v of vols) {
        if (v.is_solenoid && !opts.showSolenoid) continue;
        if (!this.resolveColor(v, theme)) continue;
        if ((!v.dphi || v.dphi <= 0) && (!v.deta || v.deta <= 0)) continue;
        const zmin = opts.axialCut ? Math.max(0, v.zmin) : v.zmin;
        const zmax = v.zmax;
        if (zmax <= zmin || v.rmax <= v.rmin) continue;

        if (v.dphi && v.dphi > 0) {
          const nTotal = Math.max(4, Math.min(128, Math.round((2 * Math.PI) / v.dphi)));
          const dPhiStep = (2 * Math.PI) / nTotal;
          const rOut = v.rmax + 1.5;
          for (let a = 0; a <= wedgeRad + 1e-4; a += dPhiStep) {
            const c = Math.cos(a), s = Math.sin(a);
            cellPts.push(new THREE.Vector3(rOut * c, rOut * s, zmin));
            cellPts.push(new THREE.Vector3(rOut * c, rOut * s, zmax));
            cellPts.push(new THREE.Vector3(v.rmin * c, v.rmin * s, zmax));
            cellPts.push(new THREE.Vector3(rOut * c, rOut * s, zmax));
          }
        }
        if (v.deta && v.deta > 0) {
          const rOut = v.rmax + 1.5;
          const etaLo = Math.max(-5.0, Math.asinh(zmin / rOut));
          const etaHi = Math.min(5.0, Math.asinh(zmax / rOut));
          const nEst = Math.max(1, Math.floor((etaHi - etaLo) / v.deta));
          const step = v.deta * Math.max(1, Math.ceil(nEst / 48));
          const k0 = Math.ceil(etaLo / step);
          const k1 = Math.floor(etaHi / step);
          const nSeg = 32;
          for (let k = k0; k <= k1; k++) {
            const zRing = rOut * Math.sinh(k * step);
            if (zRing < zmin || zRing > zmax) continue;
            for (let s = 0; s < nSeg; s++) {
              const a0 = (wedgeRad * s) / nSeg;
              const a1 = (wedgeRad * (s + 1)) / nSeg;
              cellPts.push(new THREE.Vector3(rOut * Math.cos(a0), rOut * Math.sin(a0), zRing));
              cellPts.push(new THREE.Vector3(rOut * Math.cos(a1), rOut * Math.sin(a1), zRing));
            }
          }
        }
      }
      if (cellPts.length > 0) {
        const cgGeo = new THREE.BufferGeometry().setFromPoints(cellPts);
        const cgMat = new THREE.LineBasicMaterial({
          color: isDark ? 0x93c5fd : 0x0e2942,
          transparent: true,
          opacity: 0.4,
        });
        const cgLines = new THREE.LineSegments(cgGeo, cgMat);
        cgLines.renderOrder = 9997;
        cgLines.frustumCulled = false;
        this.group.add(cgLines);
      }
    }

    // HIT / ESD 3D Energy Towers (Inferno colormap, height proportional to log10(E))
    if (eventData && eventData.cells && eventData.cells.length > 0) {
      const cells = eventData.cells;
      const maxLog = Math.max(1, ...cells.map((c) => Math.log10(Math.max(10, c.energy))));
      const boxGeo = new THREE.BoxGeometry(1, 1, 1);
      const mat = new THREE.MeshBasicMaterial({ color: 0xffffff });
      const inst = new THREE.InstancedMesh(boxGeo, mat, cells.length);
      const dummy = new THREE.Object3D();

      cells.forEach((c, idx) => {
        const rmid = c.rmax > 0 ? 0.5 * (c.rmin + c.rmax) : 1800;
        const zmid = c.zmax !== c.zmin ? 0.5 * (c.zmin + c.zmax) : rmid * Math.sinh(c.eta);
        const logE = Math.log10(Math.max(10, c.energy));
        const t = Math.min(1, logE / maxLog);
        const radialLen = 140 + 480 * t;

        dummy.position.set(rmid * Math.cos(c.phi), rmid * Math.sin(c.phi), zmid);
        dummy.rotation.set(0, 0, c.phi);
        dummy.scale.set(radialLen, 95, 95);
        dummy.updateMatrix();
        inst.setMatrixAt(idx, dummy.matrix);
        inst.setColorAt(idx, infernoColor(t));
      });
      inst.instanceMatrix.needsUpdate = true;
      if (inst.instanceColor) inst.instanceColor.needsUpdate = true;
      inst.renderOrder = 10000;
      inst.frustumCulled = false;
      this.group.add(inst);
    }
    this.resize();
  }

  _animate() {
    requestAnimationFrame(() => this._animate());
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }
}
